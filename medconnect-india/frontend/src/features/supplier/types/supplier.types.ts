export interface ConnectedLaboratory {
  id: string;
  name: string;
  code: string;
  city?: string | null;
  state?: string | null;
  is_active: boolean;
}

export const SUPPLIER_PRODUCT_CATEGORIES = [
  "Laboratory Equipment",
  "Reagents",
  "Chemicals",
  "Laboratory Consumables",
  "Test Tubes and Containers",
  "Safety Equipment",
  "Protective Equipment",
  "Diagnostic Supplies",
  "Other Laboratory Products",
] as const;

export type SupplierProductCategory = (typeof SUPPLIER_PRODUCT_CATEGORIES)[number];

export interface SupplierProduct {
  id: string;
  sku: string;
  name: string;
  category: SupplierProductCategory;
  brand: string;
  manufacturer: string;
  unit: string;
  unit_price: number;
  available_quantity: number;
  min_order_quantity: number;
  is_active: boolean;
}

export interface SupplierOrderLifecycleItem {
  id: string;
  laboratory_name: string;
  status: "RECEIVED" | "CONFIRMED" | "PROCESSING" | "PACKED" | "DISPATCHED" | "DELIVERED" | "CANCELLED";
  total_amount: number;
  created_at: string;
}
