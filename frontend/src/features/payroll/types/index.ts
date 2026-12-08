export type Amounts = Record<
  'deposit' | 'advance' | 'transport' | 'tax' | 'adjustment_earning' | 'adjustment_deduction',
  string
>;
export interface PayrollRow {
  employee: string;
  employee_name: string;
  earned_basic: string;
  gross: string;
  deductions: string;
  net: string;
  payment_days: string;
  total_working_days: string;
  absent_days: string;
  leave_without_pay: string;
  amounts: Amounts;
  deposit_collected: string;
  deposit_policy: string | null;
  segments: {
    contract: string;
    basic_salary: string;
    from_date: string;
    to_date: string;
    payable_days: string;
  }[];
  advances: { advance: string; amount: string }[];
  adjustments: { name: string; source_run: string; amount: string; kind: string; reason: string }[];
  transport: { amount: string; [key: string]: unknown }[];
  tax_review: { amount: string; reason: string };
}
export interface RunSummary {
  name: string;
  period: string;
  version: number;
  state: string;
  revision: number;
  prepared_by: string;
  approved_by: string | null;
}
export interface RunDetail extends RunSummary {
  paid_by: string | null;
  accrual_entry: string | null;
  payment_entry: string | null;
  payment_reference: string | null;
  can_approve: boolean;
  can_pay: boolean;
  reason: string;
  preview: {
    rows: PayrollRow[];
    totals: { gross: string; deductions: string; net: string };
    proration: string;
    staff_revision: number;
  };
  native_documents: {
    employee: string;
    salary_slip: string;
    assignment: string;
    additional_salary: string[];
  }[];
}
export interface PayrollRequest {
  name: string;
  employee: string;
  amount: number;
  state: string;
  revision: number;
  requested_by: string;
  reason: string;
  posting_date?: string;
  installment?: number;
  first_period?: string;
  kind?: string;
  target_period?: string;
  source_run?: string;
  journal_entry?: string;
}
export interface PayrollWorkspace {
  roles: string[];
  user: string;
  is_demo: boolean;
  settings: { tax_mode: string; deposit_timing: string; policy_reference: string } | null;
  employees: {
    employee: string;
    employee_name: string;
    deposit_balance: string | null;
    advance_balance: string | null;
  }[];
  periods: { period: string; state: string }[];
  runs: RunSummary[];
  deposit_returns?: PayrollRequest[];
  advances: PayrollRequest[];
  adjustments: PayrollRequest[];
  accounts: { name: string; root_type: string; account_type: string }[];
}
