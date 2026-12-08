import type { Vehicle } from '@/features/fleet';
export interface Stop {
  code: string;
  title: string;
  pickup_time: string;
}
export interface Route {
  name: string;
  route_code: string;
  title: string;
  stops: Stop[];
  active: number;
}
export interface Service {
  name: string;
  route: string;
  vehicle: string;
  driver_assignment: string;
  from_date: string;
  to_date: string;
  state: string;
  revision: number;
}
export interface Rider {
  name: string;
  route: string;
  stop_code: string;
  rider_kind: 'Student' | 'Employee';
  student: string | null;
  employee: string | null;
  from_date: string;
  to_date: string;
  state: string;
  revision: number;
}
export interface Fare {
  name: string;
  route: string;
  stop_code: string;
  rider_kind: string;
  amount: number;
  effective_from: string;
  proration: string;
  billable_months: number[];
  due_day: number;
  policy_reference: string;
  state: string;
  revision: number;
  requested_by: string;
  approved_by: string | null;
}
export interface TransportSource {
  assignment: string;
  fare: string;
  route: string;
  stop_code: string;
  rate: string;
  proration: string;
  denominator: number;
  eligible_days: number;
  from_date: string;
  to_date: string;
  amount: string;
}
export interface BillRow {
  student: string;
  student_name: string;
  total: string;
  posting_date: string;
  due_date: string;
  sources: TransportSource[];
}
export interface TransportBill {
  name: string;
  student: string;
  period: string;
  version: number;
  invoice: string;
  state: string;
  snapshot: BillRow;
}
export interface BillingPreview {
  period: string;
  rows: BillRow[];
  total: string;
  fingerprint: string;
}
export interface TransportWorkspace {
  roles: string[];
  user: string;
  settings: { name: string; income_account: string } | null;
  routes: Route[];
  services: Service[];
  vehicles: Vehicle[];
  employees: { employee: string; employee_name: string }[];
  students: { student: string; student_name: string }[];
  riders: Rider[];
  fares: Fare[];
  bills: TransportBill[];
  income_accounts: string[];
}
export type TransportMode = 'route' | 'service' | 'fare' | 'rider' | 'end' | 'replace';
