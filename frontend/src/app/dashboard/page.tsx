"use client";

import {
  ArrowRight,
  BarChart3,
  Boxes,
  CircleDollarSign,
  PackageSearch,
  RefreshCcw,
  ShoppingBag,
  UsersRound,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { useAuth } from "@/auth/AuthProvider";
import {
  buttonClassName,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui";
import { canManage } from "@/lib/access";
import { ApiClientError } from "@/lib/api-client";
import { fetchReportsOverviewRequest } from "@/lib/reports-client";
import { listSalesOrdersRequest } from "@/lib/sales-client";
import type { ReportsDailyPerformancePoint, ReportsTopProduct } from "@/types/reports";
import type { SalesOrder } from "@/types/sales";
import { getStorefrontHost } from "@/lib/storefront";

function formatPaisa(value: number): string {
  const rupees = value / 100;
  return new Intl.NumberFormat("en-PK", {
    style: "currency",
    currency: "PKR",
    maximumFractionDigits: 0,
  }).format(rupees);
}

export default function DashboardPage() {
  const { session, isAuthenticated, isHydrated } = useAuth();
  const canViewReports = canManage(session?.user.role);
  const [isMetricsLoading, setIsMetricsLoading] = useState(true);
  const [metricsError, setMetricsError] = useState<string | null>(null);

  const [inventorySummary, setInventorySummary] = useState<{
    total_products: number;
    low_stock_products: number;
  } | null>(null);
  const [salesSummary, setSalesSummary] = useState<{
    total_orders: number;
    revenue_paisa: number;
  } | null>(null);
  const [payrollSummary, setPayrollSummary] = useState<{
    total_staff: number;
    paid_entries: number;
  } | null>(null);
  const [reportsSummary, setReportsSummary] = useState<{
    paid_revenue_paisa: number;
    inventory_value_paisa: number;
  } | null>(null);
  const [trendPoints, setTrendPoints] = useState<ReportsDailyPerformancePoint[]>([]);
  const [topProducts, setTopProducts] = useState<ReportsTopProduct[]>([]);
  const [recentOrders, setRecentOrders] = useState<SalesOrder[]>([]);

  useEffect(() => {
    if (!isHydrated || !isAuthenticated || !session) {
      return;
    }

    if (!canViewReports) {
      setIsMetricsLoading(false);
      return;
    }

    let isCancelled = false;

    async function loadModuleMetrics() {
      setIsMetricsLoading(true);
      setMetricsError(null);

      try {
        const [report, ordersResponse] = await Promise.all([
          fetchReportsOverviewRequest(14),
          listSalesOrdersRequest(5),
        ]);

        if (isCancelled) {
          return;
        }

        const summary = report.summary;
        setTrendPoints(report.daily_performance);
        setTopProducts(report.top_products.slice(0, 5));
        setRecentOrders(ordersResponse.items);
        setInventorySummary({
          total_products: summary.total_products,
          low_stock_products: summary.low_stock_products,
        });
        setSalesSummary({
          total_orders: summary.total_orders,
          revenue_paisa: summary.paid_revenue_paisa,
        });
        setPayrollSummary({
          total_staff: summary.total_staff,
          paid_entries: summary.paid_payroll_entries,
        });
        setReportsSummary({
          paid_revenue_paisa: summary.paid_revenue_paisa,
          inventory_value_paisa: summary.inventory_value_paisa,
        });
      } catch (reason) {
        if (isCancelled) {
          return;
        }
        const message =
          reason instanceof ApiClientError
            ? reason.message
            : "Some overview cards may show stale values right now.";
        setMetricsError(message);
      }

      setIsMetricsLoading(false);
    }

    void loadModuleMetrics();

    return () => {
      isCancelled = true;
    };
  }, [canViewReports, isHydrated, isAuthenticated, session]);

  if (!isHydrated) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Preparing Workspace</CardTitle>
          <CardDescription>Please wait while your session loads.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (!isAuthenticated || !session) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Session Required</CardTitle>
          <CardDescription>
            Sign in before accessing workspace routes.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Link
            href="/login"
            className="inline-flex h-10 items-center justify-center rounded-(--radius) bg-accent px-4 text-sm font-medium text-accent-foreground"
          >
            Sign In
          </Link>
        </CardContent>
      </Card>
    );
  }

  const websiteAddress = getStorefrontHost(session.shop.slug);

  return (
    <section className="space-y-4">
      {!canViewReports ? (
        <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
          <CardHeader>
            <CardTitle className="text-base">Operations Overview</CardTitle>
            <CardDescription>
              Your role gives you daily operations access. Business metrics are
              available to owners and managers.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            <Link href="/dashboard/inventory" className={buttonClassName()}>
              Open Products
              <ArrowRight className="ml-2 h-4 w-4" aria-hidden />
            </Link>
            <Link href="/dashboard/sales" className={buttonClassName("outline")}>
              Open Orders
            </Link>
            <Link href="/dashboard/website" className={buttonClassName("outline")}>
              Open Website
            </Link>
          </CardContent>
        </Card>
      ) : (
      <>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
          <CardHeader>
            <CardTitle className="flex items-center justify-between gap-2 text-base">
              <span className="inline-flex items-center gap-2">
                <Boxes className="h-4 w-4 text-accent" aria-hidden />
                Products
              </span>
              <Link
                href="/dashboard/inventory"
                className="text-xs font-medium text-foreground/75 hover:text-foreground"
              >
                See all
              </Link>
            </CardTitle>
            <CardDescription>Stock health and product count.</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3">
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Total Products</p>
              <p className="mt-1 text-lg font-semibold text-foreground">{inventorySummary?.total_products ?? 0}</p>
            </div>
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Low Stock</p>
              <p className="mt-1 text-lg font-semibold text-warning">{inventorySummary?.low_stock_products ?? 0}</p>
            </div>
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
          <CardHeader>
            <CardTitle className="flex items-center justify-between gap-2 text-base">
              <span className="inline-flex items-center gap-2">
                <ShoppingBag className="h-4 w-4 text-accent" aria-hidden />
                Orders
              </span>
              <Link
                href="/dashboard/sales"
                className="text-xs font-medium text-foreground/75 hover:text-foreground"
              >
                See all
              </Link>
            </CardTitle>
            <CardDescription>Daily order velocity and paid revenue.</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3">
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Total Orders</p>
              <p className="mt-1 text-lg font-semibold text-foreground">{salesSummary?.total_orders ?? 0}</p>
            </div>
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Revenue</p>
              <p className="mt-1 text-lg font-semibold text-foreground">{formatPaisa(salesSummary?.revenue_paisa ?? 0)}</p>
            </div>
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
          <CardHeader>
            <CardTitle className="flex items-center justify-between gap-2 text-base">
              <span className="inline-flex items-center gap-2">
                <UsersRound className="h-4 w-4 text-accent" aria-hidden />
                Team & Payroll
              </span>
              <Link
                href="/dashboard/payroll"
                className="text-xs font-medium text-foreground/75 hover:text-foreground"
              >
                See all
              </Link>
            </CardTitle>
            <CardDescription>Staff records and payout tracking.</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3">
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Total Staff</p>
              <p className="mt-1 text-lg font-semibold text-foreground">{payrollSummary?.total_staff ?? 0}</p>
            </div>
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Paid Entries</p>
              <p className="mt-1 text-lg font-semibold text-foreground">{payrollSummary?.paid_entries ?? 0}</p>
            </div>
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
          <CardHeader>
            <CardTitle className="flex items-center justify-between gap-2 text-base">
              <span className="inline-flex items-center gap-2">
                <BarChart3 className="h-4 w-4 text-accent" aria-hidden />
                Reports
              </span>
              <Link
                href="/dashboard/reports"
                className="text-xs font-medium text-foreground/75 hover:text-foreground"
              >
                See all
              </Link>
            </CardTitle>
            <CardDescription>Cross-module KPI summary.</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3">
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Paid Revenue</p>
              <p className="mt-1 text-lg font-semibold text-foreground">
                {formatPaisa(reportsSummary?.paid_revenue_paisa ?? 0)}
              </p>
            </div>
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Inventory Value</p>
              <p className="mt-1 text-lg font-semibold text-foreground">
                {formatPaisa(reportsSummary?.inventory_value_paisa ?? 0)}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
        <CardHeader>
          <CardTitle className="text-base">Sales Trend</CardTitle>
          <CardDescription>Paid revenue over the last 14 days.</CardDescription>
        </CardHeader>
        <CardContent
          className="h-56 min-w-0"
          role="img"
          aria-label="Paid revenue trend for the last fourteen days"
        >
          {trendPoints.length === 0 ? (
            <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
              No sales activity yet. Create an order to build the trend.
            </p>
          ) : (
            <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
              <LineChart
                data={trendPoints.map((point) => ({
                  day: point.day,
                  revenue_rupees: Math.round(point.revenue_paisa / 100),
                }))}
                margin={{ top: 8, right: 10, left: 0, bottom: 8 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
                <XAxis dataKey="day" tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
                <YAxis tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
                <Tooltip
                  contentStyle={{
                    background: "#0f172a",
                    border: "1px solid rgba(148, 163, 184, 0.3)",
                    borderRadius: 10,
                    color: "#f8fafc",
                  }}
                  formatter={(value) => formatPaisa(Number(value) * 100)}
                />
                <Line
                  type="monotone"
                  dataKey="revenue_rupees"
                  stroke="#14b8a6"
                  strokeWidth={3}
                  dot={{ r: 4, fill: "#14b8a6" }}
                  activeDot={{ r: 6 }}
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
          <CardHeader>
            <CardTitle className="text-base">Top Products</CardTitle>
            <CardDescription>Best sellers by quantity in the last 14 days.</CardDescription>
          </CardHeader>
          <CardContent>
            {topProducts.length === 0 ? (
              <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
                No product sales yet.
              </p>
            ) : (
              <div className="space-y-2">
                {topProducts.map((product, index) => (
                  <div
                    key={product.product_id}
                    className="flex items-center justify-between gap-2 rounded-(--radius) border border-border/80 bg-background/70 p-3"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-foreground">
                        {index + 1}. {product.product_name}
                      </p>
                      <p className="text-xs text-foreground/65">SKU: {product.product_sku}</p>
                    </div>
                    <div className="text-right">
                      <p className="text-sm font-semibold text-foreground">
                        {formatPaisa(product.revenue_paisa)}
                      </p>
                      <p className="text-xs text-foreground/65">{product.quantity} sold</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
          <CardHeader>
            <CardTitle className="text-base">Recent Orders</CardTitle>
            <CardDescription>Latest five orders in this shop.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {recentOrders.length === 0 ? (
              <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
                No orders yet. Record the first sale from Orders.
              </p>
            ) : (
              recentOrders.map((order) => (
                <div
                  key={order.id}
                  className="rounded-(--radius) border border-border/80 bg-background/70 p-3"
                >
                  <div className="flex items-center justify-between gap-2 text-sm font-medium text-foreground">
                    <span>{order.order_code}</span>
                    <span>{formatPaisa(order.total_amount_paisa)}</span>
                  </div>
                  <p className="mt-1 text-xs text-foreground/65">
                    {order.customer_name} · {order.status}
                  </p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
      </>
      )}

      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
        <CardHeader>
          <CardTitle className="text-base">Website and Workspace</CardTitle>
          <CardDescription>
            Keep your public page and design settings in one place.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Website Address</p>
            <p className="mt-1 break-all text-sm font-medium text-foreground">{websiteAddress}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link href="/dashboard/website" className={buttonClassName()}>
              Open Website Module
              <ArrowRight className="ml-2 h-4 w-4" aria-hidden />
            </Link>
            {canViewReports ? (
              <Link href="/dashboard/customization" className={buttonClassName("outline")}>
                Theme Studio
              </Link>
            ) : null}
            <Link href="/" className={buttonClassName("outline")}>
              Public Site
            </Link>
          </div>
        </CardContent>
      </Card>

      {canViewReports && metricsError ? (
        <p className="inline-flex items-center gap-1 text-sm text-warning">
          <CircleDollarSign className="h-4 w-4" aria-hidden />
          {metricsError}
        </p>
      ) : null}

      {canViewReports && isMetricsLoading ? (
        <p className="inline-flex items-center gap-1 text-sm text-foreground/65">
          <RefreshCcw className="h-4 w-4 animate-spin" aria-hidden />
          Refreshing module snapshots...
        </p>
      ) : null}

      {canViewReports
      && (inventorySummary ?? salesSummary ?? payrollSummary ?? reportsSummary) === null ? (
        <p className="inline-flex items-center gap-1 text-xs text-foreground/65">
          <PackageSearch className="h-3.5 w-3.5" aria-hidden />
          Save data in modules to populate your overview cards.
        </p>
      ) : null}
    </section>
  );
}
