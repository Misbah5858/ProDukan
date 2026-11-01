"use client";

import {
  AlertCircle,
  BarChart3,
  Boxes,
  CalendarDays,
  CircleDollarSign,
  Download,
  PackageSearch,
  RefreshCcw,
  ShoppingBag,
  TrendingUp,
  UsersRound,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Select,
  type SelectOption,
} from "@/components/ui";
import { useAuth } from "@/auth/AuthProvider";
import { canManage } from "@/lib/access";
import { ApiClientError } from "@/lib/api-client";
import {
  REPORT_MODULES,
  downloadReportExportRequest,
  fetchReportsOverviewRangeRequest,
  type ReportExportFormat,
  type ReportExportType,
  type ReportModule,
} from "@/lib/reports-client";
import type { ReportsOverviewResponse } from "@/types/reports";

type TrendMetric = "revenue" | "payroll";

const PERIOD_OPTIONS: SelectOption[] = [
  { value: "7", label: "Last 7 days" },
  { value: "14", label: "Last 14 days" },
  { value: "30", label: "Last 30 days" },
  { value: "60", label: "Last 60 days" },
  { value: "90", label: "Last 90 days" },
];

const METRIC_OPTIONS: SelectOption[] = [
  { value: "revenue", label: "Sales Revenue" },
  { value: "payroll", label: "Paid Payroll" },
];

const EXPORT_TYPE_OPTIONS: SelectOption[] = [
  { value: "sales", label: "Sales orders" },
  { value: "inventory", label: "Inventory items" },
  { value: "payroll", label: "Payroll entries" },
  { value: "audit", label: "Audit trail (owner only)" },
];

const MODULE_FILTER_OPTIONS: Array<{ value: ReportModule; label: string }> = [
  { value: "sales", label: "Sales" },
  { value: "inventory", label: "Inventory" },
  { value: "payroll", label: "Payroll" },
];

const MODULE_COLORS: Record<string, string> = {
  sales: "#14b8a6",
  inventory: "#0ea5e9",
  payroll: "#f59e0b",
};

function formatPaisa(value: number): string {
  const rupees = value / 100;
  return new Intl.NumberFormat("en-PK", {
    style: "currency",
    currency: "PKR",
    maximumFractionDigits: 0,
  }).format(rupees);
}

