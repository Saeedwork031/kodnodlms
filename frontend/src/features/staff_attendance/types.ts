export interface StaffEntry {
  employee: string;
  employee_name: string;
  status: string | null;
  attendance: {
    name: string;
    status: string;
    working_hours: number;
    leave_application: string | null;
  } | null;
}
export interface Register {
  date: string;
  revision: number;
  state: string;
  holiday: boolean;
  entries: StaffEntry[];
}
export interface StaffMonth {
  period: string;
  state: string;
  revision: number;
  finalized_by: string | null;
  fingerprint: string;
  rows: {
    employee: string;
    employee_name: string;
    working_days: number;
    missing_days: number;
    entries: { status: string; attendance_date: string; working_hours: number }[];
    leave: { requested_days: number; leave_kind: string }[];
  }[];
  exceptions: { employee: string; employee_name: string; code: string; dates: string[] }[];
}
