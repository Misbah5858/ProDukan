"use client";

import {
  Activity,
  AlertCircle,
  ArrowLeftRight,
  BarChart3,
  Box,
  Boxes,
  CircleDollarSign,
  Edit3,
  History,
  LineChart as LineChartIcon,
  PackagePlus,
  RefreshCcw,
  Search,
  Sparkles,
  Trash2,
  TriangleAlert,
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
import { ApiClientError } from "@/lib/api-client";
import { canManage } from "@/lib/access";
import { loadInterfacePreferences } from "@/lib/preferences";
import { useEscapeToClose } from "@/lib/use-escape-to-close";
import {
  createInventoryDummyDataRequest,
  createInventoryItemRequest,
  deleteInventoryItemRequest,
  fetchInventoryOverviewRequest,
  listInventoryItemsRequest,
  listInventoryMovementsRequest,
  adjustInventoryStockRequest,
  updateInventoryItemRequest,
} from "@/lib/inventory-client";
import type {
  InventoryItem,
  InventoryItemCreatePayload,
  InventoryItemUpdatePayload,
  InventoryOverviewResponse,
  StockEntry,
} from "@/types/inventory";

interface InventoryFormState {
  name: string;
  sku: string;
  category: string;
  unitPricePaisa: string;
  stockQuantity: string;
  reorderLevel: string;
  isActive: boolean;
}

type InventoryTab = "products" | "movements" | "stats";
type ProductModalMode = "create" | "edit";
type ProductStatusFilter = "all" | "active" | "inactive";

const STOCK_BUCKET_COLORS = ["#ef4444", "#f59e0b", "#14b8a6"];
const CATEGORY_BAR_COLOR = "#0ea5e9";
const PAGINATION_SIZE_OPTIONS: SelectOption[] = [
  { value: "10", label: "10" },
  { value: "20", label: "20" },
  { value: "30", label: "30" },
  { value: "40", label: "40" },
  { value: "50", label: "50" },
];
const PRODUCT_STATUS_FILTER_OPTIONS: SelectOption[] = [
  { value: "all", label: "All statuses" },
  { value: "active", label: "Active only" },
  { value: "inactive", label: "Inactive only" },
];
const PRODUCT_ACTIVE_STATE_OPTIONS: SelectOption[] = [
  { value: "active", label: "Active" },
  { value: "inactive", label: "Inactive" },
];

function formatPaisa(value: number): string {
  const rupees = value / 100;
  return new Intl.NumberFormat("en-PK", {
    style: "currency",
    currency: "PKR",
    maximumFractionDigits: 0,
  }).format(rupees);
}

function defaultFormState(): InventoryFormState {
  return {
    name: "",
    sku: "",
    category: "General",
    unitPricePaisa: "",
    stockQuantity: "",
    reorderLevel: "",
    isActive: true,
  };
}

function toFormState(item: InventoryItem): InventoryFormState {
  return {
    name: item.name,
    sku: item.sku,
    category: item.category,
    unitPricePaisa: String(item.unit_price_paisa),
    stockQuantity: String(item.stock_quantity),
    reorderLevel: String(item.reorder_level),
    isActive: item.is_active,
  };
}

function getStatusLabel(item: InventoryItem): string {
  if (!item.is_active) {
    return "Inactive";
  }

  if (item.stock_quantity <= 0) {
    return "Out of stock";
  }

  if (item.stock_quantity <= item.reorder_level) {
    return "Low stock";
  }

  return "Active";
}

function formatMovementTime(value: string): string {
  return new Intl.DateTimeFormat("en-PK", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function formatMovementActor(createdBy: string | null): string {
  return createdBy ? `User ${createdBy.slice(0, 8)}` : "System";
}

interface StockAdjustmentFormState {
  delta: string;
  reason: string;
  referenceType: string;
  referenceId: string;
}

function defaultAdjustmentFormState(): StockAdjustmentFormState {
  return {
    delta: "",
    reason: "",
    referenceType: "none",
    referenceId: "",
  };
}

const REFERENCE_TYPE_OPTIONS: SelectOption[] = [
  { value: "none", label: "No reference" },
  { value: "purchase", label: "Purchase order" },
  { value: "return", label: "Customer return" },
  { value: "damage", label: "Damage / shrinkage" },
  { value: "correction", label: "Stock correction" },
];

function getTabIcon(tab: InventoryTab) {
  if (tab === "products") {
    return Boxes;
  }

  if (tab === "movements") {
    return Activity;
  }

  return BarChart3;
}

export function InventoryModule() {
  const { session } = useAuth();
  const canManageInventory = canManage(session?.user.role);
  const [overview, setOverview] = useState<InventoryOverviewResponse | null>(null);
  const [allItems, setAllItems] = useState<InventoryItem[]>([]);

  const [showLowStockAlerts, setShowLowStockAlerts] = useState(true);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingItems, setIsLoadingItems] = useState(false);
  const [pageItems, setPageItems] = useState<InventoryItem[]>([]);
  const [pageTotal, setPageTotal] = useState(0);
  const [isLoadingPage, setIsLoadingPage] = useState(false);
  const [pageError, setPageError] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isChartReady, setIsChartReady] = useState(false);

  const [activeTab, setActiveTab] = useState<InventoryTab>("products");
  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState<ProductStatusFilter>("all");
  const [productsPageSize, setProductsPageSize] = useState(10);
  const [productsPage, setProductsPage] = useState(1);

  const [isProductModalOpen, setIsProductModalOpen] = useState(false);
  const [productModalMode, setProductModalMode] = useState<ProductModalMode>("create");
  const [editingItemId, setEditingItemId] = useState<string | null>(null);
  const [formState, setFormState] = useState<InventoryFormState>(defaultFormState());

  const [dummyCount, setDummyCount] = useState("10");
  const [isGeneratingDummy, setIsGeneratingDummy] = useState(false);
  const [dummyError, setDummyError] = useState<string | null>(null);
  const [dummyMessage, setDummyMessage] = useState<string | null>(null);

  const [isSavingProduct, setIsSavingProduct] = useState(false);
  const [isDeletingItemId, setIsDeletingItemId] = useState<string | null>(null);
  const [isTogglingItemId, setIsTogglingItemId] = useState<string | null>(null);
  const [productError, setProductError] = useState<string | null>(null);
  const [productMessage, setProductMessage] = useState<string | null>(null);

  const [adjustItem, setAdjustItem] = useState<InventoryItem | null>(null);
  const [adjustForm, setAdjustForm] = useState<StockAdjustmentFormState>(
    defaultAdjustmentFormState(),
  );
  const [isAdjusting, setIsAdjusting] = useState(false);
  const [adjustError, setAdjustError] = useState<string | null>(null);

  useEscapeToClose(isProductModalOpen || adjustItem !== null, () => {
    setIsProductModalOpen(false);
    setAdjustItem(null);
  });


  const [movementItemId, setMovementItemId] = useState("");
  const [movements, setMovements] = useState<StockEntry[]>([]);
  const [isLoadingMovements, setIsLoadingMovements] = useState(false);
  const [movementsError, setMovementsError] = useState<string | null>(null);

  const selectedMovementItem =
    allItems.find((item) => item.id === movementItemId) ?? allItems[0] ?? null;
  const activeMovementItemId = selectedMovementItem?.id ?? "";

  const totalProducts = overview?.summary.total_products ?? 0;
  const activeProducts = overview?.summary.active_products ?? 0;
  const lowStockProducts = overview?.summary.low_stock_products ?? 0;
  const inventoryValuePaisa = overview?.summary.inventory_value_paisa ?? 0;

  const loadInventoryData = useCallback(async (showLoading = true) => {
    if (showLoading) {
      setIsLoading(true);
    }
    setIsLoadingItems(true);
    setLoadError(null);

    try {
      // shortcut: categories and low-stock alerts use the first 100 items;
      // add dedicated endpoints when a shop regularly exceeds 100 products.
      const [overviewResponse, itemsResponse] = await Promise.all([
        fetchInventoryOverviewRequest(),
        listInventoryItemsRequest(100),
      ]);
      setOverview(overviewResponse);
      setAllItems(itemsResponse.items);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load inventory data right now.";
      setLoadError(message);
    } finally {
      if (showLoading) {
        setIsLoading(false);
      }
      setIsLoadingItems(false);
    }
  }, []);

  useEffect(() => {
    void loadInventoryData();
  }, [loadInventoryData]);

  const loadPageItems = useCallback(async () => {
    setIsLoadingPage(true);
    setPageError(null);

    try {
      const response = await listInventoryItemsRequest({
        limit: productsPageSize,
        offset: (productsPage - 1) * productsPageSize,
        q: searchQuery.trim() || undefined,
        category: categoryFilter !== "all" ? categoryFilter : undefined,
        status: statusFilter,
      });
      setPageItems(response.items);
      setPageTotal(response.total);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load products right now.";
      setPageError(message);
      setPageItems([]);
      setPageTotal(0);
    } finally {
      setIsLoadingPage(false);
    }
  }, [
    categoryFilter,
    productsPage,
    productsPageSize,
    searchQuery,
    statusFilter,
  ]);

  const loadMovements = useCallback(async (itemId: string) => {
    if (!itemId) {
      setMovements([]);
      return;
    }

    setIsLoadingMovements(true);
    setMovementsError(null);

    try {
      const response = await listInventoryMovementsRequest(itemId);
      setMovements(response.entries);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load stock movements right now.";
      setMovementsError(message);
      setMovements([]);
    } finally {
      setIsLoadingMovements(false);
    }
  }, []);

  useEffect(() => {
    if (activeTab !== "movements" || !activeMovementItemId) {
      return;
    }

    void loadMovements(activeMovementItemId);
  }, [activeMovementItemId, activeTab, loadMovements]);

  useEffect(() => {
    setShowLowStockAlerts(loadInterfacePreferences().showLowStockAlerts);
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setIsChartReady(true);
    }, 120);

    return () => {
      window.clearTimeout(timer);
    };
  }, []);

  const categoryChartData = useMemo(
    () =>
      (overview?.category_breakdown ?? []).map((point) => ({
        ...point,
        inventory_value_rupees: Math.round(point.inventory_value_paisa / 100),
      })),
    [overview],
  );

  const stockBucketData = useMemo(() => overview?.stock_level_buckets ?? [], [overview]);
  const activityData = useMemo(() => overview?.recent_activity ?? [], [overview]);

  const categoryOptions = useMemo(() => {
    const categories = Array.from(new Set(allItems.map((item) => item.category.trim())));
    categories.sort((left, right) => left.localeCompare(right));
    return categories;
  }, [allItems]);

  const categoryFilterOptions = useMemo<SelectOption[]>(() => {
    return [
      { value: "all", label: "All categories" },
      ...categoryOptions.map((category) => ({
        value: category,
        label: category,
      })),
    ];
  }, [categoryOptions]);

  const lowStockItems = useMemo(() => {
    return allItems
      .filter((item) => item.stock_quantity <= item.reorder_level)
      .sort((left, right) => {
        const leftGap = left.reorder_level - left.stock_quantity;
        const rightGap = right.reorder_level - right.stock_quantity;
        return rightGap - leftGap;
      });
  }, [allItems]);

  const movementItemOptions = useMemo<SelectOption[]>(() => {
    return allItems.map((item) => ({
      value: item.id,
      label: `${item.name} (${item.sku})`,
    }));
  }, [allItems]);

  const productsTotalPages = useMemo(() => {
    return Math.max(1, Math.ceil(pageTotal / productsPageSize));
  }, [pageTotal, productsPageSize]);

  useEffect(() => {
    setProductsPage(1);
  }, [searchQuery, categoryFilter, statusFilter]);

  useEffect(() => {
    const timer = window.setTimeout(
      () => {
        void loadPageItems();
      },
      searchQuery.trim() ? 300 : 0,
    );

    return () => {
      window.clearTimeout(timer);
    };
  }, [loadPageItems, searchQuery]);

  useEffect(() => {
    if (productsPage > productsTotalPages) {
      setProductsPage(productsTotalPages);
    }
  }, [productsPage, productsTotalPages]);

  function openCreateProductModal() {
    setProductModalMode("create");
    setEditingItemId(null);
    setFormState(defaultFormState());
    setProductError(null);
    setProductMessage(null);
    setIsProductModalOpen(true);
  }

  function openEditProductModal(item: InventoryItem) {
    setProductModalMode("edit");
    setEditingItemId(item.id);
    setFormState(toFormState(item));
    setProductError(null);
    setProductMessage(null);
    setIsProductModalOpen(true);
  }

  function closeProductModal() {
    setIsProductModalOpen(false);
  }

  async function handleSaveProduct(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setProductError(null);
    setProductMessage(null);

    const normalizedName = formState.name.trim();
    const normalizedSku = formState.sku.trim();
    const normalizedCategory = formState.category.trim();

    if (!normalizedName || !normalizedSku || !normalizedCategory) {
      setProductError("Name, SKU, and category are required.");
      return;
    }

    const unitPricePaisa = Number.parseInt(formState.unitPricePaisa, 10);
    const reorderLevel = Number.parseInt(formState.reorderLevel, 10);
    const stockQuantity =
      productModalMode === "create"
        ? Number.parseInt(formState.stockQuantity, 10)
        : null;

    if (
      Number.isNaN(unitPricePaisa)
      || Number.isNaN(reorderLevel)
      || (stockQuantity !== null && Number.isNaN(stockQuantity))
      || unitPricePaisa < 0
      || reorderLevel < 0
      || (stockQuantity !== null && stockQuantity < 0)
    ) {
      setProductError("Please enter valid numeric values for price, stock, and reorder level.");
      return;
    }

    const updatePayload: InventoryItemUpdatePayload = {
      name: normalizedName,
      sku: normalizedSku,
      category: normalizedCategory,
      unit_price_paisa: unitPricePaisa,
      reorder_level: reorderLevel,
      is_active: formState.isActive,
    };

    setIsSavingProduct(true);

    try {
      if (productModalMode === "create") {
        const createPayload: InventoryItemCreatePayload = {
          ...updatePayload,
          stock_quantity: stockQuantity ?? 0,
        };
        await createInventoryItemRequest(createPayload);
        setProductMessage("Product created successfully.");
      } else {
        if (!editingItemId) {
          setProductError("Unable to edit this product right now.");
          return;
        }

        await updateInventoryItemRequest(editingItemId, updatePayload);
        setProductMessage("Product updated successfully.");
      }

      setIsProductModalOpen(false);
      setFormState(defaultFormState());
      await loadInventoryData(false);
      void loadPageItems();
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to save this product right now.";
      setProductError(message);
    } finally {
      setIsSavingProduct(false);
    }
  }

  async function handleDeleteProduct(item: InventoryItem) {
    const shouldDelete = window.confirm(
      `Delete ${item.name}? This action cannot be undone.`,
    );
    if (!shouldDelete) {
      return;
    }

    setProductError(null);
    setProductMessage(null);
    setIsDeletingItemId(item.id);

    try {
      await deleteInventoryItemRequest(item.id);
      setProductMessage(`${item.name} was deleted.`);
      await loadInventoryData(false);
      void loadPageItems();
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to delete this product right now.";
      setProductError(message);
    } finally {
      setIsDeletingItemId(null);
    }
  }

  async function handleToggleProductActive(item: InventoryItem) {
    setProductError(null);
    setProductMessage(null);
    setIsTogglingItemId(item.id);

    try {
      await updateInventoryItemRequest(item.id, {
        name: item.name,
        sku: item.sku,
        category: item.category,
        unit_price_paisa: item.unit_price_paisa,
        reorder_level: item.reorder_level,
        is_active: !item.is_active,
      });
      setProductMessage(
        !item.is_active
          ? `${item.name} is now active.`
          : `${item.name} is now inactive.`,
      );
      await loadInventoryData(false);
      void loadPageItems();
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to update product status right now.";
      setProductError(message);
    } finally {
      setIsTogglingItemId(null);
    }
  }

  function openAdjustModal(item: InventoryItem) {
    setAdjustItem(item);
    setAdjustForm(defaultAdjustmentFormState());
    setAdjustError(null);
  }

  function closeAdjustModal() {
    setAdjustItem(null);
    setAdjustError(null);
  }

  async function handleAdjustStock(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!adjustItem) {
      return;
    }

    setAdjustError(null);

    const delta = Number.parseInt(adjustForm.delta, 10);
    const normalizedReason = adjustForm.reason.trim();

    if (Number.isNaN(delta) || delta === 0) {
      setAdjustError("Enter a non-zero stock change (use a negative number to remove stock).");
      return;
    }

    if (normalizedReason.length < 2) {
      setAdjustError("Enter a reason with at least 2 characters.");
      return;
    }

    const referenceId = adjustForm.referenceId.trim();
    if (adjustForm.referenceType !== "none" && !referenceId) {
      setAdjustError("Enter a reference id or choose 'No reference'.");
      return;
    }

    setIsAdjusting(true);

    try {
      const response = await adjustInventoryStockRequest(adjustItem.id, {
        delta,
        reason: normalizedReason,
        ...(adjustForm.referenceType !== "none"
          ? { reference_type: adjustForm.referenceType, reference_id: referenceId }
          : {}),
      });

      setProductMessage(
        `${adjustItem.name} adjusted by ${delta > 0 ? "+" : ""}${delta}. Stock is now ${response.item.stock_quantity}.`,
      );
      closeAdjustModal();
      await loadInventoryData(false);
      void loadPageItems();
      await loadMovements(adjustItem.id);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to adjust stock right now.";
      setAdjustError(message);
    } finally {
      setIsAdjusting(false);
    }
  }

  function openMovementsForItem(item: InventoryItem) {
    setMovementItemId(item.id);
    setActiveTab("movements");
  }

  async function handleGenerateDummyProducts() {
    setDummyError(null);
    setDummyMessage(null);

    const count = Number.parseInt(dummyCount, 10);
    if (Number.isNaN(count) || count < 1 || count > 100) {
      setDummyError("Dummy products count must be between 1 and 100.");
      return;
    }

    setIsGeneratingDummy(true);

    try {
      const response = await createInventoryDummyDataRequest({ count });
      setDummyMessage(`${response.created_items} dummy products created.`);
      await loadInventoryData(false);
      void loadPageItems();
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to generate dummy products right now.";
      setDummyError(message);
    } finally {
      setIsGeneratingDummy(false);
    }
  }

  if (isLoading && !overview) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Loading Inventory Module</CardTitle>
          <CardDescription>
            Gathering product and stock information for this shop.
          </CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (loadError && !overview) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Inventory Data Unavailable</CardTitle>
          <CardDescription>{loadError}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button onClick={() => void loadInventoryData()} variant="outline">
            <RefreshCcw className="mr-2 h-4 w-4" aria-hidden />
            Retry
          </Button>
        </CardContent>
      </Card>
    );
  }

  if (!overview) {
    return null;
  }

  const tabs: Array<{ value: InventoryTab; label: string }> = [
    { value: "products", label: "Products" },
    { value: "movements", label: "Movements" },
    { value: "stats", label: "Stats" },
  ];

  const inactiveCount = totalProducts - activeProducts;

  return (
    <>
      <section className="space-y-4">
      <h1 className="sr-only">Inventory Management</h1>
        <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
          <CardHeader className="space-y-2">
            <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">
              Operations Module
            </p>
            <CardTitle className="flex items-center gap-2">
              <Boxes className="h-5 w-5 text-accent" aria-hidden />
              Inventory Management
            </CardTitle>
            <CardDescription>
              Organize products with dedicated tabs for product management, stock movements, and insights.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
              <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
                <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Total Products</p>
                <p className="mt-2 text-2xl font-semibold text-foreground">{totalProducts}</p>
              </div>
              <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
                <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Active Products</p>
                <p className="mt-2 text-2xl font-semibold text-foreground">{activeProducts}</p>
              </div>
              <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
                <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Low Stock</p>
                <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-warning">
                  <TriangleAlert className="h-5 w-5" aria-hidden />
                  {lowStockProducts}
                </p>
              </div>
              <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
                <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Inventory Value</p>
                <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-foreground">
                  <CircleDollarSign className="h-5 w-5 text-accent" aria-hidden />
                  {formatPaisa(inventoryValuePaisa)}
                </p>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => void loadInventoryData(false)}
                disabled={isLoadingItems}
              >
                <RefreshCcw className="mr-2 h-4 w-4" aria-hidden />
                {isLoadingItems ? "Refreshing..." : "Refresh Data"}
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardContent className="pt-6">
            <div className="flex flex-wrap gap-2">
              {tabs.map((tab) => {
                const Icon = getTabIcon(tab.value);
                return (
                  <Button
                    key={tab.value}
                    type="button"
                    variant={activeTab === tab.value ? "solid" : "outline"}
                    onClick={() => setActiveTab(tab.value)}
                  >
                    <Icon className="mr-2 h-4 w-4" aria-hidden />
                    {tab.label}
                  </Button>
                );
              })}
            </div>
          </CardContent>
        </Card>

        {activeTab === "products" ? (
          <div className="space-y-4">
            <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
              <CardHeader>
                <CardTitle className="text-base">Products</CardTitle>
                <CardDescription>
                  Add, edit, delete, search, and control product status from one clean workspace.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap items-end justify-between gap-3">
                  {process.env.NODE_ENV !== "production" && canManageInventory ? (
                    <div className="flex flex-wrap items-end gap-2">
                      <div className="space-y-1">
                        <Label htmlFor="inventory-dummy-count">Dummy Products</Label>
                        <Input
                          id="inventory-dummy-count"
                          type="number"
                          min={1}
                          max={100}
                          value={dummyCount}
                          onChange={(event) => setDummyCount(event.target.value)}
                          className="w-28"
                        />
                      </div>
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() => void handleGenerateDummyProducts()}
                        disabled={isGeneratingDummy}
                      >
                        <Sparkles className="mr-2 h-4 w-4" aria-hidden />
                        {isGeneratingDummy ? "Generating..." : "Generate Dummy"}
                      </Button>
                    </div>
                  ) : null}

                  {canManageInventory ? (
                    <Button type="button" onClick={openCreateProductModal}>
                      <PackagePlus className="mr-2 h-4 w-4" aria-hidden />
                      Add Product
                    </Button>
                  ) : null}
                </div>

                <div className="flex gap-3 flex-wrap w-full">
                  <div className="space-y-1.5 flex-1">
                    <Label htmlFor="inventory-search">Search products</Label>
                    <div className="relative">
                      <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-foreground/65" aria-hidden />
                      <Input
                        id="inventory-search"
                        value={searchQuery}
                        onChange={(event) => setSearchQuery(event.target.value)}
                        placeholder="Search by name, SKU, or category"
                        className="pl-9"
                      />
                    </div>
                  </div>

                  <div className="flex gap-3 flex-wrap">
                    <div className="space-y-1.5">
                      <Label htmlFor="inventory-category-filter">Category</Label>
                      <Select
                        id="inventory-category-filter"
                        value={categoryFilter}
                        options={categoryFilterOptions}
                        onValueChange={(value) => setCategoryFilter(value)}
                      />
                    </div>

                    <div className="space-y-1.5">
                      <Label htmlFor="inventory-status-filter">Status</Label>
                      <Select
                        id="inventory-status-filter"
                        value={statusFilter}
                        options={PRODUCT_STATUS_FILTER_OPTIONS}
                        onValueChange={(value) => setStatusFilter(value as ProductStatusFilter)}
                      />
                    </div>
                  </div>
                </div>

                {productError ? (
                  <p className="inline-flex items-center gap-1 text-sm text-danger">
                    <AlertCircle className="h-4 w-4" aria-hidden />
                    {productError}
                  </p>
                ) : null}

                {productMessage ? (
                  <p className="inline-flex items-center gap-1 text-sm text-success">
                    <PackagePlus className="h-4 w-4" aria-hidden />
                    {productMessage}
                  </p>
                ) : null}

                {dummyError ? (
                  <p className="inline-flex items-center gap-1 text-sm text-danger">
                    <AlertCircle className="h-4 w-4" aria-hidden />
                    {dummyError}
                  </p>
                ) : null}

                {dummyMessage ? (
                  <p className="inline-flex items-center gap-1 text-sm text-success">
                    <Sparkles className="h-4 w-4" aria-hidden />
                    {dummyMessage}
                  </p>
                ) : null}
              </CardContent>
            </Card>

            <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
              <CardHeader>
                <CardTitle className="text-base">All Products</CardTitle>
                <CardDescription>
                  {pageTotal} product(s) shown. Active: {activeProducts} | Inactive: {inactiveCount}
                </CardDescription>
              </CardHeader>
              <CardContent>
                {isLoadingPage ? (
                  <p className="inline-flex items-center gap-1 text-sm text-foreground/65">
                    <RefreshCcw className="h-4 w-4 animate-spin" aria-hidden />
                    Loading products...
                  </p>
                ) : null}

                {pageError ? (
                  <p className="inline-flex items-center gap-1 text-sm text-danger">
                    <AlertCircle className="h-4 w-4" aria-hidden />
                    {pageError}
                  </p>
                ) : null}

                {!isLoadingPage && pageItems.length === 0 ? (
                  <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
                    No products match your current filters.
                  </p>
                ) : null}

                {pageItems.length > 0 ? (
                  <div className="space-y-3">
                    <div className="overflow-x-auto rounded-(--radius) border border-border/80 bg-background/60">
                      <table className="min-w-full text-sm">
                        <thead className="border-b border-border/80 bg-background/80 text-left text-xs uppercase tracking-[0.12em] text-foreground/65">
                          <tr>
                            <th className="px-3 py-2">Product</th>
                            <th className="px-3 py-2">Category</th>
                            <th className="px-3 py-2">Price</th>
                            <th className="px-3 py-2">Stock</th>
                            <th className="px-3 py-2">Reorder</th>
                            <th className="px-3 py-2">Status</th>
                            <th className="px-3 py-2">Actions</th>
                          </tr>
                        </thead>
                        <tbody>
                          {pageItems.map((item) => {
                            const isDeleting = isDeletingItemId === item.id;
                            const isToggling = isTogglingItemId === item.id;
                            const isLowStock = item.stock_quantity <= item.reorder_level;

                            return (
                              <tr
                                key={item.id}
                                className={`border-b border-border/60 text-foreground/85 ${
                                  isLowStock ? "bg-warning/5" : ""
                                }`}
                              >
                                <td className="px-3 py-3">
                                  <p className="font-medium text-foreground">{item.name}</p>
                                  <p className="text-xs text-foreground/65">SKU: {item.sku}</p>
                                </td>
                                <td className="px-3 py-3">{item.category}</td>
                                <td className="px-3 py-3">{formatPaisa(item.unit_price_paisa)}</td>
                                <td className="px-3 py-3">
                                  <span className={isLowStock ? "text-warning" : "text-foreground/85"}>
                                    {item.stock_quantity}
                                  </span>
                                </td>
                                <td className="px-3 py-3">{item.reorder_level}</td>
                                <td className="px-3 py-3">
                                  <span className="rounded-full border border-border bg-background px-2 py-1 text-xs text-foreground/75">
                                    {getStatusLabel(item)}
                                  </span>
                                </td>
                                <td className="px-3 py-3">
                                  <div className="flex flex-wrap gap-1.5">
                                    <Button
                                      type="button"
                                      size="sm"
                                      variant="outline"
                                      onClick={() => openAdjustModal(item)}
                                    >
                                      <ArrowLeftRight className="mr-1 h-3.5 w-3.5" aria-hidden />
                                      Adjust
                                    </Button>
                                    <Button
                                      type="button"
                                      size="sm"
                                      variant="outline"
                                      onClick={() => openMovementsForItem(item)}
                                    >
                                      <History className="mr-1 h-3.5 w-3.5" aria-hidden />
                                      History
                                    </Button>
                                    {canManageInventory ? (
                                      <>
                                        <Button
                                          type="button"
                                          size="sm"
                                          variant="outline"
                                          onClick={() => openEditProductModal(item)}
                                        >
                                          <Edit3 className="mr-1 h-3.5 w-3.5" aria-hidden />
                                          Edit
                                        </Button>
                                        <Button
                                          type="button"
                                          size="sm"
                                          variant="outline"
                                          onClick={() => void handleToggleProductActive(item)}
                                          disabled={isToggling}
                                        >
                                          {isToggling
                                            ? "Updating..."
                                            : item.is_active
                                              ? "Deactivate"
                                              : "Activate"}
                                        </Button>
                                        <Button
                                          type="button"
                                          size="sm"
                                          variant="outline"
                                          className="border-danger/50 text-danger hover:bg-danger/10"
                                          onClick={() => void handleDeleteProduct(item)}
                                          disabled={isDeleting}
                                        >
                                          <Trash2 className="mr-1 h-3.5 w-3.5" aria-hidden />
                                          {isDeleting ? "Deleting..." : "Delete"}
                                        </Button>
                                      </>
                                    ) : null}
                                  </div>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-(--radius) border border-border/70 bg-background/50 px-3 py-2">
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-foreground/65">Rows per page</span>
                        <div className="w-24">
                          <Select
                            id="inventory-page-size"
                            value={String(productsPageSize)}
                            options={PAGINATION_SIZE_OPTIONS}
                            onValueChange={(value) => {
                              setProductsPageSize(Number.parseInt(value, 10));
                              setProductsPage(1);
                            }}
                          />
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        <p className="text-xs text-foreground/65">
                          Page {productsPage} of {productsTotalPages}
                        </p>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => setProductsPage((page) => Math.max(1, page - 1))}
                          disabled={productsPage <= 1 || isLoadingPage}
                        >
                          Previous
                        </Button>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() =>
                            setProductsPage((page) => Math.min(productsTotalPages, page + 1))
                          }
                          disabled={productsPage >= productsTotalPages || isLoadingPage}
                        >
                          Next
                        </Button>
                      </div>
                    </div>
                  </div>
                ) : null}
              </CardContent>
            </Card>
          </div>
        ) : null}

        {activeTab === "movements" ? (
          <div className="space-y-4">
            <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
              <CardHeader>
                <CardTitle className="text-base">Stock Movement Ledger</CardTitle>
                <CardDescription>
                  Every stock change for the selected product, newest first. Stock is only changed through adjustments so the ledger stays complete.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap items-end justify-between gap-3">
                  <div className="min-w-56 flex-1 space-y-1.5 sm:flex-none">
                    <Label htmlFor="inventory-movements-item">Product</Label>
                    <Select
                      id="inventory-movements-item"
                      value={activeMovementItemId}
                      options={movementItemOptions}
                      onValueChange={(value) => setMovementItemId(value)}
                      disabled={movementItemOptions.length === 0}
                    />
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => void loadMovements(activeMovementItemId)}
                    disabled={!activeMovementItemId || isLoadingMovements}
                  >
                    <RefreshCcw className="mr-2 h-4 w-4" aria-hidden />
                    {isLoadingMovements ? "Refreshing..." : "Refresh Ledger"}
                  </Button>
                </div>

                {selectedMovementItem ? (
                  <p className="text-sm text-foreground/65">
                    Current stock:{" "}
                    <span
                      className={
                        selectedMovementItem.stock_quantity <= selectedMovementItem.reorder_level
                          ? "font-semibold text-warning"
                          : "font-semibold text-foreground"
                      }
                    >
                      {selectedMovementItem.stock_quantity}
                    </span>{" "}
                    · Reorder level: {selectedMovementItem.reorder_level}
                  </p>
                ) : null}

                {movementsError ? (
                  <p className="inline-flex items-center gap-1 text-sm text-danger">
                    <AlertCircle className="h-4 w-4" aria-hidden />
                    {movementsError}
                  </p>
                ) : null}

                {isLoadingMovements ? (
                  <p className="inline-flex items-center gap-1 text-sm text-foreground/65">
                    <RefreshCcw className="h-4 w-4 animate-spin" aria-hidden />
                    Loading stock movements...
                  </p>
                ) : null}

                {!isLoadingMovements && !movementsError && movements.length === 0 ? (
                  <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
                    No stock movements yet. Use Adjust to record the first change.
                  </p>
                ) : null}

                {movements.length > 0 ? (
                  <div className="overflow-x-auto rounded-(--radius) border border-border/80 bg-background/60">
                    <table className="min-w-full text-sm">
                      <thead className="border-b border-border/80 bg-background/80 text-left text-xs uppercase tracking-[0.12em] text-foreground/65">
                        <tr>
                          <th className="px-3 py-2">Time</th>
                          <th className="px-3 py-2">Change</th>
                          <th className="px-3 py-2">Reason</th>
                          <th className="px-3 py-2">Reference</th>
                          <th className="px-3 py-2">By</th>
                        </tr>
                      </thead>
                      <tbody>
                        {movements.map((entry) => (
                          <tr key={entry.id} className="border-b border-border/60 text-foreground/85">
                            <td className="whitespace-nowrap px-3 py-2">
                              {formatMovementTime(entry.created_at)}
                            </td>
                            <td
                              className={`px-3 py-2 font-semibold ${
                                entry.delta > 0 ? "text-success" : "text-danger"
                              }`}
                            >
                              {entry.delta > 0 ? "+" : ""}
                              {entry.delta}
                            </td>
                            <td className="px-3 py-2">{entry.reason}</td>
                            <td className="px-3 py-2">
                              {entry.reference_type
                                ? `${entry.reference_type} · ${entry.reference_id ?? ""}`
                                : "—"}
                            </td>
                            <td className="px-3 py-2">{formatMovementActor(entry.created_by)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <div
              className={`grid gap-4 ${
                showLowStockAlerts ? "xl:grid-cols-[1.3fr_1fr]" : ""
              }`}
            >
            <Card className="min-w-0 rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <LineChartIcon className="h-4 w-4 text-accent" aria-hidden />
                  Recent Product Additions
                </CardTitle>
                <CardDescription>Movement trend for new products added in the last 7 days.</CardDescription>
              </CardHeader>
              <CardContent
            className="h-72 min-w-0"
            role="img"
            aria-label="Product additions trend for the last seven days"
          >
                {isChartReady ? (
                  <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
                    <LineChart data={activityData} margin={{ top: 8, right: 10, left: 0, bottom: 8 }}>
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
                      />
                      <Line
                        type="monotone"
                        dataKey="items_added"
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

            {showLowStockAlerts ? (
            <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
              <CardHeader>
                <CardTitle className="text-base">Movement Alerts</CardTitle>
                <CardDescription>
                  Items requiring restock soon based on reorder level thresholds.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-2">
                {lowStockItems.length === 0 ? (
                  <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-success">
                    Healthy stock. No products are currently under reorder thresholds.
                  </p>
                ) : (
                  lowStockItems.slice(0, 12).map((item) => (
                    <div
                      key={item.id}
                      className="rounded-(--radius) border border-border/80 bg-background/70 p-3"
                    >
                      <p className="text-sm font-medium text-foreground">{item.name}</p>
                      <p className="text-xs text-foreground/65">SKU: {item.sku}</p>
                      <p className="mt-1 text-xs text-warning">
                        Stock {item.stock_quantity} / Reorder {item.reorder_level}
                      </p>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
            ) : null}
            </div>
          </div>
        ) : null}

        {activeTab === "stats" ? (
          <div className="space-y-4">
            <div className="grid gap-4 xl:grid-cols-3">
              <Card className="min-w-0 rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90 xl:col-span-2">
                <CardHeader>
                  <CardTitle className="text-base">Category Stock Value</CardTitle>
                  <CardDescription>Inventory value by category (PKR).</CardDescription>
                </CardHeader>
                <CardContent
                  className="h-64 min-w-0"
                  role="img"
                  aria-label="Inventory value by category"
                >
                  {isChartReady ? (
                    <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
                      <BarChart data={categoryChartData} margin={{ top: 8, right: 10, left: 0, bottom: 8 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
                        <XAxis dataKey="category" tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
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
                        <Bar dataKey="inventory_value_rupees" fill={CATEGORY_BAR_COLOR} radius={[8, 8, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="h-full animate-pulse rounded-(--radius) border border-border/70 bg-background/40" />
                  )}
                </CardContent>
              </Card>

              <Card className="min-w-0 rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
                <CardHeader>
                  <CardTitle className="text-base">Stock Health</CardTitle>
                  <CardDescription>Products grouped by stock level.</CardDescription>
                </CardHeader>
                <CardContent
                  className="h-64 min-w-0"
                  role="img"
                  aria-label="Inventory value by category"
                >
                  {isChartReady ? (
                    <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
                      <PieChart>
                        <Pie
                          data={stockBucketData}
                          dataKey="product_count"
                          nameKey="label"
                          innerRadius={48}
                          outerRadius={84}
                          paddingAngle={3}
                        >
                          {stockBucketData.map((entry, index) => (
                            <Cell key={entry.label} fill={STOCK_BUCKET_COLORS[index % STOCK_BUCKET_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip
                          contentStyle={{
                            background: "#0f172a",
                            border: "1px solid rgba(148, 163, 184, 0.3)",
                            borderRadius: 10,
                            color: "#f8fafc",
                          }}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="h-full animate-pulse rounded-(--radius) border border-border/70 bg-background/40" />
                  )}
                </CardContent>
              </Card>
            </div>

            <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
              <CardHeader>
                <CardTitle className="text-base">Inventory Insights</CardTitle>
                <CardDescription>Quick summary for stock planning and procurement.</CardDescription>
              </CardHeader>
              <CardContent className="grid gap-3 md:grid-cols-3">
                <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
                  <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Inactive Products</p>
                  <p className="mt-1 text-xl font-semibold text-foreground">{inactiveCount}</p>
                </div>
                <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
                  <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Tracked Categories</p>
                  <p className="mt-1 text-xl font-semibold text-foreground">{categoryOptions.length}</p>
                </div>
                <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
                  <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Products Requiring Action</p>
                  <p className="mt-1 text-xl font-semibold text-warning">{lowStockItems.length}</p>
                </div>
              </CardContent>
            </Card>
          </div>
        ) : null}

        {loadError ? (
          <p className="inline-flex items-center gap-1 text-sm text-warning">
            <AlertCircle className="h-4 w-4" aria-hidden />
            {loadError}
          </p>
        ) : null}

        <p className="inline-flex items-center gap-1 text-xs text-foreground/65">
          <Box className="h-3.5 w-3.5" aria-hidden />
          Inventory money values are stored in integer paisa to keep totals accurate.
        </p>
      </section>

      {isProductModalOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <button
            type="button"
            className="absolute inset-0 bg-black/65"
            aria-label="Close product modal"
            onClick={closeProductModal}
          />

          <Card className="relative z-10 w-full max-w-3xl rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/95">
            <CardHeader>
              <CardTitle>
                {productModalMode === "create" ? "Add Product" : "Edit Product"}
              </CardTitle>
              <CardDescription>
                Enter product details to keep inventory data accurate and manageable.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form className="space-y-3" onSubmit={handleSaveProduct}>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="inventory-modal-name">Product Name</Label>
                    <Input
                      id="inventory-modal-name"
                      autoFocus
                      value={formState.name}
                      onChange={(event) => {
                        setFormState((previousState) => ({
                          ...previousState,
                          name: event.target.value,
                        }));
                      }}
                      placeholder="Milk 1L"
                      required
                    />
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="inventory-modal-sku">SKU</Label>
                    <Input
                      id="inventory-modal-sku"
                      value={formState.sku}
                      onChange={(event) => {
                        setFormState((previousState) => ({
                          ...previousState,
                          sku: event.target.value,
                        }));
                      }}
                      placeholder="MILK-001"
                      required
                    />
                  </div>
                </div>

                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="inventory-modal-category">Category</Label>
                    <Input
                      id="inventory-modal-category"
                      value={formState.category}
                      onChange={(event) => {
                        setFormState((previousState) => ({
                          ...previousState,
                          category: event.target.value,
                        }));
                      }}
                      placeholder="General"
                      required
                    />
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="inventory-modal-price">Price (paisa)</Label>
                    <Input
                      id="inventory-modal-price"
                      type="number"
                      min={0}
                      value={formState.unitPricePaisa}
                      onChange={(event) => {
                        setFormState((previousState) => ({
                          ...previousState,
                          unitPricePaisa: event.target.value,
                        }));
                      }}
                      placeholder="15000"
                      required
                    />
                  </div>

                  {productModalMode === "create" ? (
                    <div className="space-y-1.5">
                      <Label htmlFor="inventory-modal-stock">Opening Stock Qty</Label>
                      <Input
                        id="inventory-modal-stock"
                        type="number"
                        min={0}
                        value={formState.stockQuantity}
                        onChange={(event) => {
                          setFormState((previousState) => ({
                            ...previousState,
                            stockQuantity: event.target.value,
                          }));
                        }}
                        placeholder="25"
                        required
                      />
                    </div>
                  ) : (
                    <div className="space-y-1.5">
                      <Label>Current Stock (read-only)</Label>
                      <p
                        id="inventory-modal-stock-readonly"
                        className="flex h-10 items-center rounded-(--radius) border border-border/80 bg-background/60 px-3 text-sm text-foreground/80"
                      >
                        {formState.stockQuantity}
                      </p>
                      <p className="text-xs text-foreground/65">
                        Use Adjust Stock to change stock and keep the ledger complete.
                      </p>
                    </div>
                  )}

                  <div className="space-y-1.5">
                    <Label htmlFor="inventory-modal-reorder">Reorder Level</Label>
                    <Input
                      id="inventory-modal-reorder"
                      type="number"
                      min={0}
                      value={formState.reorderLevel}
                      onChange={(event) => {
                        setFormState((previousState) => ({
                          ...previousState,
                          reorderLevel: event.target.value,
                        }));
                      }}
                      placeholder="5"
                      required
                    />
                  </div>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="inventory-modal-status">Product Status</Label>
                  <Select
                    id="inventory-modal-status"
                    value={formState.isActive ? "active" : "inactive"}
                    options={PRODUCT_ACTIVE_STATE_OPTIONS}
                    onValueChange={(value) => {
                      setFormState((previousState) => ({
                        ...previousState,
                        isActive: value === "active",
                      }));
                    }}
                  />
                </div>

                {productError ? (
                  <p className="inline-flex items-center gap-1 text-sm text-danger">
                    <AlertCircle className="h-4 w-4" aria-hidden />
                    {productError}
                  </p>
                ) : null}

                <div className="flex flex-wrap justify-end gap-2">
                  <Button type="button" variant="outline" onClick={closeProductModal}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={isSavingProduct}>
                    {isSavingProduct
                      ? productModalMode === "create"
                        ? "Saving..."
                        : "Updating..."
                      : productModalMode === "create"
                        ? "Save Product"
                        : "Update Product"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      ) : null}
      {adjustItem ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <button
            type="button"
            className="absolute inset-0 bg-black/65"
            aria-label="Close stock adjustment dialog"
            onClick={closeAdjustModal}
          />

          <Card
            role="dialog"
            aria-modal="true"
            aria-labelledby="inventory-adjust-title"
            className="relative z-10 w-full max-w-xl rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/95"
          >
            <CardHeader>
              <CardTitle id="inventory-adjust-title">Adjust Stock — {adjustItem.name}</CardTitle>
              <CardDescription>
                Current stock is {adjustItem.stock_quantity}. Enter a positive number to add stock
                or a negative number to remove it; every change is recorded in the ledger.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form className="space-y-3" onSubmit={handleAdjustStock}>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="inventory-adjust-delta">Stock Change</Label>
                    <Input
                      id="inventory-adjust-delta"
                      type="number"
                      autoFocus
                      step={1}
                      value={adjustForm.delta}
                      onChange={(event) => {
                        setAdjustForm((previousState) => ({
                          ...previousState,
                          delta: event.target.value,
                        }));
                      }}
                      placeholder="e.g. 10 or -3"
                      required
                    />
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="inventory-adjust-reason">Reason</Label>
                    <Input
                      id="inventory-adjust-reason"
                      value={adjustForm.reason}
                      onChange={(event) => {
                        setAdjustForm((previousState) => ({
                          ...previousState,
                          reason: event.target.value,
                        }));
                      }}
                      placeholder="Restock delivery"
                      maxLength={40}
                      required
                    />
                  </div>
                </div>

                {adjustForm.delta.trim() !== ""
                && !Number.isNaN(Number.parseInt(adjustForm.delta, 10)) ? (
                  <p className="text-sm text-foreground/70">
                    New stock level after this adjustment:{" "}
                    <span className="font-semibold text-foreground">
                      {adjustItem.stock_quantity + Number.parseInt(adjustForm.delta, 10)}
                    </span>
                    {adjustItem.stock_quantity + Number.parseInt(adjustForm.delta, 10) < 0 ? (
                      <span className="ml-2 text-danger">
                        This is below zero and will be rejected.
                      </span>
                    ) : null}
                  </p>
                ) : null}

                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="inventory-adjust-reference-type">Reference</Label>
                    <Select
                      id="inventory-adjust-reference-type"
                      value={adjustForm.referenceType}
                      options={REFERENCE_TYPE_OPTIONS}
                      onValueChange={(value) => {
                        setAdjustForm((previousState) => ({
                          ...previousState,
                          referenceType: value,
                        }));
                      }}
                    />
                  </div>

                  {adjustForm.referenceType !== "none" ? (
                    <div className="space-y-1.5">
                      <Label htmlFor="inventory-adjust-reference-id">Reference ID</Label>
                      <Input
                        id="inventory-adjust-reference-id"
                        value={adjustForm.referenceId}
                        onChange={(event) => {
                          setAdjustForm((previousState) => ({
                            ...previousState,
                            referenceId: event.target.value,
                          }));
                        }}
                        placeholder="PO-1042"
                        maxLength={64}
                        required
                      />
                    </div>
                  ) : null}
                </div>

                {adjustError ? (
                  <p className="inline-flex items-center gap-1 text-sm text-danger">
                    <AlertCircle className="h-4 w-4" aria-hidden />
                    {adjustError}
                  </p>
                ) : null}

                <div className="flex flex-wrap justify-end gap-2">
                  <Button type="button" variant="outline" onClick={closeAdjustModal}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={isAdjusting}>
                    {isAdjusting ? "Applying..." : "Apply Adjustment"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </>
  );
}
