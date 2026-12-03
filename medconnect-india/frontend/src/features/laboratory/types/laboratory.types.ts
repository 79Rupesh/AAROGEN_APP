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
  lot_number: string;
  quantity_remaining: number;
  unit: string;
}

export interface LabResourceRow {
  id: string;
  name: string;
  resource_type: string;
  is_active: boolean;
}

export interface LabQcLotRow {
  id: string;
  analyte_code: string;
  lot_number: string;
  mean_value: number;
  sd_value: number;
}

export interface LabMemberRow {
  user_id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}
