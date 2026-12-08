export interface ExamCard {
  name: string;
  title: string;
  exam_date: string;
  state: 'Marking' | 'Review' | 'Released';
  release_version: number;
  school_class: string;
}
export interface ExamDetail extends ExamCard {
  mappings: {
    name: string;
    criterion_index: number;
    source_type: 'Homework' | 'Quiz';
    source_name: string;
    approved_by: string;
  }[];
  sources: { name: string; title: string; source_type: 'Homework' | 'Quiz' }[];
  revision: number;
  absent_handling: 'Zero' | 'Defer';
  review_reason: string;
  can_release: boolean;
  can_manage: boolean;
  criteria: { label: string; maximum: number }[];
  roster: {
    student: string;
    student_name: string;
    roll_number: number;
    marks: (number | string | null)[];
    comment: string;
  }[];
}
export interface ReportCard {
  name: string;
  version: number;
  released_at: string;
  exam: string;
  exam_date: string;
  student_name: string;
  class_name: string;
  subject: string;
  attendance: string;
  total_score: string;
  maximum_score: string;
  grade: string;
  comment: string;
  criteria: { label: string; maximum: number; score: string }[];
}
