"use client";

import {
  AlertCircle,
  BadgeDollarSign,
  CircleDollarSign,
  CreditCard,
  Eye,
  HandCoins,
  Hourglass,
  ListFilter,
  PackageCheck,
  Plus,
  RefreshCcw,
  ShoppingCart,
  Trash2,
  Wallet,
  XCircle,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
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
import { useEscapeToClose } from "@/lib/use-escape-to-close";
import { ApiClientError } from "@/lib/api-client";
import { listInventoryItemsRequest } from "@/lib/inventory-client";
import {
  createSalesOrderRequest,
  fetchSalesOverviewRequest,
  listSalesOrdersRequest,
  updateSalesOrderStatusRequest,
} from "@/lib/sales-client";
import type { InventoryItem } from "@/types/inventory";
import type {
  SalesOrder,
  SalesOrderCreatePayload,
  SalesOrderStatus,
  SalesOverviewResponse,
  SalesPaymentMethod,
} from "@/types/sales";

interface SalesFormState {
  orderCode: string;
  customerName: string;
  status: SalesOrderStatus;
  paymentMethod: SalesPaymentMethod;
}

interface SalesLineItemState {
  key: number;
  productId: string;
  quantity: string;
}

const STATUS_COLORS: Record<SalesOrderStatus, string> = {
  paid: "#14b8a6",
  pending: "#f59e0b",
  cancelled: "#ef4444",
};

const PAYMENT_COLORS = ["#0ea5e9", "#22c55e", "#f59e0b", "#8b5cf6"];

const ORDER_STATUS_OPTIONS: SelectOption[] = [
  { value: "paid", label: "Paid" },
  { value: "pending", label: "Pending" },
  { value: "cancelled", label: "Cancelled" },
];

const PAYMENT_METHOD_OPTIONS: SelectOption[] = [
  { value: "cash", label: "Cash" },
  { value: "card", label: "Card" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "wallet", label: "Wallet" },
];

const PAGINATION_SIZE_OPTIONS: SelectOption[] = [
  { value: "10", label: "10" },
  { value: "20", label: "20" },
  { value: "30", label: "30" },
  { value: "40", label: "40" },
  { value: "50", label: "50" },
];

function formatPaisa(value: number): string {
  const rupees = value / 100;
  return new Intl.NumberFormat("en-PK", {
    style: "currency",
    currency: "PKR",
    maximumFractionDigits: 0,
  }).format(rupees);
}

function formatStatusLabel(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function formatPaymentMethod(value: SalesPaymentMethod): string {
  return value
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function defaultFormState(): SalesFormState {
  return {
    orderCode: "",
    customerName: "Walk-in Customer",
    status: "paid",
    paymentMethod: "cash",
  };
}

function defaultLineItem(key: number): SalesLineItemState {
  return { key, productId: "", quantity: "1" };
}

export function SalesModule() {
  const { session } = useAuth();
  const canManageSales = canManage(session?.user.role);
  const [overview, setOverview] = useState<SalesOverviewResponse | null>(null);
  const [inventoryItems, setInventoryItems] = useState<InventoryItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isChartReady, setIsChartReady] = useState(false);

  const [formState, setFormState] = useState<SalesFormState>(defaultFormState());
  const [lineItems, setLineItems] = useState<SalesLineItemState[]>([
    defaultLineItem(1),
  ]);
  const [nextLineKey, setNextLineKey] = useState(2);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  const [selectedOrder, setSelectedOrder] = useState<SalesOrder | null>(null);
  const [isCancelling, setIsCancelling] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);

  useEscapeToClose(selectedOrder !== null, () => setSelectedOrder(null));

  const [isShowingAllOrders, setIsShowingAllOrders] = useState(false);
  const [isLoadingAllOrders, setIsLoadingAllOrders] = useState(false);
  const [allOrders, setAllOrders] = useState<SalesOrder[]>([]);
  const [ordersTotal, setOrdersTotal] = useState(0);
  const [ordersPageSize, setOrdersPageSize] = useState(10);
  const [ordersPage, setOrdersPage] = useState(1);

  const loadOverview = useCallback(async (showLoading = true) => {
    if (showLoading) {
      setIsLoading(true);
    }

    setLoadError(null);

    try {
      const [response, itemsResponse] = await Promise.all([
        fetchSalesOverviewRequest(),
        listInventoryItemsRequest(100),
      ]);
      setOverview(response);
      setInventoryItems(itemsResponse.items);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load sales data right now.";
      setLoadError(message);
    } finally {
      if (showLoading) {
        setIsLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setIsChartReady(true);
    }, 120);

    return () => {
      window.clearTimeout(timer);
    };
  }, []);

  const statusChartData = useMemo(
    () => overview?.status_breakdown ?? [],
    [overview],
  );

  const paymentChartData = useMemo(
    () => overview?.payment_method_breakdown ?? [],
    [overview],
  );

  const dailyRevenueData = useMemo(
    () =>
      (overview?.daily_revenue ?? []).map((point) => ({
        ...point,
        revenue_rupees: Math.round(point.revenue_paisa / 100),
      })),
    [overview],
  );

  const productOptions = useMemo<SelectOption[]>(() => {
    return inventoryItems.map((item) => ({
      value: item.id,
      label: `${item.name} · ${item.sku} · ${item.stock_quantity} in stock`,
      disabled: !item.is_active || item.stock_quantity <= 0,
    }));
  }, [inventoryItems]);

  const estimatedTotalPaisa = useMemo(() => {
    return lineItems.reduce((total, line) => {
      const item = inventoryItems.find(
        (candidate) => candidate.id === line.productId,
      );
      const quantity = Number.parseInt(line.quantity, 10);
      if (!item || Number.isNaN(quantity) || quantity < 1) {
        return total;
      }
      return total + item.unit_price_paisa * quantity;
    }, 0);
  }, [inventoryItems, lineItems]);

  const visibleOrders = useMemo(() => {
    if (isShowingAllOrders) {
      return allOrders;
    }
    return overview?.recent_orders ?? [];
  }, [isShowingAllOrders, allOrders, overview?.recent_orders]);

  const ordersTotalPages = useMemo(() => {
    if (!isShowingAllOrders) {
      return 1;
    }
    return Math.max(1, Math.ceil(ordersTotal / ordersPageSize));
  }, [isShowingAllOrders, ordersPageSize, ordersTotal]);

  async function loadAllOrders(
    targetPage = ordersPage,
    pageSize = ordersPageSize,
  ) {
    setIsLoadingAllOrders(true);
    try {
      const response = await listSalesOrdersRequest(
        pageSize,
        (targetPage - 1) * pageSize,
      );
      setAllOrders(response.items);
      setOrdersTotal(response.total);
      setOrdersPage(targetPage);
      setIsShowingAllOrders(true);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load full order list right now.";
      setActionError(message);
    } finally {
      setIsLoadingAllOrders(false);
    }
  }

  function updateLineItem(key: number, patch: Partial<SalesLineItemState>) {
    setLineItems((previousItems) =>
      previousItems.map((line) =>
        line.key === key ? { ...line, ...patch } : line,
      ),
    );
  }

  function addLineItem() {
    setLineItems((previousItems) => [
      ...previousItems,
      defaultLineItem(nextLineKey),
    ]);
    setNextLineKey((currentKey) => currentKey + 1);
  }

  function removeLineItem(key: number) {
    setLineItems((previousItems) =>
      previousItems.length > 1
        ? previousItems.filter((line) => line.key !== key)
        : previousItems,
    );
  }

  async function handleCreateOrder(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setActionError(null);
    setActionMessage(null);

    const normalizedCustomer = formState.customerName.trim();
    if (normalizedCustomer.length < 2) {
      setActionError("Enter a customer name with at least 2 characters.");
      return;
    }

    const chosenLines = lineItems.filter((line) => line.productId !== "");
    if (chosenLines.length === 0) {
      setActionError("Add at least one product to the order.");
      return;
    }

    const seenProductIds = new Set<string>();
    const items: SalesOrderCreatePayload["items"] = [];
    for (const line of chosenLines) {
      const quantity = Number.parseInt(line.quantity, 10);
      if (Number.isNaN(quantity) || quantity < 1) {
        setActionError("Each product needs a quantity of at least 1.");
        return;
      }
      if (seenProductIds.has(line.productId)) {
        setActionError("Each product can appear only once in an order.");
        return;
      }
      seenProductIds.add(line.productId);
      items.push({ product_id: line.productId, quantity });
    }

    const payload: SalesOrderCreatePayload = {
      customer_name: normalizedCustomer,
      status: formState.status,
      payment_method: formState.paymentMethod,
      items,
    };

    const normalizedOrderCode = formState.orderCode.trim();
    if (normalizedOrderCode) {
      payload.order_code = normalizedOrderCode;
    }

    setIsSubmitting(true);

    try {
      const createdOrder = await createSalesOrderRequest(payload);
      setActionMessage(
        `Order ${createdOrder.order_code} saved. Server total: ${formatPaisa(createdOrder.total_amount_paisa)}.`,
      );
      setSelectedOrder(createdOrder);
      setDetailError(null);
      setFormState(defaultFormState());
      setLineItems([defaultLineItem(1)]);
      setNextLineKey(2);
      await loadOverview(false);
      if (isShowingAllOrders) {
        await loadAllOrders(ordersPage);
      }
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to save order right now.";
      setActionError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  function openOrderDetail(order: SalesOrder) {
    setSelectedOrder(order);
    setDetailError(null);
  }

  async function handleCancelOrder() {
    if (!selectedOrder) {
      return;
    }

    setDetailError(null);
    setIsCancelling(true);

    try {
      const updatedOrder = await updateSalesOrderStatusRequest(
        selectedOrder.id,
        "cancelled",
      );
      setSelectedOrder(updatedOrder);
      setActionMessage(
        `Order ${updatedOrder.order_code} cancelled. Stock was restored once.`,
      );
      await loadOverview(false);
      if (isShowingAllOrders) {
        await loadAllOrders(ordersPage);
      }
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to cancel this order right now.";
      setDetailError(message);
    } finally {
      setIsCancelling(false);
    }
  }

  function handleToggleOrderView() {
    setActionError(null);
    if (isShowingAllOrders) {
      setIsShowingAllOrders(false);
      setOrdersPage(1);
      return;
    }

    void loadAllOrders(1);
  }

  if (isLoading && !overview) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Loading Sales Module</CardTitle>
          <CardDescription>Gathering order and revenue metrics.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (loadError && !overview) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Sales Data Unavailable</CardTitle>
          <CardDescription>{loadError}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button onClick={() => void loadOverview()} variant="outline">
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
      <h1 className="sr-only">Sales & Orders</h1>
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
        <CardHeader className="space-y-2">
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Operations Module</p>
          <CardTitle className="flex items-center gap-2">
            <ShoppingCart className="h-5 w-5 text-accent" aria-hidden />
            Sales & Orders
          </CardTitle>
          <CardDescription>
            Track order status, payment mix, and daily revenue trends from one screen.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Total Orders</p>
            <p className="mt-2 text-2xl font-semibold text-foreground">{summary?.total_orders ?? 0}</p>
          </div>
          <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Paid Orders</p>
            <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-success">
              <PackageCheck className="h-5 w-5" aria-hidden />
              {summary?.paid_orders ?? 0}
            </p>
          </div>
          <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Pending Orders</p>
            <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-warning">
              <Hourglass className="h-5 w-5" aria-hidden />
              {summary?.pending_orders ?? 0}
            </p>
          </div>
          <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Revenue</p>
            <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-foreground">
              <CircleDollarSign className="h-5 w-5 text-accent" aria-hidden />
              {formatPaisa(summary?.revenue_paisa ?? 0)}
            </p>
          </div>
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Add Order</CardTitle>
          <CardDescription>Create one sales order manually.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-3" onSubmit={handleCreateOrder}>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="sales-order-code">Order Code (optional)</Label>
                <Input
                  id="sales-order-code"
                  value={formState.orderCode}
                  onChange={(event) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      orderCode: event.target.value,
                    }))
                  }
                  placeholder="Auto-generated, e.g. ORD-1001"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="sales-customer-name">Customer Name</Label>
                <Input
                  id="sales-customer-name"
                  value={formState.customerName}
                  onChange={(event) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      customerName: event.target.value,
                    }))
                  }
                  placeholder="Walk-in Customer"
                  required
                />
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="sales-status">Status</Label>
                <Select
                  id="sales-status"
                  value={formState.status}
                  options={ORDER_STATUS_OPTIONS}
                  onValueChange={(value) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      status: value as SalesOrderStatus,
                    }))
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="sales-payment-method">Payment Method</Label>
                <Select
                  id="sales-payment-method"
                  value={formState.paymentMethod}
                  options={PAYMENT_METHOD_OPTIONS}
                  onValueChange={(value) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      paymentMethod: value as SalesPaymentMethod,
                    }))
                  }
                />
              </div>
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <Label>Items</Label>
                <span className="text-xs text-foreground/65">
                  Totals are calculated by the server from product prices.
                </span>
              </div>

              {lineItems.map((line, index) => (
                <div
                  key={line.key}
                  className="grid items-end gap-2 rounded-(--radius) border border-border/70 bg-background/60 p-3 sm:grid-cols-[1fr_7rem_auto]"
                >
                  <div className="space-y-1.5">
                    <Label htmlFor={`sales-line-product-${line.key}`}>
                      Product {index + 1}
                    </Label>
                    <Select
                      id={`sales-line-product-${line.key}`}
                      value={line.productId}
                      options={productOptions}
                      onValueChange={(value) => updateLineItem(line.key, { productId: value })}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor={`sales-line-quantity-${line.key}`}>Quantity</Label>
                    <Input
                      id={`sales-line-quantity-${line.key}`}
                      type="number"
                      min={1}
                      value={line.quantity}
                      onChange={(event) =>
                        updateLineItem(line.key, { quantity: event.target.value })
                      }
                    />
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    className="border-danger/50 text-danger hover:bg-danger/10"
                    disabled={lineItems.length === 1}
                    onClick={() => removeLineItem(line.key)}
                  >
                    <Trash2 className="h-4 w-4" aria-hidden />
                    <span className="sr-only">Remove item {index + 1}</span>
                  </Button>
                </div>
              ))}

              <div className="flex flex-wrap items-center justify-between gap-2">
                <Button type="button" variant="outline" size="sm" onClick={addLineItem}>
                  <Plus className="mr-2 h-4 w-4" aria-hidden />
                  Add Item
                </Button>
                <p className="text-sm text-foreground/70">
                  Estimated total:{" "}
                  <span className="font-semibold text-foreground">
                    {formatPaisa(estimatedTotalPaisa)}
                  </span>
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button type="submit" disabled={isSubmitting}>
                <BadgeDollarSign className="mr-2 h-4 w-4" aria-hidden />
                {isSubmitting ? "Saving..." : "Save Order"}
              </Button>
            </div>

            {actionError ? (
              <p className="inline-flex items-center gap-1 text-sm text-danger">
                <AlertCircle className="h-4 w-4" aria-hidden />
                {actionError}
              </p>
            ) : null}

            {actionMessage ? (
              <p className="inline-flex items-center gap-1 text-sm text-success">
                <PackageCheck className="h-4 w-4" aria-hidden />
                {actionMessage}
              </p>
            ) : null}
          </form>
        </CardContent>
      </Card>

      <div className="grid gap-4 xl:grid-cols-3">
        <Card className="min-w-0 rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90 xl:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">Order Status Mix</CardTitle>
            <CardDescription>Order count by status.</CardDescription>
          </CardHeader>
          <CardContent
            className="h-64 min-w-0"
            role="img"
            aria-label="Order count by status"
          >
            {isChartReady ? (
              <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
                <BarChart data={statusChartData} margin={{ top: 8, right: 10, left: 0, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
                  <XAxis dataKey="status" tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
                  <Tooltip
                    contentStyle={{
                      background: "#0f172a",
                      border: "1px solid rgba(148, 163, 184, 0.3)",
                      borderRadius: 10,
                      color: "#f8fafc",
                    }}
                    formatter={(value) => Number(value)}
                    labelFormatter={(value) => formatStatusLabel(String(value))}
                  />
                  <Bar dataKey="order_count" radius={[8, 8, 0, 0]}>
                    {statusChartData.map((entry) => (
                      <Cell
                        key={entry.status}
                        fill={STATUS_COLORS[entry.status]}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full animate-pulse rounded-(--radius) border border-border/70 bg-background/40" />
            )}
          </CardContent>
        </Card>

        <Card className="min-w-0 rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">Payment Methods</CardTitle>
            <CardDescription>Order count by payment method.</CardDescription>
          </CardHeader>
          <CardContent
            className="h-64 min-w-0"
            role="img"
            aria-label="Order count by status"
          >
            {isChartReady ? (
              <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
                <PieChart>
                  <Pie
                    data={paymentChartData}
                    dataKey="order_count"
                    nameKey="payment_method"
                    innerRadius={48}
                    outerRadius={84}
                    paddingAngle={3}
                  >
                    {paymentChartData.map((entry, index) => (
                      <Cell key={entry.payment_method} fill={PAYMENT_COLORS[index % PAYMENT_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: "#0f172a",
                      border: "1px solid rgba(148, 163, 184, 0.3)",
                      borderRadius: 10,
                      color: "#f8fafc",
                    }}
                    formatter={(value) => Number(value)}
                    labelFormatter={(value) => formatPaymentMethod(value as SalesPaymentMethod)}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full animate-pulse rounded-(--radius) border border-border/70 bg-background/40" />
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.3fr_1fr]">
        <Card className="min-w-0 rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">Daily Revenue (Paid Orders)</CardTitle>
            <CardDescription>Last 7 days in PKR.</CardDescription>
          </CardHeader>
          <CardContent
            className="h-64 min-w-0"
            role="img"
            aria-label="Order count by status"
          >
            {isChartReady ? (
              <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
                <LineChart data={dailyRevenueData} margin={{ top: 8, right: 10, left: 0, bottom: 8 }}>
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
            ) : (
              <div className="h-full animate-pulse rounded-(--radius) border border-border/70 bg-background/40" />
            )}
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <div className="flex items-start justify-between gap-2">
              <div>
                <CardTitle className="text-base">Recent Orders</CardTitle>
                <CardDescription>
                  {isShowingAllOrders
                    ? "Showing orders with server-side pagination."
                    : "Latest order activity in this shop."}
                </CardDescription>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleToggleOrderView}
                disabled={isLoadingAllOrders}
              >
                <ListFilter className="mr-2 h-3.5 w-3.5" aria-hidden />
                {isLoadingAllOrders ? "Loading..." : isShowingAllOrders ? "Show recent" : "See all orders"}
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-2">
            {visibleOrders.map((order) => (
              <div key={order.id} className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
                <div className="flex items-center justify-between gap-2 text-sm font-medium text-foreground">
                  <span>{order.order_code}</span>
                  <span>{formatPaisa(order.total_amount_paisa)}</span>
                </div>
                <p className="mt-1 text-xs text-foreground/70">{order.customer_name}</p>
                <div className="mt-1 flex flex-wrap items-center justify-between gap-2">
                  <p className="inline-flex items-center gap-1 text-xs text-foreground/70">
                    {order.payment_method === "cash" ? <HandCoins className="h-3.5 w-3.5" aria-hidden /> : null}
                    {order.payment_method === "card" ? <CreditCard className="h-3.5 w-3.5" aria-hidden /> : null}
                    {order.payment_method === "wallet" ? <Wallet className="h-3.5 w-3.5" aria-hidden /> : null}
                    {order.payment_method === "bank_transfer" ? <BadgeDollarSign className="h-3.5 w-3.5" aria-hidden /> : null}
                    <span>{formatPaymentMethod(order.payment_method)}</span>
                    <span className="mx-1">•</span>
                    <span className="inline-flex items-center gap-1">
                      {order.status === "cancelled" ? <XCircle className="h-3.5 w-3.5 text-danger" aria-hidden /> : null}
                      {formatStatusLabel(order.status)}
                    </span>
                  </p>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => openOrderDetail(order)}
                  >
                    <Eye className="mr-1 h-3.5 w-3.5" aria-hidden />
                    View
                  </Button>
                </div>
              </div>
            ))}

            {isShowingAllOrders && visibleOrders.length > 0 ? (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-(--radius) border border-border/70 bg-background/50 px-3 py-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs text-foreground/65">Rows per page</span>
                  <div className="w-24">
                    <Select
                      id="sales-orders-page-size"
                      value={String(ordersPageSize)}
                      options={PAGINATION_SIZE_OPTIONS}
                      onValueChange={(value) => {
                        const nextPageSize = Number.parseInt(value, 10);
                        setOrdersPageSize(nextPageSize);
                        setOrdersPage(1);
                        if (isShowingAllOrders) {
                          void loadAllOrders(1, nextPageSize);
                        }
                      }}
                    />
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <p className="text-xs text-foreground/65">
                    Page {ordersPage} of {ordersTotalPages}
                  </p>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void loadAllOrders(Math.max(1, ordersPage - 1))}
                    disabled={ordersPage <= 1 || isLoadingAllOrders}
                  >
                    Previous
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      void loadAllOrders(Math.min(ordersTotalPages, ordersPage + 1))
                    }
                    disabled={ordersPage >= ordersTotalPages || isLoadingAllOrders}
                  >
                    Next
                  </Button>
                </div>
              </div>
            ) : null}

            {visibleOrders.length === 0 ? (
              <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
                Add one order to populate this list.
              </p>
            ) : null}
          </CardContent>
        </Card>
      </div>

      {loadError ? (
        <p className="inline-flex items-center gap-1 text-sm text-warning">
          <AlertCircle className="h-4 w-4" aria-hidden />
          {loadError}
        </p>
      ) : null}

      {isLoading ? (
        <p className="inline-flex items-center gap-1 text-sm text-foreground/65">
          <RefreshCcw className="h-4 w-4 animate-spin" aria-hidden />
          Refreshing sales data...
        </p>
      ) : null}

      {selectedOrder ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <button
            type="button"
            className="absolute inset-0 bg-black/65"
            aria-label="Close order detail"
            onClick={() => setSelectedOrder(null)}
          />

          <Card
            role="dialog"
            aria-modal="true"
            aria-labelledby="sales-detail-title"
            className="relative z-10 max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/95"
          >
            <CardHeader>
              <CardTitle id="sales-detail-title">
                Order {selectedOrder.order_code}
              </CardTitle>
              <CardDescription>
                {selectedOrder.customer_name} ·{" "}
                {formatPaymentMethod(selectedOrder.payment_method)} ·{" "}
                {formatStatusLabel(selectedOrder.status)}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex flex-wrap gap-2">
                <span className="rounded-full border border-border bg-background px-3 py-1 text-xs uppercase tracking-[0.12em] text-foreground/75">
                  Status: {formatStatusLabel(selectedOrder.status)}
                </span>
                <span className="rounded-full border border-border bg-background px-3 py-1 text-xs uppercase tracking-[0.12em] text-foreground/75">
                  Items: {selectedOrder.items.length}
                </span>
              </div>

              {selectedOrder.items.length === 0 ? (
                <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
                  This order has no line items.
                </p>
              ) : (
                <div className="overflow-x-auto rounded-(--radius) border border-border/80 bg-background/60">
                  <table className="min-w-full text-sm">
                    <thead className="border-b border-border/80 bg-background/80 text-left text-xs uppercase tracking-[0.12em] text-foreground/65">
                      <tr>
                        <th className="px-3 py-2">Product</th>
                        <th className="px-3 py-2">Qty</th>
                        <th className="px-3 py-2">Unit Price</th>
                        <th className="px-3 py-2">Line Total</th>
                        <th className="px-3 py-2">Stock Effect</th>
                      </tr>
                    </thead>
                    <tbody>
                      {selectedOrder.items.map((item) => (
                        <tr key={item.product_id} className="border-b border-border/60 text-foreground/85">
                          <td className="px-3 py-2">
                            <p className="font-medium text-foreground">{item.product_name}</p>
                            <p className="text-xs text-foreground/65">SKU: {item.product_sku}</p>
                          </td>
                          <td className="px-3 py-2">{item.quantity}</td>
                          <td className="px-3 py-2">{formatPaisa(item.unit_price_paisa)}</td>
                          <td className="px-3 py-2">{formatPaisa(item.line_total_paisa)}</td>
                          <td
                            className={`px-3 py-2 font-medium ${
                              selectedOrder.status === "cancelled"
                                ? "text-success"
                                : "text-warning"
                            }`}
                          >
                            {selectedOrder.status === "cancelled"
                              ? `+${item.quantity} restored`
                              : `-${item.quantity} deducted`}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="flex items-center justify-between rounded-(--radius) border border-border/80 bg-background/70 px-3 py-2 text-sm">
                <span className="font-medium text-foreground">Order Total (server)</span>
                <span className="text-lg font-semibold text-foreground">
                  {formatPaisa(selectedOrder.total_amount_paisa)}
                </span>
              </div>

              <p className="text-xs text-foreground/65">
                {selectedOrder.status === "cancelled"
                  ? "This order is cancelled. Stock was restored once and cancelling again will not change stock."
                  : "Stock for each item was deducted when this order was created."}
              </p>

              {detailError ? (
                <p className="inline-flex items-center gap-1 text-sm text-danger">
                  <AlertCircle className="h-4 w-4" aria-hidden />
                  {detailError}
                </p>
              ) : null}

              <div className="flex flex-wrap justify-end gap-2">
                {canManageSales && selectedOrder.status !== "cancelled" ? (
                  <Button
                    type="button"
                    variant="outline"
                    className="border-danger/50 text-danger hover:bg-danger/10"
                    disabled={isCancelling}
                    onClick={() => void handleCancelOrder()}
                  >
                    <XCircle className="mr-2 h-4 w-4" aria-hidden />
                    {isCancelling ? "Cancelling..." : "Cancel Order"}
                  </Button>
                ) : null}
                <Button type="button" variant="outline" onClick={() => setSelectedOrder(null)}>
                  Close
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </section>
  );
}