function formatModuleLabel(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function toInputDate(value: Date): string {
  const year = value.getFullYear();
  const month = String(value.getMonth() + 1).padStart(2, "0");
  const day = String(value.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function daysAgoInput(days: number): string {
  const value = new Date();
  value.setDate(value.getDate() - days);
  return toInputDate(value);
}

interface ReportsQueryState {
  periodDays: number;
  start?: string;
  end?: string;
  modules: ReportModule[];
}

export function ReportsModule() {
  const { session } = useAuth();
  const isOwner = session?.user.role === "owner";
  const canExport = canManage(session?.user.role);

  const [overview, setOverview] = useState<ReportsOverviewResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [periodDays, setPeriodDays] = useState("14");
  const [rangeMode, setRangeMode] = useState<"preset" | "custom">("preset");
  const [customStart, setCustomStart] = useState(daysAgoInput(13));
  const [customEnd, setCustomEnd] = useState(toInputDate(new Date()));
  const [selectedModules, setSelectedModules] = useState<ReportModule[]>([
    ...REPORT_MODULES,
  ]);
  const [trendMetric, setTrendMetric] = useState<TrendMetric>("revenue");

  const [exportType, setExportType] = useState<ReportExportType>("sales");
  const [isExporting, setIsExporting] = useState<ReportExportFormat | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);
  const [exportMessage, setExportMessage] = useState<string | null>(null);

  const loadOverview = useCallback(
    async (query: ReportsQueryState, showLoading = true) => {
      if (showLoading) {
        setIsLoading(true);
      }

      setLoadError(null);

      try {
        const response = await fetchReportsOverviewRangeRequest(query);
        setOverview(response);
      } catch (error) {
        const message =
          error instanceof ApiClientError
            ? error.message
            : "Unable to load reports right now.";
        setLoadError(message);
      } finally {
        if (showLoading) {
          setIsLoading(false);
        }
      }
    },
    [],
  );

  const activeQuery = useMemo<ReportsQueryState>(() => {
    const parsedPeriodDays = Number.parseInt(periodDays, 10);
    return {
      periodDays: Number.isNaN(parsedPeriodDays) ? 14 : parsedPeriodDays,
      modules: selectedModules,
      ...(rangeMode === "custom"
        ? { start: customStart, end: customEnd }
        : {}),
    };
  }, [customEnd, customStart, periodDays, rangeMode, selectedModules]);

  useEffect(() => {
    if (activeQuery.start && activeQuery.end && activeQuery.start > activeQuery.end) {
      setLoadError("Start date must be on or before the end date.");
      return;
    }

    void loadOverview(activeQuery);
  }, [activeQuery, loadOverview]);

  function toggleModule(moduleName: ReportModule) {
    setSelectedModules((previousModules) => {
      if (previousModules.includes(moduleName)) {
        if (previousModules.length === 1) {
          return previousModules;
        }
        return previousModules.filter((entry) => entry !== moduleName);
      }
      return [...previousModules, moduleName];
    });
  }

  function handleExport(format: ReportExportFormat) {
    setExportError(null);
    setExportMessage(null);
    setIsExporting(format);

    void downloadReportExportRequest({
      exportType,
      exportFormat: format,
      periodDays: activeQuery.periodDays,
      start: activeQuery.start,
      end: activeQuery.end,
    })
      .then(() => {
        setExportMessage(
          `${format.toUpperCase()} export downloaded for ${exportType}.`,
        );
      })
      .catch((error: unknown) => {
        const message =
          error instanceof ApiClientError
            ? error.message
            : "Unable to download this export right now.";
        setExportError(message);
      })
      .finally(() => {
        setIsExporting(null);
      });
  }

  const dailyChartData = useMemo(
    () =>
      (overview?.daily_performance ?? []).map((point) => ({
        day: point.day,
        order_count: point.order_count,
        revenue_rupees: Math.round(point.revenue_paisa / 100),
        payroll_rupees: Math.round(point.payroll_paid_paisa / 100),
      })),
    [overview],
  );

  const moduleDistributionData = useMemo(
    () =>
      (overview?.module_distribution ?? []).map((point) => ({
        module: point.module,
        value_rupees: Math.round(point.value_paisa / 100),
        value_paisa: point.value_paisa,
      })),
    [overview],
  );

  const selectedTrendConfig =
    trendMetric === "revenue"
      ? {
        dataKey: "revenue_rupees",
        label: "Sales Revenue",
        color: "#14b8a6",
      }
      : {
        dataKey: "payroll_rupees",
        label: "Paid Payroll",
        color: "#f59e0b",
      };

  const hasRangeActivity =
    (overview?.daily_performance ?? []).some(
      (point) => point.order_count > 0 || point.payroll_paid_paisa > 0,
    ) || (overview?.top_products.length ?? 0) > 0;

  const availableExportTypes = EXPORT_TYPE_OPTIONS.filter(
    (option) => option.value !== "audit" || isOwner,
  );

  if (isLoading && !overview) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Loading Reports Module</CardTitle>
          <CardDescription>Building trend lines and business summaries.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (loadError && !overview) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Reports Unavailable</CardTitle>
          <CardDescription>{loadError}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button onClick={() => void loadOverview(activeQuery, false)} variant="outline">
            <RefreshCcw className="mr-2 h-4 w-4" aria-hidden />
            Retry
          </Button>
        </CardContent>
      </Card>
    );
  }

  const summary = overview?.summary;

  return (
    <section className="space-y-4">
      <h1 className="sr-only">Reports</h1>
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
        <CardHeader className="space-y-2">
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Operations Module</p>
          <CardTitle className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5 text-accent" aria-hidden />
            Reports
          </CardTitle>
          <CardDescription>
            Consolidated trends across sales, inventory, and payroll for one tenant.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <div className="space-y-1.5">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Reporting Window</p>
              <Select
                value={periodDays}
                options={PERIOD_OPTIONS}
                onValueChange={(value) => {
                  setPeriodDays(value);
                  setRangeMode("preset");
                }}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="reports-custom-start">Custom Start</Label>
              <Input
                id="reports-custom-start"
                type="date"
                value={customStart}
                onChange={(event) => {
                  setCustomStart(event.target.value);
                  setRangeMode("custom");
                }}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="reports-custom-end">Custom End</Label>
              <Input
                id="reports-custom-end"
                type="date"
                value={customEnd}
                onChange={(event) => {
                  setCustomEnd(event.target.value);
                  setRangeMode("custom");
                }}
              />
            </div>
            <div className="space-y-1.5">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Trend Metric</p>
              <Select
                value={trendMetric}
                options={METRIC_OPTIONS}
                onValueChange={(value) => setTrendMetric(value as TrendMetric)}
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 text-xs uppercase tracking-[0.12em] text-foreground/65">
              <CalendarDays className="h-3.5 w-3.5" aria-hidden />
              Modules
            </span>
            {MODULE_FILTER_OPTIONS.map((option) => {
              const isSelected = selectedModules.includes(option.value);
              return (
                <Button
                  key={option.value}
                  type="button"
                  size="sm"
                  variant={isSelected ? "solid" : "outline"}
                  disabled={isSelected && selectedModules.length === 1}
                  onClick={() => toggleModule(option.value)}
                >
                  {option.label}
                </Button>
              );
            })}
          </div>

          <p className="text-xs text-foreground/65">
            Range: {overview?.range_start ?? "—"} to {overview?.range_end ?? "—"}
            {rangeMode === "custom" ? " · custom dates" : " · preset window"}
            {" · "}
            {selectedModules.map(formatModuleLabel).join(", ")}
          </p>

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Total Orders</p>
              <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-foreground">
                <ShoppingBag className="h-5 w-5 text-accent" aria-hidden />
                {summary?.total_orders ?? 0}
              </p>
            </div>
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Low Stock Products</p>
              <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-warning">
                <PackageSearch className="h-5 w-5" aria-hidden />
                {summary?.low_stock_products ?? 0}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">Paid Revenue</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="inline-flex items-center gap-1 text-xl font-semibold text-foreground">
              <CircleDollarSign className="h-5 w-5 text-accent" aria-hidden />
              {formatPaisa(summary?.paid_revenue_paisa ?? 0)}
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">Inventory Value</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="inline-flex items-center gap-1 text-xl font-semibold text-foreground">
              <Boxes className="h-5 w-5 text-accent" aria-hidden />
              {formatPaisa(summary?.inventory_value_paisa ?? 0)}
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">Payroll Committed</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="inline-flex items-center gap-1 text-xl font-semibold text-foreground">
              <UsersRound className="h-5 w-5 text-accent" aria-hidden />
              {formatPaisa(summary?.payroll_committed_paisa ?? 0)}
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">Payroll Paid</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="inline-flex items-center gap-1 text-xl font-semibold text-foreground">
              <TrendingUp className="h-5 w-5 text-accent" aria-hidden />
              {formatPaisa(summary?.payroll_paid_paisa ?? 0)}
            </p>
          </CardContent>
        </Card>
      </div>

      {!hasRangeActivity ? (
        <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
          No sales or payroll activity in this range. Widen the dates or select more modules.
        </p>
      ) : null}

      <div className="grid gap-4 xl:grid-cols-[1.3fr_1fr]">
        <Card className="min-w-0 rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">{selectedTrendConfig.label} Trend</CardTitle>
            <CardDescription>Daily movement in PKR for selected reporting window.</CardDescription>
          </CardHeader>
          <CardContent
            className="h-64 min-w-0"
            role="img"
            aria-label="Selected report metric trend"
          >
            <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
              <LineChart data={dailyChartData} margin={{ top: 8, right: 10, left: 0, bottom: 8 }}>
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
                  dataKey={selectedTrendConfig.dataKey}
                  stroke={selectedTrendConfig.color}
                  strokeWidth={3}
                  dot={{ r: 4, fill: selectedTrendConfig.color }}
                  activeDot={{ r: 6 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card className="min-w-0 rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">Module Value Distribution</CardTitle>
            <CardDescription>Revenue, inventory value, and payroll commitment mix.</CardDescription>
          </CardHeader>
          <CardContent
            className="h-64 min-w-0"
            role="img"
            aria-label="Value distribution across selected modules"
          >
            <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
              <PieChart>
                <Pie
                  data={moduleDistributionData}
                  dataKey="value_rupees"
                  nameKey="module"
                  innerRadius={48}
                  outerRadius={84}
                  paddingAngle={3}
                >
                  {moduleDistributionData.map((entry) => (
                    <Cell
                      key={entry.module}
                      fill={MODULE_COLORS[entry.module] ?? "#94a3b8"}
                    />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: "#0f172a",
                    border: "1px solid rgba(148, 163, 184, 0.3)",
                    borderRadius: 10,
                    color: "#f8fafc",
                  }}
                  formatter={(value) => formatPaisa(Number(value) * 100)}
                  labelFormatter={(value) => formatModuleLabel(String(value))}
                />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Daily Orders Pulse</CardTitle>
          <CardDescription>Order count trend over the selected period.</CardDescription>
        </CardHeader>
        <CardContent
          className="h-64 min-w-0"
          role="img"
          aria-label="Daily order count for the selected range"
        >
          <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
            <BarChart data={dailyChartData} margin={{ top: 8, right: 10, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
              <XAxis dataKey="day" tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
              <YAxis allowDecimals={false} tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
              <Tooltip
                contentStyle={{
                  background: "#0f172a",
                  border: "1px solid rgba(148, 163, 184, 0.3)",
                  borderRadius: 10,
                  color: "#f8fafc",
                }}
                formatter={(value) => Number(value)}
              />
              <Bar dataKey="order_count" fill="#0ea5e9" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Top Products</CardTitle>
          <CardDescription>
            Ranked by quantity sold in the selected range, then revenue.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {(overview?.top_products.length ?? 0) === 0 ? (
            <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
              No product sales in this range yet.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-(--radius) border border-border/80 bg-background/60">
              <table className="min-w-full text-sm">
                <thead className="border-b border-border/80 bg-background/80 text-left text-xs uppercase tracking-[0.12em] text-foreground/65">
                  <tr>
                    <th className="px-3 py-2">#</th>
                    <th className="px-3 py-2">Product</th>
                    <th className="px-3 py-2">Quantity</th>
                    <th className="px-3 py-2">Revenue</th>
                  </tr>
                </thead>
                <tbody>
                  {(overview?.top_products ?? []).map((product, index) => (
                    <tr key={product.product_id} className="border-b border-border/60 text-foreground/85">
                      <td className="px-3 py-2 text-foreground/65">{index + 1}</td>
                      <td className="px-3 py-2">
                        <p className="font-medium text-foreground">{product.product_name}</p>
                        <p className="text-xs text-foreground/65">SKU: {product.product_sku}</p>
                      </td>
                      <td className="px-3 py-2">{product.quantity}</td>
                      <td className="px-3 py-2">{formatPaisa(product.revenue_paisa)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Download className="h-4 w-4 text-accent" aria-hidden />
            Export Reports
          </CardTitle>
          <CardDescription>
            Downloads use the selected date range. CSV is capped at 10,000 rows and PDF at 2,000 rows.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="max-w-sm space-y-1.5">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Dataset</p>
            <Select
              value={exportType}
              options={availableExportTypes}
              onValueChange={(value) => setExportType(value as ReportExportType)}
            />
          </div>

          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              variant="outline"
              disabled={isExporting !== null}
              onClick={() => handleExport("csv")}
            >
              <Download className="mr-2 h-4 w-4" aria-hidden />
              {isExporting === "csv" ? "Preparing CSV..." : "Download CSV"}
            </Button>
            <Button
              type="button"
              variant="outline"
              disabled={isExporting !== null}
              onClick={() => handleExport("pdf")}
            >
              <Download className="mr-2 h-4 w-4" aria-hidden />
              {isExporting === "pdf" ? "Preparing PDF..." : "Download PDF"}
            </Button>
          </div>

          {exportError ? (
            <p className="inline-flex items-center gap-1 text-sm text-danger">
              <AlertCircle className="h-4 w-4" aria-hidden />
              {exportError}
            </p>
          ) : null}

          {exportMessage ? (
            <p className="inline-flex items-center gap-1 text-sm text-success">
              <Download className="h-4 w-4" aria-hidden />
              {exportMessage}
            </p>
          ) : null}
        </CardContent>
      </Card>

      {loadError ? (
        <p className="inline-flex items-center gap-1 text-sm text-warning">
          <AlertCircle className="h-4 w-4" aria-hidden />
          {loadError}
        </p>
      ) : null}

      {isLoading ? (
        <p className="inline-flex items-center gap-1 text-sm text-foreground/65">
          <RefreshCcw className="h-4 w-4 animate-spin" aria-hidden />
          Refreshing reports...
        </p>
      ) : null}
    </section>
  );
}
