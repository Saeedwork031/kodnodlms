export interface QuizQuestion {
  name: string;
  prompt: string;
  multiple: boolean;
  marks: number;
  options: { number: number; text: string }[];
}
export interface QuizAttempt {
  name: string;
  attempt_number: number;
  state: 'Started' | 'Submitted' | 'Expired';
  revision: number;
  deadline: string;
  remaining_seconds: number;
  score: number | null;
  maximum_score: number | null;
  passed: boolean | null;
  student_name?: string;
}
export interface QuizDetail {
  name: string;
  title: string;
  course_link: string;
  state: 'Draft' | 'Published';
  revision: number;
  duration_seconds: number;
  max_attempts: number;
  passing_percent: number;
  server_now: string;
  timer_timezone: 'UTC';
  can_manage: boolean;
  attempts: QuizAttempt[];
  questions: QuizQuestion[];
  answers: { question: string; selected: number[] }[];
}
