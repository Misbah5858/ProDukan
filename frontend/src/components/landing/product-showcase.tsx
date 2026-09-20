"use client";

import Image from "next/image";
import { useState } from "react";

const PRODUCT_TABS = [
  {
    id: "inventory",
    label: "Inventory",
    title: "Stock that matches the shelf",
    description:
      "Record stock in and out, watch reorder levels, and open the movement history for any product.",
    src: "/images/landing/inventory-v2.jpg",
    alt: "ProDukan inventory screen with products, stock levels, and stock adjustment actions",
  },
  {
    id: "sales",
    label: "Sales",
    title: "Sales without the paper slip",
    description:
      "Create an order with line items, let the server calculate the total, and cancel cleanly when a sale is reversed.",
    src: "/images/landing/sales-v2.jpg",
    alt: "ProDukan sales screen with order creation and recent orders",
  },
  {
    id: "payroll",
    label: "Payroll",
    title: "Payroll your team can follow",
    description:
      "Keep an employee roster, record pay periods, and see what has been paid and what is still pending.",
    src: "/images/landing/payroll-v2.jpg",
    alt: "ProDukan payroll screen with employee roster and pay period form",
  },
  {
    id: "reports",
    label: "Reports",
    title: "Reports you can act on",
    description:
      "Open one overview for sales, stock, and payroll, then export the detail as CSV or PDF.",
    src: "/images/landing/reports-v2.jpg",
    alt: "ProDukan reports screen with sales trend and top products",
  },
];

export function ProductShowcase() {
  const [activeId, setActiveId] = useState(PRODUCT_TABS[0].id);
  const activeIndex = PRODUCT_TABS.findIndex((tab) => tab.id === activeId);
  const active = PRODUCT_TABS[activeIndex];

  function moveFocus(nextIndex: number) {
    const next = PRODUCT_TABS[(nextIndex + PRODUCT_TABS.length) % PRODUCT_TABS.length];
    setActiveId(next.id);
    document.getElementById(`product-tab-${next.id}`)?.focus();
  }

  return (
    <div className="grid gap-8 lg:grid-cols-[0.82fr_1.18fr] lg:items-start">
      <div>
        <div
          role="tablist"
          aria-label="Product modules"
          aria-orientation="vertical"
          className="flex gap-2 overflow-x-auto pb-2 lg:flex-col lg:overflow-visible lg:pb-0"
        >
          {PRODUCT_TABS.map((tab, index) => {
            const isActive = tab.id === activeId;
            return (
              <button
                key={tab.id}
                id={`product-tab-${tab.id}`}
                type="button"
                role="tab"
                aria-selected={isActive}
                aria-controls={`product-panel-${tab.id}`}
                tabIndex={isActive ? 0 : -1}
                onClick={() => setActiveId(tab.id)}
                onKeyDown={(event) => {
                  if (event.key === "ArrowDown" || event.key === "ArrowRight") {
                    event.preventDefault();
                    moveFocus(index + 1);
                  }
                  if (event.key === "ArrowUp" || event.key === "ArrowLeft") {
                    event.preventDefault();
                    moveFocus(index - 1);
                  }
                  if (event.key === "Home") {
                    event.preventDefault();
                    moveFocus(0);
                  }
                  if (event.key === "End") {
                    event.preventDefault();
                    moveFocus(PRODUCT_TABS.length - 1);
                  }
                }}
                className={`flex shrink-0 items-center gap-3 rounded-(--radius) border px-4 py-3 text-left transition-all lg:w-full ${
                  isActive
                    ? "border-foreground bg-foreground text-background shadow-[0_14px_34px_-24px_rgba(23,21,15,0.8)]"
                    : "border-border bg-surface text-foreground hover:border-accent/40 hover:bg-muted/50"
                }`}
              >
                <span
                  className={`font-mono text-[10px] tracking-[0.16em] ${
                    isActive ? "text-background/55" : "text-foreground/65"
                  }`}
                >
                  0{index + 1}
                </span>
                <span className="text-sm font-medium">{tab.label}</span>
                <span
                  aria-hidden
                  className={`ml-auto hidden font-mono text-xs lg:inline ${
                    isActive ? "text-background/70" : "text-foreground/65"
                  }`}
                >
                  →
                </span>
              </button>
            );
          })}
        </div>

        <div className="mt-7 hidden lg:block">
          <h3 className="text-xl font-semibold tracking-tight text-foreground">
            {active.title}
          </h3>
          <p className="mt-2 max-w-md text-sm leading-6 text-foreground/65">
            {active.description}
          </p>
          <p className="mt-5 font-mono text-[10px] uppercase tracking-[0.18em] text-foreground/65">
            Real product screenshot · click a module
          </p>
        </div>
      </div>

      <div>
        <div
          id={`product-panel-${active.id}`}
          role="tabpanel"
          aria-labelledby={`product-tab-${active.id}`}
          className="rounded-[calc(var(--radius)+4px)] border border-foreground/15 bg-[#101010] p-2 shadow-[0_36px_90px_-46px_rgba(23,21,15,0.7)]"
        >
          <div className="flex items-center gap-1.5 px-2 py-2">
            <span className="h-2 w-2 rounded-full bg-white/20" aria-hidden />
            <span className="h-2 w-2 rounded-full bg-white/20" aria-hidden />
            <span className="h-2 w-2 rounded-full bg-white/20" aria-hidden />
            <span className="ml-2 truncate font-mono text-[10px] uppercase tracking-[0.16em] text-white/60">
              ProDukan / {active.label}
            </span>
          </div>
          <Image
            key={active.id}
            src={active.src}
            alt={active.alt}
            width={1440}
            height={920}
            sizes="(max-width: 1024px) 100vw, 58vw"
            className="h-auto w-full rounded-[4px]"
          />
        </div>

        <div className="mt-5 lg:hidden">
          <h3 className="text-lg font-semibold tracking-tight text-foreground">
            {active.title}
          </h3>
          <p className="mt-1.5 text-sm leading-6 text-foreground/65">
            {active.description}
          </p>
        </div>
      </div>
    </div>
  );
}
