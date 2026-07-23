export interface UserProfile {
  id: number;
  username: string;
  display_name: string;
  department?: string | null;
  department_id?: number | null;
  department_region?: string | null;
  role: string;
  phone?: string;
}

export interface Role {
  id: number;
  name: string;
  description?: string;
}

export interface Department {
  id: number;
  name: string;
  region?: string;
  duty?: string;
  user_count?: number;
  unit_count?: number;
  created_at?: number;
}

export interface Layer {
  id: number;
  name: string;
  category: string;
  style_color: string;
  description?: string;
  priority?: number;
}

export interface UnitRecord {
  id: number;
  name: string;
  unit_type: string;
  layer_id: number;
  layer_name: string;
  style_color: string;
  address?: string;
  longitude?: number | null;
  latitude?: number | null;
  coordinate_status: string;
  responsible_department_id?: number | null;
  responsible_department?: string | null;
  contact_name?: string;
  contact_phone?: string;
  status: string;
  audit_status: string;
  attributes?: Record<string, unknown>;
  specialized?: Record<string, unknown>;
  remark?: string;
  source_name?: string;
}

export interface SummaryPayload {
  totals: {
    total_units: number;
    located_units: number;
    missing_coordinates: number;
    pending_audit: number;
  };
  by_layer: Array<{ name: string; style_color: string; total: number }>;
}

export interface BootstrapPayload {
  user: UserProfile;
  roles: Role[];
  departments: Department[];
  layers: Layer[];
  specializedTables: Record<string, SpecializedTable>;
}

export interface SpecializedTable {
  table: string;
  label: string;
  fields: Array<{ name: string; label: string; type: string }>;
}

export interface ManagedUser {
  id: number;
  username: string;
  display_name: string;
  phone?: string;
  department_id?: number | null;
  role_id: number;
  is_active: number;
  department?: string | null;
  department_region?: string | null;
  role: string;
}

export interface ImportSource {
  name: string;
  layer_name: string;
  file_path: string;
  status: string;
  imported_rows: number;
  issue_count: number;
}

export interface AuditLog {
  id: number;
  user_name?: string;
  action: string;
  target_type: string;
  target_id?: number;
  detail?: string;
  created_at: number;
}
