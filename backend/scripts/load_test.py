#!/usr/bin/env python3
"""Repeatable read-load test with a p95 budget.

Prereqs: the API is running, the database has data (see seed_perf_data.py), and
a valid owner account exists. Login happens once; the session cookie is reused.

Usage:
  python scripts/load_test.py --shop-slug demo-store-25064 \
      --email owner@example.com --password '...' --concurrency 20 --iterations 25
"""
import argparse
import math
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import httpx


ENDPOINTS = (
    ("health/ready", "/api/v1/health/ready"),
    ("inventory list", "/api/v1/inventory/items?limit=50"),
    ("sales orders", "/api/v1/sales/orders?limit=50"),
    ("reports overview", "/api/v1/reports/overview?period_days=30"),
    ("audit trail", "/api/v1/audit?limit=50"),
    ("notifications", "/api/v1/notifications?limit=50"),
    ("shop profile", "/api/v1/shops/profile"),
)


@dataclass
class Result:
    name: str
    path: str
    durations: list[float]
    errors: int


def percentile(values: list[float], percentage: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(percentage / 100 * len(ordered)) - 1)
    return ordered[index]


def run_endpoint(
    *,
    name: str,
    path: str,
    base_url: str,
    cookie_header: str,
    concurrency: int,
    iterations: int,
) -> Result:
    def worker() -> tuple[list[float], int]:
        durations: list[float] = []
        errors = 0
        with httpx.Client(
            base_url=base_url,
            headers={"Cookie": cookie_header},
            timeout=30,
        ) as client:
            for _ in range(iterations):
                started = time.perf_counter()
                try:
                    response = client.get(path)
                except httpx.HTTPError:
                    errors += 1
                    continue
                durations.append(time.perf_counter() - started)
                if response.status_code != 200:
                    errors += 1
        return durations, errors

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        outcomes = list(executor.map(lambda _: worker(), range(concurrency)))
    elapsed = time.perf_counter() - started

    durations = [value for outcome in outcomes for value in outcome[0]]
    errors = sum(outcome[1] for outcome in outcomes)

    result = Result(name=name, path=path, durations=durations, errors=errors)
    if durations:
        count = len(durations) + errors
        print(
            f"{name:<18} n={count:<5} errors={errors:<3} "
            f"rps={count / elapsed:7.1f} "
            f"p50={percentile(durations, 50) * 1000:7.1f}ms "
            f"p95={percentile(durations, 95) * 1000:7.1f}ms "
            f"p99={percentile(durations, 99) * 1000:7.1f}ms"
        )
    else:
        print(f"{name:<18} no successful requests (errors={errors})")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8001")
    parser.add_argument("--shop-slug", default=os.environ.get("LOAD_SHOP_SLUG"))
    parser.add_argument("--email", default=os.environ.get("LOAD_EMAIL"))
    parser.add_argument("--password", default=os.environ.get("LOAD_PASSWORD"))
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--iterations", type=int, default=25)
    parser.add_argument("--budget-ms", type=float, default=200.0)
    args = parser.parse_args()

    if not (args.shop_slug and args.email and args.password):
        print(
            "provide --shop-slug, --email, --password (or LOAD_* env vars)",
            file=sys.stderr,
        )
        return 2

    with httpx.Client(base_url=args.base_url, timeout=30) as login_client:
        response = login_client.post(
            "/api/v1/auth/login",
            json={
                "shop_slug": args.shop_slug,
                "email": args.email,
                "password": args.password,
            },
        )
        if response.status_code != 200:
            print(f"login failed: {response.status_code} {response.text}", file=sys.stderr)
            return 1
        cookie_header = "; ".join(
            f"{name}={value}" for name, value in login_client.cookies.items()
        )
        for _, path in ENDPOINTS:
            login_client.get(path)

    print(
        f"base={args.base_url} concurrency={args.concurrency} "
        f"iterations/worker={args.iterations} budget p95={args.budget_ms:.0f}ms"
    )
    results = [
        run_endpoint(
            name=name,
            path=path,
            base_url=args.base_url,
            cookie_header=cookie_header,
            concurrency=args.concurrency,
            iterations=args.iterations,
        )
        for name, path in ENDPOINTS
    ]

    failures = []
    for result in results:
        if not result.durations:
            failures.append(f"{result.name}: no successful requests")
            continue
        p95 = percentile(result.durations, 95) * 1000
        if result.errors:
            failures.append(f"{result.name}: {result.errors} errors")
        if p95 > args.budget_ms:
            failures.append(f"{result.name}: p95 {p95:.1f}ms > {args.budget_ms:.0f}ms")

    if failures:
        print("\nFAILED")
        for failure in failures:
            print(f"- {failure}")
        return 1

    overall = [value for result in results for value in result.durations]
    print(
        f"\nPASS overall p50={percentile(overall, 50) * 1000:.1f}ms "
        f"p95={percentile(overall, 95) * 1000:.1f}ms "
        f"p99={percentile(overall, 99) * 1000:.1f}ms"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
