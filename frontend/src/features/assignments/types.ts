export interface HomeworkCard {
  name: string;
  title: string;
  course_link: string;
  due_at: string;
  state: string;
  submission: { state: string; version: number; late: number } | null;
  submission_count: number | null;
}
export interface SubmissionVersion {
  version: number;
  answer: string;
  attachment: string | null;
  submitted_at: string;
  late: number;
}
export interface Feedback {
  version: number;
  revision: number;
  marks: string;
  score: number;
  max_score: number;
  feedback: string;
  graded_at: string;
}
export interface Submission {
  name: string;
  student: string;
  student_name: string;
  revision: number;
  version: number;
  state: string;
  score: number;
  max_score: number;
  late: number;
  versions: SubmissionVersion[];
  feedback: Feedback[];
}
export interface HomeworkDetail {
  name: string;
  course_link: string;
  title: string;
  instructions: string;
  attachment: string | null;
  due_at: string;
  late_policy: 'Allow' | 'Reject';
  max_versions: number;
  rubric: { label: string; max_points: number }[];
  pass_percent: number;
  state: string;
  revision: number;
  can_grade: boolean;
  can_submit: boolean;
  submissions: Submission[];
}
