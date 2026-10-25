import { requestJson } from "@/lib/api-client";
import type {
  PayrollEmployee,
  PayrollEmployeeCreatePayload,
  PayrollEmployeeDeleteResponse,
  PayrollEmployeeListResponse,
  PayrollEmployeeUpdatePayload,
  PayrollEntry,
  PayrollEntryCreatePayload,
  PayrollEntryListResponse,
  PayrollOverviewResponse,
} from "@/types/payroll";

export function fetchPayrollOverviewRequest(): Promise<PayrollOverviewResponse> {
  return requestJson<PayrollOverviewResponse>("/payroll/overview", {
    method: "GET",
  });
}

export function listPayrollEntriesRequest(
  limit = 20,
  offset = 0,
): Promise<PayrollEntryListResponse> {
  return requestJson<PayrollEntryListResponse>(
    `/payroll/entries?limit=${limit}&offset=${offset}`,
    {
      method: "GET",
    },
  );
}

export function listPayrollEmployeesRequest(
  status = "all",
): Promise<PayrollEmployeeListResponse> {
  return requestJson<PayrollEmployeeListResponse>(
    `/payroll/employees?status=${status}`,
    { method: "GET" },
  );
}

export function createPayrollEmployeeRequest(
  payload: PayrollEmployeeCreatePayload,
): Promise<PayrollEmployee> {
  return requestJson<PayrollEmployee>("/payroll/employees", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updatePayrollEmployeeRequest(
  employeeId: string,
  payload: PayrollEmployeeUpdatePayload,
): Promise<PayrollEmployee> {
  return requestJson<PayrollEmployee>(
    `/payroll/employees/${encodeURIComponent(employeeId)}`,
    {
      method: "PUT",
      body: JSON.stringify(payload),
    },
  );
}

export function deactivatePayrollEmployeeRequest(
  employeeId: string,
): Promise<PayrollEmployeeDeleteResponse> {
  return requestJson<PayrollEmployeeDeleteResponse>(
    `/payroll/employees/${encodeURIComponent(employeeId)}`,
    {
      method: "DELETE",
    },
  );
}

export function fetchPayrollEmployeeHistoryRequest(
  employeeId: string,
  limit = 24,
  offset = 0,
): Promise<PayrollEntryListResponse> {
  return requestJson<PayrollEntryListResponse>(
    `/payroll/employees/${encodeURIComponent(employeeId)}/history?limit=${limit}&offset=${offset}`,
    { method: "GET" },
  );
}

export function createPayrollEntryRequest(
  payload: PayrollEntryCreatePayload,
): Promise<PayrollEntry> {
  return requestJson<PayrollEntry>("/payroll/entries", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
