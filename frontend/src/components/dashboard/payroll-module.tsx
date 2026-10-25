"use client";

import {
  AlertCircle,
  BadgeDollarSign,
  Building2,
  CalendarClock,
  CircleDollarSign,
  CreditCard,
  HandCoins,
  Hourglass,
  History,
  ListFilter,
  Pencil,
  RefreshCcw,
  UserPlus,
  UserRound,
  UsersRound,
  UserX,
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
import { ApiClientError } from "@/lib/api-client";
import { useEscapeToClose } from "@/lib/use-escape-to-close";
import {
  createPayrollEmployeeRequest,
  createPayrollEntryRequest,
  deactivatePayrollEmployeeRequest,
  fetchPayrollEmployeeHistoryRequest,
  fetchPayrollOverviewRequest,
  listPayrollEmployeesRequest,
  listPayrollEntriesRequest,
  updatePayrollEmployeeRequest,
} from "@/lib/payroll-client";
import type {
  PayrollEmployee,
  PayrollEntry,
  PayrollEntryCreatePayload,
  PayrollOverviewResponse,
  PayrollPaymentMethod,
  PayrollPaymentStatus,
} from "@/types/payroll";

interface PayrollFormState {
  employeeId: string;
  periodStart: string;
  periodEnd: string;
  paymentStatus: PayrollPaymentStatus;
  paymentMethod: PayrollPaymentMethod;
  grossSalaryPaisa: string;
  bonusPaisa: string;
  deductionsPaisa: string;
  payoutDate: string;
}

interface EmployeeFormState {
  name: string;
  roleTitle: string;
  phone: string;
  code: string;
  isActive: boolean;
}

const STATUS_COLORS: Record<PayrollPaymentStatus, string> = {
  paid: "#14b8a6",
  scheduled: "#f59e0b",
  on_hold: "#ef4444",
};

const METHOD_COLORS = ["#0ea5e9", "#22c55e", "#f59e0b"];

const PAYOUT_STATUS_OPTIONS: SelectOption[] = [
  { value: "paid", label: "Paid" },
  { value: "scheduled", label: "Scheduled" },
  { value: "on_hold", label: "On Hold" },
];

const PAYOUT_METHOD_OPTIONS: SelectOption[] = [
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "cash", label: "Cash" },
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

function toInputDate(value: Date): string {
  const year = value.getFullYear();
  const month = String(value.getMonth() + 1).padStart(2, "0");
  const day = String(value.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function currentPayPeriod(): { start: string; end: string } {
  const now = new Date();
  return {
    start: toInputDate(new Date(now.getFullYear(), now.getMonth(), 1)),
    end: toInputDate(new Date(now.getFullYear(), now.getMonth() + 1, 0)),
  };
}

function formatPeriod(entry: PayrollEntry): string {
  return `${entry.period_start} to ${entry.period_end}`;
}

function formatStatusLabel(value: PayrollPaymentStatus): string {
  if (value === "on_hold") {
    return "On Hold";
  }
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function formatPaymentMethod(value: PayrollPaymentMethod): string {
  return value
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function defaultFormState(): PayrollFormState {
  const period = currentPayPeriod();
  return {
    employeeId: "",
    periodStart: period.start,
    periodEnd: period.end,
    paymentStatus: "scheduled",
    paymentMethod: "bank_transfer",
    grossSalaryPaisa: "",
    bonusPaisa: "0",
    deductionsPaisa: "0",
    payoutDate: "",
  };
}

function defaultEmployeeFormState(): EmployeeFormState {
  return {
    name: "",
    roleTitle: "Sales Associate",
    phone: "",
    code: "",
    isActive: true,
  };
}

export function PayrollModule() {
  const [overview, setOverview] = useState<PayrollOverviewResponse | null>(null);
  const [employees, setEmployees] = useState<PayrollEmployee[]>([]);
  const [isLoadingEmployees, setIsLoadingEmployees] = useState(false);
  const [employeesError, setEmployeesError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isChartReady, setIsChartReady] = useState(false);

  const [formState, setFormState] = useState<PayrollFormState>(defaultFormState());

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  const [employeeModalMode, setEmployeeModalMode] = useState<"create" | "edit" | null>(null);
  const [editingEmployeeId, setEditingEmployeeId] = useState<string | null>(null);
  const [employeeForm, setEmployeeForm] = useState<EmployeeFormState>(
    defaultEmployeeFormState(),
  );
  const [employeeFormError, setEmployeeFormError] = useState<string | null>(null);
  const [isSavingEmployee, setIsSavingEmployee] = useState(false);
  const [isDeactivatingEmployeeId, setIsDeactivatingEmployeeId] = useState<string | null>(null);

  const [historyEmployee, setHistoryEmployee] = useState<PayrollEmployee | null>(null);
  const [historyEntries, setHistoryEntries] = useState<PayrollEntry[]>([]);
  const [historyTotalPages, setHistoryTotalPages] = useState(1);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [historyPage, setHistoryPage] = useState(1);

  useEscapeToClose(
    employeeModalMode !== null || historyEmployee !== null,
    () => {
      setEmployeeModalMode(null);
      setHistoryEmployee(null);
    },
  );

  const [isShowingAllEntries, setIsShowingAllEntries] = useState(false);
  const [isLoadingAllEntries, setIsLoadingAllEntries] = useState(false);
  const [allEntries, setAllEntries] = useState<PayrollEntry[]>([]);
  const [entriesTotal, setEntriesTotal] = useState(0);
  const [entriesPageSize, setEntriesPageSize] = useState(10);
  const [entriesPage, setEntriesPage] = useState(1);

  const loadOverview = useCallback(async (showLoading = true) => {
    if (showLoading) {
      setIsLoading(true);
    }

    setLoadError(null);

    setIsLoadingEmployees(true);
    setEmployeesError(null);

    try {
      const [response, employeesResponse] = await Promise.all([
        fetchPayrollOverviewRequest(),
        listPayrollEmployeesRequest(),
      ]);
      setOverview(response);
      setEmployees(employeesResponse.items);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load payroll data right now.";
      setLoadError(message);
      setEmployeesError(message);
    } finally {
      if (showLoading) {
        setIsLoading(false);
      }
      setIsLoadingEmployees(false);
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

  const methodChartData = useMemo(
    () => overview?.payment_method_breakdown ?? [],
    [overview],
  );

  const cycleChartData = useMemo(
    () =>
      (overview?.cycle_payouts ?? []).map((point) => ({
        ...point,
        total_net_rupees: Math.round(point.total_net_paisa / 100),
      })),
    [overview],
  );

  const activeEmployeeOptions = useMemo<SelectOption[]>(() => {
    return employees
      .filter((employee) => employee.is_active)
      .map((employee) => ({
        value: employee.id,
        label: `${employee.name} · ${employee.code}`,
      }));
  }, [employees]);

  const selectedEmployee =
    employees.find((employee) => employee.id === formState.employeeId) ?? null;

  const netPreviewPaisa = useMemo(() => {
    const grossSalaryPaisa = Number.parseInt(formState.grossSalaryPaisa, 10);
    const bonusPaisa = Number.parseInt(formState.bonusPaisa || "0", 10);
    const deductionsPaisa = Number.parseInt(formState.deductionsPaisa || "0", 10);

    if ([grossSalaryPaisa, bonusPaisa, deductionsPaisa].some(Number.isNaN)) {
      return null;
    }

    return grossSalaryPaisa + bonusPaisa - deductionsPaisa;
  }, [
    formState.bonusPaisa,
    formState.deductionsPaisa,
    formState.grossSalaryPaisa,
  ]);

  const visibleEntries = useMemo(() => {
    if (isShowingAllEntries) {
      return allEntries;
    }
    return overview?.recent_entries ?? [];
  }, [isShowingAllEntries, allEntries, overview?.recent_entries]);

  const entriesTotalPages = useMemo(() => {
    if (!isShowingAllEntries) {
      return 1;
    }
    return Math.max(1, Math.ceil(entriesTotal / entriesPageSize));
  }, [entriesPageSize, entriesTotal, isShowingAllEntries]);

  async function loadAllEntries(
    targetPage = entriesPage,
    pageSize = entriesPageSize,
  ) {
    setIsLoadingAllEntries(true);
    try {
      const response = await listPayrollEntriesRequest(
        pageSize,
        (targetPage - 1) * pageSize,
      );
      setAllEntries(response.items);
      setEntriesTotal(response.total);
      setEntriesPage(targetPage);
      setIsShowingAllEntries(true);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load full payroll list right now.";
      setActionError(message);
    } finally {
      setIsLoadingAllEntries(false);
    }
  }

  function openCreateEmployeeModal() {
    setEmployeeModalMode("create");
    setEditingEmployeeId(null);
    setEmployeeForm(defaultEmployeeFormState());
    setEmployeeFormError(null);
  }

  function openEditEmployeeModal(employee: PayrollEmployee) {
    setEmployeeModalMode("edit");
    setEditingEmployeeId(employee.id);
    setEmployeeForm({
      name: employee.name,
      roleTitle: employee.role_title,
      phone: employee.phone ?? "",
      code: employee.code,
      isActive: employee.is_active,
    });
    setEmployeeFormError(null);
  }

  function closeEmployeeModal() {
    setEmployeeModalMode(null);
    setEditingEmployeeId(null);
  }

  async function handleSaveEmployee(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setEmployeeFormError(null);

    const normalizedName = employeeForm.name.trim();
    const normalizedRole = employeeForm.roleTitle.trim();
    const normalizedPhone = employeeForm.phone.trim();
    const normalizedCode = employeeForm.code.trim();

    if (normalizedName.length < 2 || normalizedRole.length < 2) {
      setEmployeeFormError("Name and role must each have at least 2 characters.");
      return;
    }

    setIsSavingEmployee(true);

    try {
      if (employeeModalMode === "create") {
        await createPayrollEmployeeRequest({
          name: normalizedName,
          role_title: normalizedRole,
          phone: normalizedPhone || null,
          ...(normalizedCode ? { code: normalizedCode } : {}),
        });
        setActionMessage(`${normalizedName} added to the team.`);
      } else {
        if (!editingEmployeeId) {
          setEmployeeFormError("Unable to edit this employee right now.");
          return;
        }

        await updatePayrollEmployeeRequest(editingEmployeeId, {
          name: normalizedName,
          role_title: normalizedRole,
          phone: normalizedPhone || null,
          is_active: employeeForm.isActive,
        });
        setActionMessage(`${normalizedName} updated.`);
      }

      closeEmployeeModal();
      await loadOverview(false);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to save this employee right now.";
      setEmployeeFormError(message);
    } finally {
      setIsSavingEmployee(false);
    }
  }

  async function handleDeactivateEmployee(employee: PayrollEmployee) {
    const shouldDeactivate = window.confirm(
      `Deactivate ${employee.name}? Payroll history is kept.`,
    );
    if (!shouldDeactivate) {
      return;
    }

    setActionError(null);
    setActionMessage(null);
    setIsDeactivatingEmployeeId(employee.id);

    try {
      await deactivatePayrollEmployeeRequest(employee.id);
      if (formState.employeeId === employee.id) {
        setFormState((previousState) => ({ ...previousState, employeeId: "" }));
      }
      setActionMessage(`${employee.name} deactivated.`);
      await loadOverview(false);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to deactivate this employee right now.";
      setActionError(message);
    } finally {
      setIsDeactivatingEmployeeId(null);
    }
  }

  async function loadEmployeeHistory(
    employee: PayrollEmployee,
    targetPage: number,
  ) {
    setHistoryEmployee(employee);
    setHistoryError(null);
    setHistoryPage(targetPage);
    setIsLoadingHistory(true);

    try {
      const response = await fetchPayrollEmployeeHistoryRequest(
        employee.id,
        10,
        (targetPage - 1) * 10,
      );
      setHistoryEntries(response.items);
      setHistoryTotalPages(Math.max(1, Math.ceil(response.total / 10)));
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load employee history right now.";
      setHistoryError(message);
      setHistoryEntries([]);
      setHistoryTotalPages(1);
    } finally {
      setIsLoadingHistory(false);
    }
  }

  function openEmployeeHistory(employee: PayrollEmployee) {
    void loadEmployeeHistory(employee, 1);
  }

  async function handleCreatePayrollEntry(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setActionError(null);
    setActionMessage(null);

    if (!formState.employeeId) {
      setActionError("Select an employee for this payroll entry.");
      return;
    }

    if (!formState.periodStart || !formState.periodEnd) {
      setActionError("Enter both period start and period end dates.");
      return;
    }

    if (formState.periodEnd < formState.periodStart) {
      setActionError("Period end must be on or after period start.");
      return;
    }

    const grossSalaryPaisa = Number.parseInt(formState.grossSalaryPaisa, 10);
    const bonusPaisa = Number.parseInt(formState.bonusPaisa || "0", 10);
    const deductionsPaisa = Number.parseInt(formState.deductionsPaisa || "0", 10);

    if ([grossSalaryPaisa, bonusPaisa, deductionsPaisa].some(Number.isNaN)) {
      setActionError("Please enter valid numeric amounts in paisa.");
      return;
    }

    if (grossSalaryPaisa + bonusPaisa - deductionsPaisa < 0) {
      setActionError("Deductions cannot exceed gross plus bonus.");
      return;
    }

    const payload: PayrollEntryCreatePayload = {
      employee_id: formState.employeeId,
      period_start: formState.periodStart,
      period_end: formState.periodEnd,
      payment_status: formState.paymentStatus,
      payment_method: formState.paymentMethod,
      gross_salary_paisa: grossSalaryPaisa,
      bonus_paisa: bonusPaisa,
      deductions_paisa: deductionsPaisa,
      payout_date: formState.payoutDate || null,
    };

    setIsSubmitting(true);

    try {
      const createdEntry = await createPayrollEntryRequest(payload);
      setActionMessage(
        `Payroll saved for ${createdEntry.employee_name} (${formatPeriod(createdEntry)}). Net: ${formatPaisa(createdEntry.net_salary_paisa)}.`,
      );
      setFormState(defaultFormState());
      await loadOverview(false);
      if (isShowingAllEntries) {
        await loadAllEntries(entriesPage);
      }
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to save payroll entry right now.";
      setActionError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleToggleEntryView() {
    setActionError(null);
    if (isShowingAllEntries) {
      setIsShowingAllEntries(false);
      setEntriesPage(1);
      return;
    }

    void loadAllEntries(1);
  }

  if (isLoading && !overview) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Loading Payroll Module</CardTitle>
          <CardDescription>Gathering staff and payout metrics.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (loadError && !overview) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Payroll Data Unavailable</CardTitle>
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
      <h1 className="sr-only">Team & Payroll</h1>
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
        <CardHeader className="space-y-2">
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Operations Module</p>
          <CardTitle className="flex items-center gap-2">
            <UsersRound className="h-5 w-5 text-accent" aria-hidden />
            Team & Payroll
          </CardTitle>
          <CardDescription>
            Track salary cycles, payout status, and payroll commitments from one dashboard.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Total Staff</p>
            <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-foreground">
              <UserRound className="h-5 w-5 text-accent" aria-hidden />
              {summary?.total_staff ?? 0}
            </p>
          </div>
          <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Paid Entries</p>
            <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-success">
              <BadgeDollarSign className="h-5 w-5" aria-hidden />
              {summary?.paid_entries ?? 0}
            </p>
          </div>
          <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Committed Payroll</p>
            <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-foreground">
              <Building2 className="h-5 w-5 text-accent" aria-hidden />
              {formatPaisa(summary?.total_committed_paisa ?? 0)}
            </p>
          </div>
          <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Paid Amount</p>
            <p className="mt-2 inline-flex items-center gap-1 text-2xl font-semibold text-foreground">
              <CircleDollarSign className="h-5 w-5 text-accent" aria-hidden />
              {formatPaisa(summary?.total_paid_paisa ?? 0)}
            </p>
          </div>
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <CardTitle className="text-base">Team Roster</CardTitle>
              <CardDescription>
                Add or edit employees, deactivate leavers, and open per-employee payroll history.
              </CardDescription>
            </div>
            <Button type="button" variant="outline" size="sm" onClick={openCreateEmployeeModal}>
              <UserPlus className="mr-2 h-4 w-4" aria-hidden />
              Add Employee
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-2">
          {employeesError ? (
            <p className="inline-flex items-center gap-1 text-sm text-danger">
              <AlertCircle className="h-4 w-4" aria-hidden />
              {employeesError}
            </p>
          ) : null}

          {isLoadingEmployees && employees.length === 0 ? (
            <p className="inline-flex items-center gap-1 text-sm text-foreground/65">
              <RefreshCcw className="h-4 w-4 animate-spin" aria-hidden />
              Loading team roster...
            </p>
          ) : null}

          {!isLoadingEmployees && employees.length === 0 ? (
            <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
              No employees yet. Add the first employee to start payroll.
            </p>
          ) : null}

          {employees.length > 0 ? (
            <div className="overflow-x-auto rounded-(--radius) border border-border/80 bg-background/60">
              <table className="min-w-full text-sm">
                <thead className="border-b border-border/80 bg-background/80 text-left text-xs uppercase tracking-[0.12em] text-foreground/65">
                  <tr>
                    <th className="px-3 py-2">Employee</th>
                    <th className="px-3 py-2">Role</th>
                    <th className="px-3 py-2">Phone</th>
                    <th className="px-3 py-2">Status</th>
                    <th className="px-3 py-2">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {employees.map((employee) => (
                    <tr key={employee.id} className="border-b border-border/60 text-foreground/85">
                      <td className="px-3 py-2">
                        <p className="font-medium text-foreground">{employee.name}</p>
                        <p className="text-xs text-foreground/65">{employee.code}</p>
                      </td>
                      <td className="px-3 py-2">{employee.role_title}</td>
                      <td className="px-3 py-2">{employee.phone || "—"}</td>
                      <td className="px-3 py-2">
                        <span className="rounded-full border border-border bg-background px-2 py-1 text-xs text-foreground/75">
                          {employee.is_active ? "Active" : "Inactive"}
                        </span>
                      </td>
                      <td className="px-3 py-2">
                        <div className="flex flex-wrap gap-1.5">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => void openEmployeeHistory(employee)}
                          >
                            <History className="mr-1 h-3.5 w-3.5" aria-hidden />
                            History
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => openEditEmployeeModal(employee)}
                          >
                            <Pencil className="mr-1 h-3.5 w-3.5" aria-hidden />
                            Edit
                          </Button>
                          {employee.is_active ? (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              className="border-danger/50 text-danger hover:bg-danger/10"
                              disabled={isDeactivatingEmployeeId === employee.id}
                              onClick={() => void handleDeactivateEmployee(employee)}
                            >
                              <UserX className="mr-1 h-3.5 w-3.5" aria-hidden />
                              {isDeactivatingEmployeeId === employee.id
                                ? "Deactivating..."
                                : "Deactivate"}
                            </Button>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Add Payroll Entry</CardTitle>
          <CardDescription>Create one employee payroll record for a cycle.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-3" onSubmit={handleCreatePayrollEntry}>
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="space-y-1.5">
                <Label htmlFor="payroll-employee">Employee</Label>
                <Select
                  id="payroll-employee"
                  value={formState.employeeId}
                  options={activeEmployeeOptions}
                  onValueChange={(value) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      employeeId: value,
                    }))
                  }
                />
                {activeEmployeeOptions.length === 0 ? (
                  <p className="text-xs text-warning">
                    Add an active employee before creating payroll.
                  </p>
                ) : null}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="payroll-period-start">Period Start</Label>
                <Input
                  id="payroll-period-start"
                  type="date"
                  value={formState.periodStart}
                  onChange={(event) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      periodStart: event.target.value,
                    }))
                  }
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="payroll-period-end">Period End</Label>
                <Input
                  id="payroll-period-end"
                  type="date"
                  value={formState.periodEnd}
                  onChange={(event) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      periodEnd: event.target.value,
                    }))
                  }
                  required
                />
              </div>
            </div>

            {selectedEmployee ? (
              <p className="text-sm text-foreground/70">
                Selected: <span className="font-medium text-foreground">{selectedEmployee.name}</span>{" "}
                · {selectedEmployee.role_title} · {selectedEmployee.code}
              </p>
            ) : null}

            <div className="grid gap-3 sm:grid-cols-4">
              <div className="space-y-1.5">
                <Label htmlFor="payroll-status">Payout Status</Label>
                <Select
                  id="payroll-status"
                  value={formState.paymentStatus}
                  options={PAYOUT_STATUS_OPTIONS}
                  onValueChange={(value) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      paymentStatus: value as PayrollPaymentStatus,
                    }))
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="payroll-method">Payment Method</Label>
                <Select
                  id="payroll-method"
                  value={formState.paymentMethod}
                  options={PAYOUT_METHOD_OPTIONS}
                  onValueChange={(value) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      paymentMethod: value as PayrollPaymentMethod,
                    }))
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="payroll-payout-date">Payout Date</Label>
                <Input
                  id="payroll-payout-date"
                  type="date"
                  value={formState.payoutDate}
                  onChange={(event) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      payoutDate: event.target.value,
                    }))
                  }
                />
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              <div className="space-y-1.5">
                <Label htmlFor="payroll-gross">Gross Salary (paisa)</Label>
                <Input
                  id="payroll-gross"
                  type="number"
                  min={0}
                  value={formState.grossSalaryPaisa}
                  onChange={(event) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      grossSalaryPaisa: event.target.value,
                    }))
                  }
                  placeholder="300000"
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="payroll-bonus">Bonus (paisa)</Label>
                <Input
                  id="payroll-bonus"
                  type="number"
                  min={0}
                  value={formState.bonusPaisa}
                  onChange={(event) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      bonusPaisa: event.target.value,
                    }))
                  }
                  placeholder="0"
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="payroll-deductions">Deductions (paisa)</Label>
                <Input
                  id="payroll-deductions"
                  type="number"
                  min={0}
                  value={formState.deductionsPaisa}
                  onChange={(event) =>
                    setFormState((previousState) => ({
                      ...previousState,
                      deductionsPaisa: event.target.value,
                    }))
                  }
                  placeholder="0"
                  required
                />
              </div>
            </div>

            {netPreviewPaisa !== null ? (
              <p className="rounded-(--radius) border border-border/80 bg-background/60 px-3 py-2 text-sm text-foreground/75">
                Gross + bonus − deductions ={" "}
                <span
                  className={
                    netPreviewPaisa < 0
                      ? "font-semibold text-danger"
                      : "font-semibold text-success"
                  }
                >
                  {formatPaisa(netPreviewPaisa)}
                </span>
                {netPreviewPaisa < 0 ? (
                  <span className="ml-2 text-danger">
                    Deductions cannot exceed gross plus bonus.
                  </span>
                ) : null}
              </p>
            ) : null}

            <Button type="submit" disabled={isSubmitting}>
              <BadgeDollarSign className="mr-2 h-4 w-4" aria-hidden />
              {isSubmitting ? "Saving..." : "Save Payroll Entry"}
            </Button>

            {actionError ? (
              <p className="inline-flex items-center gap-1 text-sm text-danger">
                <AlertCircle className="h-4 w-4" aria-hidden />
                {actionError}
              </p>
            ) : null}

            {actionMessage ? (
              <p className="inline-flex items-center gap-1 text-sm text-success">
                <BadgeDollarSign className="h-4 w-4" aria-hidden />
                {actionMessage}
              </p>
            ) : null}
          </form>
        </CardContent>
      </Card>

      <div className="grid gap-4 xl:grid-cols-3">
        <Card className="min-w-0 rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90 xl:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">Payout Status Mix</CardTitle>
            <CardDescription>Payroll entry count by payout state.</CardDescription>
          </CardHeader>
          <CardContent
            className="h-64 min-w-0"
            role="img"
            aria-label="Payroll entry count by payout status"
          >
            {isChartReady ? (
              <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
                <BarChart data={statusChartData} margin={{ top: 8, right: 10, left: 0, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
                  <XAxis dataKey="payment_status" tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
                  <Tooltip
                    contentStyle={{
                      background: "#0f172a",
                      border: "1px solid rgba(148, 163, 184, 0.3)",
                      borderRadius: 10,
                      color: "#f8fafc",
                    }}
                    formatter={(value) => Number(value)}
                    labelFormatter={(value) => formatStatusLabel(value as PayrollPaymentStatus)}
                  />
                  <Bar dataKey="entry_count" radius={[8, 8, 0, 0]}>
                    {statusChartData.map((entry) => (
                      <Cell
                        key={entry.payment_status}
                        fill={STATUS_COLORS[entry.payment_status]}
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
            <CardTitle className="text-base">Payment Method Mix</CardTitle>
            <CardDescription>Payroll entries by payment method.</CardDescription>
          </CardHeader>
          <CardContent
            className="h-64 min-w-0"
            role="img"
            aria-label="Payroll entries by payment method"
          >
            {isChartReady ? (
              <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
                <PieChart>
                  <Pie
                    data={methodChartData}
                    dataKey="entry_count"
                    nameKey="payment_method"
                    innerRadius={48}
                    outerRadius={84}
                    paddingAngle={3}
                  >
                    {methodChartData.map((entry, index) => (
                      <Cell key={entry.payment_method} fill={METHOD_COLORS[index % METHOD_COLORS.length]} />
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
                    labelFormatter={(value) => formatPaymentMethod(value as PayrollPaymentMethod)}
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
            <CardTitle className="text-base">Cycle Payroll Totals</CardTitle>
            <CardDescription>Recent salary cycles in PKR.</CardDescription>
          </CardHeader>
          <CardContent
            className="h-64 min-w-0"
            role="img"
            aria-label="Net payroll totals by cycle"
          >
            {isChartReady ? (
              <ResponsiveContainer width="100%" height="100%" minWidth={10} minHeight={10}>
                <LineChart data={cycleChartData} margin={{ top: 8, right: 10, left: 0, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
                  <XAxis dataKey="cycle_label" tick={{ fill: "currentColor", fillOpacity: 0.7, fontSize: 12 }} />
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
                    dataKey="total_net_rupees"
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
                <CardTitle className="text-base">Recent Payroll Entries</CardTitle>
                <CardDescription>
                  {isShowingAllEntries
                    ? "Showing payroll entries with server-side pagination."
                    : "Latest salary entries for this shop."}
                </CardDescription>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleToggleEntryView}
                disabled={isLoadingAllEntries}
              >
                <ListFilter className="mr-2 h-3.5 w-3.5" aria-hidden />
                {isLoadingAllEntries ? "Loading..." : isShowingAllEntries ? "Show recent" : "See all entries"}
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-2">
            {visibleEntries.map((entry) => (
              <div key={entry.id} className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
                <div className="flex items-center justify-between gap-2 text-sm font-medium text-foreground">
                  <span>{entry.employee_code}</span>
                  <span>{formatPaisa(entry.net_salary_paisa)}</span>
                </div>
                <p className="mt-1 text-xs text-foreground/70">{entry.employee_name} • {entry.role_title}</p>
                <p className="mt-1 inline-flex items-center gap-1 text-xs text-foreground/70">
                  {entry.payment_method === "cash" ? <HandCoins className="h-3.5 w-3.5" aria-hidden /> : null}
                  {entry.payment_method === "bank_transfer" ? <CreditCard className="h-3.5 w-3.5" aria-hidden /> : null}
                  {entry.payment_method === "wallet" ? <CircleDollarSign className="h-3.5 w-3.5" aria-hidden /> : null}
                  <span>{formatPaymentMethod(entry.payment_method)}</span>
                  <span className="mx-1">•</span>
                  <span>{formatStatusLabel(entry.payment_status)}</span>
                  <span className="mx-1">•</span>
                  <span>{entry.cycle_label}</span>
                </p>
              </div>
            ))}

            {isShowingAllEntries && visibleEntries.length > 0 ? (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-(--radius) border border-border/70 bg-background/50 px-3 py-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs text-foreground/65">Rows per page</span>
                  <div className="w-24">
                    <Select
                      id="payroll-entries-page-size"
                      value={String(entriesPageSize)}
                      options={PAGINATION_SIZE_OPTIONS}
                      onValueChange={(value) => {
                        const nextPageSize = Number.parseInt(value, 10);
                        setEntriesPageSize(nextPageSize);
                        setEntriesPage(1);
                        if (isShowingAllEntries) {
                          void loadAllEntries(1, nextPageSize);
                        }
                      }}
                    />
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <p className="text-xs text-foreground/65">
                    Page {entriesPage} of {entriesTotalPages}
                  </p>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void loadAllEntries(Math.max(1, entriesPage - 1))}
                    disabled={entriesPage <= 1 || isLoadingAllEntries}
                  >
                    Previous
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      void loadAllEntries(Math.min(entriesTotalPages, entriesPage + 1))
                    }
                    disabled={entriesPage >= entriesTotalPages || isLoadingAllEntries}
                  >
                    Next
                  </Button>
                </div>
              </div>
            ) : null}

            {visibleEntries.length === 0 ? (
              <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
                Add a payroll entry to populate this list.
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
          Refreshing payroll data...
        </p>
      ) : null}

      <div className="rounded-(--radius) border border-border/70 bg-background/50 px-3 py-2 text-xs text-foreground/65">
        <span className="inline-flex items-center gap-1">
          <CalendarClock className="h-3.5 w-3.5" aria-hidden />
          Salaries are tracked and stored in integer paisa for accuracy.
        </span>
      </div>

      {(summary?.scheduled_entries ?? 0) > 0 ? (
        <p className="inline-flex items-center gap-1 text-xs text-warning">
          <Hourglass className="h-3.5 w-3.5" aria-hidden />
          There are scheduled payroll entries pending payout.
        </p>
      ) : null}

      {employeeModalMode ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <button
            type="button"
            className="absolute inset-0 bg-black/65"
            aria-label="Close employee dialog"
            onClick={closeEmployeeModal}
          />

          <Card
            role="dialog"
            aria-modal="true"
            aria-labelledby="payroll-employee-title"
            className="relative z-10 w-full max-w-lg rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/95"
          >
            <CardHeader>
              <CardTitle id="payroll-employee-title">
                {employeeModalMode === "create" ? "Add Employee" : "Edit Employee"}
              </CardTitle>
              <CardDescription>
                Employee records are used for payroll periods and per-employee history.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form className="space-y-3" onSubmit={handleSaveEmployee}>
                <div className="space-y-1.5">
                  <Label htmlFor="payroll-employee-form-name">Name</Label>
                  <Input
                    id="payroll-employee-form-name"
                    autoFocus
                    value={employeeForm.name}
                    onChange={(event) =>
                      setEmployeeForm((previousState) => ({
                        ...previousState,
                        name: event.target.value,
                      }))
                    }
                    placeholder="Ayesha Khan"
                    required
                  />
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="payroll-employee-form-role">Role</Label>
                    <Input
                      id="payroll-employee-form-role"
                      value={employeeForm.roleTitle}
                      onChange={(event) =>
                        setEmployeeForm((previousState) => ({
                          ...previousState,
                          roleTitle: event.target.value,
                        }))
                      }
                      placeholder="Sales Associate"
                      required
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="payroll-employee-form-phone">Phone (optional)</Label>
                    <Input
                      id="payroll-employee-form-phone"
                      value={employeeForm.phone}
                      onChange={(event) =>
                        setEmployeeForm((previousState) => ({
                          ...previousState,
                          phone: event.target.value,
                        }))
                      }
                      placeholder="0300 0000000"
                    />
                  </div>
                </div>

                {employeeModalMode === "create" ? (
                  <div className="space-y-1.5">
                    <Label htmlFor="payroll-employee-form-code">Employee Code (optional)</Label>
                    <Input
                      id="payroll-employee-form-code"
                      value={employeeForm.code}
                      onChange={(event) =>
                        setEmployeeForm((previousState) => ({
                          ...previousState,
                          code: event.target.value,
                        }))
                      }
                      placeholder="Auto-generated, e.g. EMP-1001"
                    />
                  </div>
                ) : (
                  <p className="text-sm text-foreground/65">
                    Employee code: {employeeForm.code}
                  </p>
                )}

                {employeeModalMode === "edit" ? (
                  <div className="space-y-1.5">
                    <Label htmlFor="payroll-employee-form-status">Status</Label>
                    <Select
                      id="payroll-employee-form-status"
                      value={employeeForm.isActive ? "active" : "inactive"}
                      options={[
                        { value: "active", label: "Active" },
                        { value: "inactive", label: "Inactive" },
                      ]}
                      onValueChange={(value) =>
                        setEmployeeForm((previousState) => ({
                          ...previousState,
                          isActive: value === "active",
                        }))
                      }
                    />
                  </div>
                ) : null}

                {employeeFormError ? (
                  <p className="inline-flex items-center gap-1 text-sm text-danger">
                    <AlertCircle className="h-4 w-4" aria-hidden />
                    {employeeFormError}
                  </p>
                ) : null}

                <div className="flex flex-wrap justify-end gap-2">
                  <Button type="button" variant="outline" onClick={closeEmployeeModal}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={isSavingEmployee}>
                    {isSavingEmployee
                      ? "Saving..."
                      : employeeModalMode === "create"
                        ? "Add Employee"
                        : "Save Changes"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      ) : null}

      {historyEmployee ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <button
            type="button"
            className="absolute inset-0 bg-black/65"
            aria-label="Close payroll history dialog"
            onClick={() => setHistoryEmployee(null)}
          />

          <Card
            role="dialog"
            aria-modal="true"
            aria-labelledby="payroll-history-title"
            className="relative z-10 max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/95"
          >
            <CardHeader>
              <CardTitle id="payroll-history-title">
                Payroll History — {historyEmployee.name}
              </CardTitle>
              <CardDescription>
                {historyEmployee.code} · {historyEmployee.role_title} ·{" "}
                {historyEmployee.is_active ? "Active" : "Inactive"}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {historyError ? (
                <p className="inline-flex items-center gap-1 text-sm text-danger">
                  <AlertCircle className="h-4 w-4" aria-hidden />
                  {historyError}
                </p>
              ) : null}

              {isLoadingHistory ? (
                <p className="inline-flex items-center gap-1 text-sm text-foreground/65">
                  <RefreshCcw className="h-4 w-4 animate-spin" aria-hidden />
                  Loading payroll history...
                </p>
              ) : null}

              {!isLoadingHistory && historyEntries.length === 0 ? (
                <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
                  No payroll entries for this employee yet.
                </p>
              ) : null}

              {historyEntries.length > 0 ? (
                <>
                  <div className="overflow-x-auto rounded-(--radius) border border-border/80 bg-background/60">
                    <table className="min-w-full text-sm">
                      <thead className="border-b border-border/80 bg-background/80 text-left text-xs uppercase tracking-[0.12em] text-foreground/65">
                        <tr>
                          <th className="px-3 py-2">Period</th>
                          <th className="px-3 py-2">Status</th>
                          <th className="px-3 py-2">Gross</th>
                          <th className="px-3 py-2">Bonus</th>
                          <th className="px-3 py-2">Deductions</th>
                          <th className="px-3 py-2">Net</th>
                        </tr>
                      </thead>
                      <tbody>
                        {historyEntries.map((entry) => (
                          <tr key={entry.id} className="border-b border-border/60 text-foreground/85">
                            <td className="px-3 py-2">{formatPeriod(entry)}</td>
                            <td className="px-3 py-2">{formatStatusLabel(entry.payment_status)}</td>
                            <td className="px-3 py-2">{formatPaisa(entry.gross_salary_paisa)}</td>
                            <td className="px-3 py-2">{formatPaisa(entry.bonus_paisa)}</td>
                            <td className="px-3 py-2">{formatPaisa(entry.deductions_paisa)}</td>
                            <td className="px-3 py-2 font-medium text-foreground">
                              {formatPaisa(entry.net_salary_paisa)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-(--radius) border border-border/70 bg-background/50 px-3 py-2">
                    <p className="text-xs text-foreground/65">
                      Page {historyPage} of {historyTotalPages}
                    </p>
                    <div className="flex items-center gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() =>
                          void loadEmployeeHistory(historyEmployee, Math.max(1, historyPage - 1))
                        }
                        disabled={historyPage <= 1 || isLoadingHistory}
                      >
                        Previous
                      </Button>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() =>
                          void loadEmployeeHistory(
                            historyEmployee,
                            Math.min(historyTotalPages, historyPage + 1),
                          )
                        }
                        disabled={historyPage >= historyTotalPages || isLoadingHistory}
                      >
                        Next
                      </Button>
                    </div>
                  </div>
                </>
              ) : null}

              <div className="flex justify-end">
                <Button type="button" variant="outline" onClick={() => setHistoryEmployee(null)}>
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
