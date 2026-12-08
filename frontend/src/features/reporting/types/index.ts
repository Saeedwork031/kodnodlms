export interface ReportQuery {
  report: string;
  campuses: string[];
  starts_on: string;
  ends_on: string;
}
export type ReportState = 'Queued' | 'Running' | 'Completed' | 'Failed' | 'Cancelled';
export interface ReportWorkspace {
  reports: string[];
  campuses: { name: string; campus_name: string; reports: string[] }[];
  jobs: {
    name: string;
    query: ReportQuery;
    state: ReportState;
    creation: string;
    completed_at: string | null;
    last_error: string | null;
  }[];
}
export interface ReportDetail {
  job: string;
  state: ReportState;
  query: ReportQuery;
  last_error: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  summary: {
    columns: string[];
    rows: Record<string, string | number | null>[];
    note: string;
    row_count: number;
    generated_at: string;
    state_counts: Record<string, number>;
    company_totals: ({ company: string; currency: string } & Record<string, string>)[];
  } | null;
}
const labels: Record<string, string> = {
  base_received_amount: 'Cash received',
  custom_daymark_student: 'Student ID',
  outstanding_amount: 'Current balance',
  grand_total: 'Invoice total',
  stock_value: 'Stock value',
  is_return: 'Credit note',
  name: 'Source record',
  students: 'Marked students',
};
export const columnLabel = (value: string) => labels[value] || value.replaceAll('_', ' ');
