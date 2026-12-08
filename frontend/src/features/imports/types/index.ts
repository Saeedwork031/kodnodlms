export interface ImportBatch {
  name: string;
  kind: 'Students' | 'Staff Attendance' | 'Opening Balances';
  school_class: string;
  source_system: string;
  state: 'Draft' | 'Queued' | 'Running' | 'Paused' | 'Completed' | 'Cancelled';
  revision: number;
  total: number;
  creation: string;
  last_activity: string;
  last_error: string | null;
}
export interface ImportWorkspace {
  roles: string[];
  user: string;
  fields: string[];
  kinds: ImportBatch['kind'][];
  templates: Record<string, string[]>;
  classes: { name: string; class_name: string }[];
  batches: ImportBatch[];
}
export interface ImportDetail {
  batch: string;
  kind: ImportBatch['kind'];
  state: ImportBatch['state'];
  revision: number;
  total: number;
  school_class: string;
  source_system: string;
  requested_by: string;
  approved_by: string | null;
  last_activity: string;
  last_error: string | null;
  counts: Record<'Ready' | 'Accepted' | 'Skipped' | 'Rejected', number>;
  rows: {
    name: string;
    row_number: number;
    external_id: string;
    normalized_data: Record<string, string>;
    state: string;
    error: string | null;
    student: string | null;
    application: string | null;
    record_type: string | null;
    record_name: string | null;
  }[];
  offset: number;
  limit: number;
}
