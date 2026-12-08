export interface FeeStudent {
  name: string;
  student_name: string;
}
export interface Invoice {
  name: string;
  custom_daymark_student: string;
  customer_name: string;
  posting_date: string;
  due_date: string;
  grand_total: number;
  outstanding_amount: number;
  docstatus: number;
  status: string;
  is_return: number;
}
export interface Receipt {
  name: string;
  custom_daymark_student: string;
  party_name: string;
  paid_amount: number;
  posting_date: string;
  unallocated_amount: number;
}
export interface FinanceWorkspace {
  configured: boolean;
  can_post: boolean;
  students: FeeStudent[];
  invoices: Invoice[];
  receipts: Receipt[];
  outstanding: string;
  policy_count: number;
  company: string | null;
}
export interface FeePolicy {
  name: string;
  title: string;
  school_class: string;
  effective_from: string;
  effective_to: string | null;
  version: number;
  state: string;
  billing_calendar: string;
  invoice_day: number;
  due_day: number;
  due_month_offset: number;
  proration: string;
  manual_discount_limit: number;
  sibling_discount: number;
  staff_discount: number;
  security_treatment: string;
  security_waiver: string;
  lines: {
    item: string;
    label: string;
    amount: number;
    frequency: string;
    billable_months: string;
    discountable: number;
    category: string;
    waivable: number;
  }[];
}
export interface FeePlan {
  name: string;
  student: string;
  policy: string;
  discount_percent: number;
  discount_reason: string;
  discount_kind: string;
  sibling: string | null;
  staff_parent: string | null;
  waived_items: string | null;
  revision: number;
  effective_from: string;
  effective_to: string | null;
}
export interface BillingJob {
  name: string;
  period: string;
  state: string;
  last_error: string | null;
  result: { invoices: string[]; total: string; waived: number } | null;
}
export interface Policies {
  policies: FeePolicy[];
  plans: FeePlan[];
  classes: { name: string; class_name: string }[];
  employees: { name: string; employee_name: string }[];
  jobs: Omit<BillingJob, 'result'>[];
}
export interface BillingPreview {
  period: string;
  fingerprint: string;
  total: string;
  can_post: boolean;
  rows: {
    student: string;
    student_name: string;
    total: string;
    posting_date: string;
    due_date: string;
    lines: {
      label: string;
      gross: string;
      net: string;
      discount: string;
      waived: boolean;
      eligible_days: number;
      month_days: number;
      proration: string;
      category: string;
    }[];
  }[];
  transport: {
    total: string;
    rows: {
      student: string;
      student_name: string;
      total: string;
      sources: { route_title: string; stop_title: string; amount: string }[];
    }[];
  } | null;
  exceptions: { student: string; reason: string }[];
}
