export interface LeaveEmployee {
  balance: {
    configured: boolean;
    year_start?: string;
    year_end?: string;
    allocated?: string;
    used?: string;
    reserved?: string;
    available?: string;
  };
  employee: string;
  employee_name: string;
  user: string | null;
  manager: string;
  can_request: boolean;
}
export interface LeaveRequest {
  name: string;
  employee: string;
  employee_name: string;
  leave_kind: string;
  from_date: string;
  to_date: string;
  hours: number;
  half_day: number;
  half_day_date: string | null;
  requested_days: number;
  reason: string;
  state: string;
  revision: number;
  requested_by: string;
  manager: string;
  manager_approved_by: string | null;
  validated_by: string | null;
  leave_application: string | null;
}
export interface LeaveWorkspace {
  employees: LeaveEmployee[];
  requests: LeaveRequest[];
  can_validate: boolean;
}
