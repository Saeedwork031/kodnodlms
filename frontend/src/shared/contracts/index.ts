export interface Campus {
  name: string;
  campus_name: string;
  school_name: string;
  academic_year: string;
  currency: string;
  timezone: string;
  is_demo: number;
  setup_step: number;
  roles: string[];
}
export interface Session {
  authenticated: boolean;
  user?: string;
  full_name?: string;
  csrf_token?: string;
  site?: string;
  campuses: Campus[];
  can_setup?: boolean;
  service?: SchoolService;
  support_read_only?: boolean;
  access_revision?: string;
}
export interface SchoolService {
  state: 'Demo' | 'Trial' | 'Active' | 'Expired' | 'Suspended' | 'Closed' | 'Unconfigured';
  plan_name: string;
  trial_ends_on: string | null;
  export_policy: 'Owner exports' | 'No access';
  enforce_modules: boolean;
  revision: number;
}
export interface SchoolClass {
  name: string;
  class_name: string;
  academic_year: string;
  program: string;
  capacity: number;
}
export type AttendanceStatus = 'Present' | 'Late' | 'Absent-excused' | 'Absent-unexcused';
export interface RosterRow {
  student: string;
  student_name: string;
  roll_number: number;
}
export interface RegisterRow extends RosterRow {
  attendance: AttendanceStatus;
}
export interface AttendanceTotals {
  present: number;
  absent: number;
  late: number;
  students: number;
  excused: number;
}
export interface Register {
  name: string | null;
  state: 'Draft' | 'Submitted';
  revision: number;
  school_class: string;
  school_date: string;
  entries: RegisterRow[];
  totals: AttendanceTotals | null;
  can_correct: boolean;
}
export interface Overview {
  school_date: string;
  student_count: number;
  marked: number;
  due: number;
  attendance: AttendanceTotals | null;
  classes: (SchoolClass & {
    student_count: number;
    state: 'Submitted' | 'Unmarked';
    totals: AttendanceTotals | null;
  })[];
}
export interface Notice {
  name: string;
  title: string;
  body: string;
  route: string;
  read: number;
  creation: string;
}
