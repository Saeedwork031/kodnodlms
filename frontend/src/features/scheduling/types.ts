export interface Lesson {
  name: string;
  school_class: string;
  schedule: string;
  teacher: string;
  substitute?: string;
  school_date: string;
  starts_at: string;
  ends_at: string;
  course: string;
  room: string;
  state: 'Planned' | 'Delivered' | 'Missed' | 'Substituted';
  revision: number;
  notes: string;
  class_name: string;
  teacher_name: string;
}
export interface ScheduleWorkspace {
  lessons: Lesson[];
  can_manage: boolean;
}
