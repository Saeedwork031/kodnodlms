import { command } from '@/shared/api/client';
import type { Register, RegisterRow } from '@/shared/contracts';
export interface SubmitRegister {
  campus: string;
  school_class: string;
  school_date: string;
  idempotency_key: string;
  register_kind?: 'Daily' | 'Period' | 'Exam';
  slot?: string;
  course_schedule?: string;
  expected_revision: number;
  correction_reason?: string;
  entries: Pick<RegisterRow, 'student' | 'attendance'>[];
}
export function submitRegister(payload: SubmitRegister) {
  return command<Register>('attendance.submit', { ...payload });
}
