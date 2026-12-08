export interface Application {
  name: string;
  applicant: string;
  school_class: string;
  application_date: string;
  joining_date: string;
  kind: 'New' | 'Existing';
  state: 'Applied' | 'Approved' | 'Rejected';
  guardian?: string;
  b_form_status: string;
  student?: string;
  revision: number;
  student_name: string;
  date_of_birth?: string;
}
export interface Guardian {
  name: string;
  guardian_name: string;
  email_address: string;
  mobile_number: string;
}
export interface AdmissionsWorkspace {
  policy: {
    name: string;
    version: number;
    fee_plan_mode: string;
    required_documents: string[];
    effective_from: string;
  } | null;
  latest_policy_version: number;
  can_configure: boolean;
  applications: Application[];
  can_approve: boolean;
  classes: { name: string; class_name: string }[];
  guardians: Guardian[];
  followups: { name: string; title: string; due_date: string; assigned_to: string }[];
}
