export interface SalesWorkspace {
  items: { item: string; title: string; selling_price: number; quantity: number }[];
  students: { name: string; student_name: string }[];
  packs: { name: string; title: string; version: number; selling_price: number }[];
  sales: {
    name: string;
    student: string;
    delivery_note: string;
    invoice: string | null;
    creation: string;
  }[];
  can_invoice: boolean;
}
export interface SaleDetail {
  name: string;
  student: string;
  delivery: string;
  invoice: string | null;
  amount: number;
  rows: {
    source_line: string;
    title: string;
    quantity: number;
    returned: number;
    available: number;
    unit_price: number;
  }[];
  credits: {
    name: string;
    credit_note: string;
    delivery_return: string;
    reason: string;
    amount: number;
    available: number;
  }[];
  invoices: {
    name: string;
    grand_total: number;
    outstanding_amount: number;
    posting_date: string;
  }[];
  can_invoice: boolean;
  can_return: boolean;
}
