export interface LabPatientRow {
  id: string;
  lab_mrn: string;
  blood_group?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface LabCatalogRow {
  id: string;
  code: string;
  name: string;
  department: string;
  specimen_type: string;
  price: number;
}

export interface LabReagentRow {
  id: string;
  name: string;
  lots: { lot_number: string }[];
  current_stock: number;
  unit: string;
}

export interface LabResourceRow {
  id: string;
  name: string;
  resource_type: string;
  is_active: boolean;
}

export interface LabQcLotRow {
  is_active: boolean;
  id: string;
  parameter_code: string;
  lot_number: string;
  target_mean: number;
  target_sd: number;
}

export interface LabMemberRow {
  user_id: string;
  user_email: string;
  user_full_name: string;
  role: string;
  is_active: boolean;
}
