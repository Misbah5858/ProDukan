from collections import defaultdict
from threading import Lock


BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)

_lock = Lock()
_request_counts: dict[tuple[str, str, int], int] = defaultdict(int)
_error_counts: dict[tuple[str, str, int], int] = defaultdict(int)
_bucket_counts: dict[tuple[str, str, float], int] = defaultdict(int)
_duration_sums: dict[tuple[str, str], float] = defaultdict(float)
_duration_counts: dict[tuple[str, str], int] = defaultdict(int)


def observe_request(
    *, method: str, path: str, status_code: int, duration_seconds: float
) -> None:
    with _lock:
        _request_counts[(method, path, status_code)] += 1
        if status_code >= 400:
            _error_counts[(method, path, status_code)] += 1
        _duration_sums[(method, path)] += duration_seconds
        _duration_counts[(method, path)] += 1
        for bucket in BUCKETS:
            if duration_seconds <= bucket:
                _bucket_counts[(method, path, bucket)] += 1


def _label(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "")


def _labels(method: str, path: str, status_code: int | None = None, **extra: str) -> str:
    parts = [f'method="{_label(method)}"', f'path="{_label(path)}"']
    if status_code is not None:
        parts.append(f'status="{status_code}"')
    for key, value in extra.items():
        parts.append(f'{key}="{_label(value)}"')
    return ",".join(parts)


def render_metrics() -> bytes:
    with _lock:
        lines = [
            "# HELP produkan_http_requests_total HTTP requests by method, route and status.",
            "# TYPE produkan_http_requests_total counter",
        ]
        for (method, path, status_code), count in sorted(
            _request_counts.items()
        ):
            lines.append(
                f"produkan_http_requests_total{{{_labels(method, path, status_code)}}} {count}"
            )

        lines.extend(
            [
                "# HELP produkan_http_errors_total HTTP responses with status >= 400.",
                "# TYPE produkan_http_errors_total counter",
            ]
        )
        for (method, path, status_code), count in sorted(_error_counts.items()):
            lines.append(
                f"produkan_http_errors_total{{{_labels(method, path, status_code)}}} {count}"
            )

        lines.extend(
            [
                "# HELP produkan_http_request_duration_seconds Request latency.",
                "# TYPE produkan_http_request_duration_seconds histogram",
            ]
        )
        for (method, path), count in sorted(_duration_counts.items()):
            for bucket in BUCKETS:
                bucket_count = _bucket_counts.get((method, path, bucket), 0)
                lines.append(
                    "produkan_http_request_duration_seconds_bucket{"
                    f'{_labels(method, path)},le="{bucket}"'
                    f"}} {bucket_count}"
                )
            lines.append(
                "produkan_http_request_duration_seconds_bucket{"
                f'{_labels(method, path)},le="+Inf"'
                f"}} {count}"
            )
            lines.append(
                "produkan_http_request_duration_seconds_sum{"
                f"{_labels(method, path)}}} {_duration_sums[(method, path)]:.6f}"
            )
            lines.append(
                "produkan_http_request_duration_seconds_count{"
                f"{_labels(method, path)}}} {count}"
            )

    return ("\n".join(lines) + "\n").encode("utf-8")


def reset_metrics() -> None:
    with _lock:
        _request_counts.clear()
        _error_counts.clear()
        _bucket_counts.clear()
        _duration_sums.clear()
        _duration_counts.clear()
