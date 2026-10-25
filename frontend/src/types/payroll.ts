export type PayrollPaymentStatus = "paid" | "scheduled" | "on_hold";
export type PayrollPaymentMethod = "bank_transfer" | "cash" | "wallet";

export interface PayrollEmployee {
  id: string;
  shop_id: string;
  code: string;
  name: string;
  role_title: string;
  phone: string | null;
  is_active: boolean;
}

export interface PayrollEmployeeListResponse {
  items: PayrollEmployee[];
}

export interface PayrollEmployeeCreatePayload {
  name: string;
  role_title: string;
  phone?: string | null;
  code?: string;
}

export interface PayrollEmployeeUpdatePayload {
  name: string;
  role_title: string;
  phone?: string | null;
  is_active: boolean;
}

export interface PayrollEmployeeDeleteResponse {
  deleted_employee_id: string;
}

export interface PayrollEntry {
  id: string;
  shop_id: string;
  employee_id: string;
  employee_code: string;
  employee_name: string;
  role_title: string;
  period_start: string;
  period_end: string;
  cycle_label: string;
  payment_status: PayrollPaymentStatus;
  payment_method: PayrollPaymentMethod;
  gross_salary_paisa: number;
  bonus_paisa: number;
  deductions_paisa: number;
  net_salary_paisa: number;
  payout_date: string | null;
}

export interface PayrollSummary {
  total_staff: number;
  total_entries: number;
  paid_entries: number;
  scheduled_entries: number;
  on_hold_entries: number;
  total_committed_paisa: number;
  total_paid_paisa: number;
}

export interface PayrollStatusBreakdownPoint {
  payment_status: PayrollPaymentStatus;
  entry_count: number;
}

export interface PayrollMethodBreakdownPoint {
  payment_method: PayrollPaymentMethod;
  entry_count: number;
}

export interface PayrollCyclePayoutPoint {
  cycle_label: string;
  total_net_paisa: number;
  entry_count: number;
}

export interface PayrollOverviewResponse {
  summary: PayrollSummary;
  status_breakdown: PayrollStatusBreakdownPoint[];
  payment_method_breakdown: PayrollMethodBreakdownPoint[];
  cycle_payouts: PayrollCyclePayoutPoint[];
  recent_entries: PayrollEntry[];
}

export interface PayrollEntryListResponse {
  items: PayrollEntry[];
  total: number;
  limit: number;
  offset: number;
}

export interface PayrollEntryCreatePayload {
  employee_id: string;
  period_start: string;
  period_end: string;
  payment_status: PayrollPaymentStatus;
  payment_method: PayrollPaymentMethod;
  gross_salary_paisa: number;
  bonus_paisa: number;
  deductions_paisa: number;
  payout_date?: string | null;
}
