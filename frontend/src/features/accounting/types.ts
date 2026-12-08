export type EntryKind =
  | 'Expense'
  | 'Journal'
  | 'Opening'
  | 'CreditRefund'
  | 'AdvanceRefund'
  | 'Reverse';
export interface Account {
  name: string;
  account_name: string;
  root_type: string;
  account_type: string;
}
export interface AccountingRequest {
  name: string;
  kind: EntryKind;
  source_reference: string;
  state: string;
  amount: string;
  student: string | null;
  revision: number;
  requested_by: string;
  approved_by: string | null;
  document_type: string | null;
  document_name: string | null;
  expires_at: string;
  creation: string;
}
export interface AccountingWorkspace {
  policy: {
    name: string;
    version: number;
    principal_limit: number;
    approval_days: number;
    journal_accounts: string[];
    opening_account: string | null;
    reason: string;
  } | null;
  company: string;
  can_configure: boolean;
  can_approve: boolean;
  requests: AccountingRequest[];
  accounts: Account[];
  students: { student: string; student_name: string; customer: string }[];
  bank_configured: boolean;
  cash_account: string;
  income_account: string;
}
export interface Balances {
  invoices: { name: string; is_return: number; outstanding_amount: number; posting_date: string }[];
  advances: { name: string; unallocated_amount: number; posting_date: string }[];
}
export interface RequestEntry {
  kind: EntryKind;
  posting_date: string;
  source_reference: string;
  reason: string;
  amount: number;
  student: string | null;
  account: string | null;
  method: 'Cash' | 'Bank';
  payment_reference: string;
  source_document: string | null;
  due_date: string | null;
  lines: { account: string; debit: number; credit: number }[];
}
export interface RequestDetail extends AccountingRequest {
  entry: RequestEntry;
  decision_reason: string | null;
  policy: string;
}
