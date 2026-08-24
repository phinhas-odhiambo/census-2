export type User = {
  id: string;
  phone: string;
  firebase_uid?: string;
  name?: string;
  role: string;
  created_at?: string;
  last_login_at?: string | null;
  updated_at?: string;
};

export type AuthTokens = {
  access: string;
  refresh: string;
  user: User;
};

export type HouseholdDraft = {
  id?: string;
  client_uuid?: string;
  household_code?: string;
  housing_type?: string;
  tenure?: string;
  income_bracket?: string;
  water_access?: boolean;
  electricity_access?: boolean;
  internet_access?: boolean;
  submission_status?: string;
  synced?: boolean;
  status?: 'draft' | 'pending_sync' | 'synced';
  created_at?: string;
  updated_at?: string;
};

export type HouseholdMemberDraft = {
  id?: string;
  client_uuid?: string;
  household_client_uuid?: string;
  name?: string;
  relationship_to_head?: string;
  age?: number | null;
  date_of_birth?: string | null;
  sex?: string;
  race?: string;
  education_level?: string;
  marital_status?: string;
  language?: string;
  employment_status?: string;
  occupation?: string;
  version?: number;
};

export type LocationDraft = {
  latitude: number;
  longitude: number;
  accuracy_m: number;
  accuracy_status: 'good' | 'fair' | 'poor';
  captured_at: string;
  source: 'GPS' | 'NETWORK' | 'MANUAL';
  household_client_uuid?: string;
};

export type SyncQueueItem = {
  id?: string;
  operation_id: string;
  entity: 'household' | 'household_member' | 'location';
  action: 'CREATE' | 'UPDATE';
  client_uuid: string;
  payload: Record<string, any>;
  status: 'PENDING' | 'SYNCING' | 'SYNCED' | 'FAILED' | 'CONFLICT';
  retry_count: number;
  created_at: string;
  updated_at?: string;
};

export type ApiEnvelope<T> = {
  status: 'success' | 'error';
  data?: T;
  message?: string;
  code?: string;
};
