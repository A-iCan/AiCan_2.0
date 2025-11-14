// License type definitions
export interface License {
  id: number;
  license_key: string;
  sale_id: string;
  email: string;
  status: 'active' | 'revoked' | 'expired';
  usage_count: number;
  max_usage?: number | null;
  created_at: Date;
  updated_at: Date;
  revoked_at?: Date | null;
  revoke_reason?: string | null;
}

export interface LicenseCreateInput {
  email: string;
  sale_id?: string;
  max_usage?: number;
}

export interface LicenseVerifyResult {
  valid: boolean;
  license?: License | null;
  message?: string;
}

export interface LicenseResponse {
  success: boolean;
  license_key?: string;
  message?: string;
  error?: string;
}
