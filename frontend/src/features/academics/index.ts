export interface AcademicWorkspace {
  courses: { name: string; course_name: string }[];
  rooms: { name: string; room_name: string; seating_capacity: string }[];
  classes: { name: string; class_name: string; academic_year: string }[];
  teachers: { name: string; full_name: string }[];
  assignments: {
    name: string;
    school_class: string;
    teacher: string;
    start_date: string;
    end_date?: string;
  }[];
  calendar: { academic_year: string; working_days: string; holiday_list: string };
  can_manage: boolean;
  can_approve_session: boolean;
  sessions: {
    name: string;
    academic_year: string;
    starts_on: string;
    ends_on: string;
    holiday_list: string;
    working_days: string;
  }[];
  terms: {
    name: string;
    academic_year: string;
    term_name: string;
    term_start_date: string;
    term_end_date: string;
  }[];
  calendar_events: {
    name: string;
    academic_year: string;
    school_date: string;
    is_holiday: number;
    reason: string;
  }[];
}
