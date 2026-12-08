export interface CourseCard {
  name: string;
  title: string;
  short_introduction: string;
  published: number;
  lessons: number;
  class_name: string;
  progress: number | null;
}
export interface CourseDetail {
  name: string;
  title: string;
  introduction: string;
  published: boolean;
  revision: number;
  can_edit: boolean;
  can_complete: boolean;
  progress: number | null;
  chapters: {
    name: string;
    title: string;
    lessons: {
      name: string;
      title: string;
      body: string | null;
      locked: boolean;
      complete: boolean;
      homework: { name: string; title: string }[];
      quizzes: { name: string; title: string }[];
    }[];
  }[];
}
