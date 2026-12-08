export interface UrgentPolicy {
  current: {
    name: string;
    version: number;
    urgent_enabled: number;
    urgent_limit: number;
    reason: string;
  } | null;
  latest_version: number;
  history: {
    name: string;
    version: number;
    effective_from: string;
    urgent_enabled: number;
    urgent_limit: number;
    reason: string;
  }[];
}
export interface PurchaseWorkspace {
  urgent_policy?: UrgentPolicy;
  requests: {
    name: string;
    supplier: string;
    state: string;
    reason: string;
    needed_on: string;
    revision: number;
    purchase_order: string | null;
    requested_by: string;
    urgent: number;
  }[];
  suppliers: { name: string; supplier_name: string }[];
  items: { item: string; title: string }[];
  packs: { name: string; title: string; version: number; components: string }[];
  can_request: boolean;
  can_supplier: boolean;
}
export interface PurchaseDetail {
  urgent: boolean;
  urgent_policy: string | null;
  name: string;
  supplier: string;
  state: string;
  reason: string;
  revision: number;
  order: string | null;
  requested_by: string;
  requested_rows: { item: string; title: string; quantity: number; unit_cost: string }[];
  order_rows: {
    source_line: string;
    item: string;
    title: string;
    ordered: number;
    received: number;
    remaining: number;
    unit_cost: number;
  }[];
  receipts: {
    name: string;
    rows: {
      source_line: string;
      title: string;
      received: number;
      returned: number;
      billed: number;
      available: number;
      unit_cost: number;
    }[];
  }[];
  invoices: {
    name: string;
    bill_no: string;
    grand_total: number;
    outstanding_amount: number;
    docstatus: number;
  }[];
  events: {
    kind: string;
    document_type: string;
    document_name: string;
    reason: string;
    creation: string;
  }[];
  can_approve: boolean;
  can_receive: boolean;
  can_pay: boolean;
}
