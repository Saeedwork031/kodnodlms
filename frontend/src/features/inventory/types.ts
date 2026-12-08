export interface CatalogItem {
  name: string;
  item: string;
  sku: string;
  title: string;
  selling_price: number;
  revision: number;
  quantity: number;
  stock_value: number;
  reorder: {
    name: string;
    version: number;
    reorder_at: number;
    target_quantity: number;
    reason: string;
    approved_by: string;
    creation: string;
  } | null;
  reorder_needed: boolean | null;
  suggested_quantity: number;
}
export interface StockCount {
  name: string;
  period: string;
  state: 'Pending' | 'Approved' | 'Rejected';
  revision: number;
  counted_by: string;
  reconciliation: string | null;
  rows: string;
  reason: string;
}
export interface InventoryWorkspace {
  catalog_page: number;
  catalog_has_more: boolean;
  count_available: boolean;
  company: string;
  warehouse: string | null;
  items: CatalogItem[];
  can_configure: boolean;
  can_price: boolean;
  can_move: boolean;
  accounts: { name: string; account_name: string }[];
  movements: {
    name: string;
    kind: string;
    stock_entry: string;
    target_campus: string | null;
    reason: string;
    creation: string;
  }[];
  counts: StockCount[];
  ledger: {
    name: string;
    item_code: string;
    voucher_type: string;
    voucher_no: string;
    actual_qty: number;
    qty_after_transaction: number;
    stock_value_difference: number;
    posting_date: string;
    posting_time: string;
  }[];
}
