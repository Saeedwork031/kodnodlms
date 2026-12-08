export interface StaffPolicy {
  name: string;
  title: string;
  effective_from: string;
  daily_hours: number;
  leave_year_start_month: number;
  annual_paid_days: number;
  proration: string;
  deposit_percent: number;
  deposit_cap: number;
}
export interface Employee {
  name?: string;
  employee: string;
  employee_name: string;
  employee_number: string;
  date_of_joining: string;
  date_of_birth?: string;
  gender?: string;
  user: string | null;
  manager: string;
  revision: number;
  exit_date: string | null;
  exit_reason?: string;
}
export interface EmployeeWorkspace {
  employees: Employee[];
  policies: StaffPolicy[];
  members: { user: string; school_role: string }[];
  genders: string[];
}
export interface Contract {
  name: string;
  kind: string;
  effective_from: string;
  effective_to: string | null;
  basic_salary: number;
  probation_until: string | null;
  terms: string;
  state: string;
  revision: number;
  proposed_by: string;
  approved_by: string | null;
}
export interface EmployeeDetail {
  employee: Employee;
  contracts: Contract[];
}
