// services/licenseService.ts
// Enhanced license service with refund/revocation handling

import { Pool, PoolClient } from 'pg';

const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  max: 20,
});

export class LicenseService {
  /**
   * Verify license is active and valid
   */
  static async verifyLicense(licenseKey: string): Promise<boolean> {
    const client = await pool.connect();
    try {
      const result = await client.query(
        'SELECT status FROM licenses WHERE license_key = $1 LIMIT 1',
        [licenseKey]
      );

      if (result.rows.length === 0) {
        return false;
      }

      const { status } = result.rows[0];

      // Only 'active' status is valid
      return status === 'active';
    } finally {
      client.release();
    }
  }

  /**
   * Revoke a license (called by refund webhook)
   */
  static async revokeLicense(
    licenseKey: string,
    reason: string,
    client?: PoolClient
  ): Promise<{ id: number; license_key: string; revoked_at: string }> {
    const shouldRelease = !client;
    if (!client) {
      client = await pool.connect();
    }

    try {
      const result = await client.query(
        `UPDATE licenses
         SET status = 'revoked', revoked_at = NOW(), revoke_reason = $2, updated_at = NOW()
         WHERE license_key = $1
         RETURNING id, license_key, revoked_at`,
        [licenseKey, reason]
      );

      if (result.rows.length === 0) {
        throw new Error(`License ${licenseKey} not found`);
      }

      return result.rows[0];
    } finally {
      if (shouldRelease) {
        client.release();
      }
    }
  }

  /**
   * Increment usage counter (respects revoked status)
   */
  static async incrementUsage(licenseKey: string, units: number = 1): Promise<void> {
    const client = await pool.connect();
    try {
      const isValid = await this.verifyLicense(licenseKey);

      if (!isValid) {
        throw new Error(`License ${licenseKey} is not active or does not exist`);
      }

      await client.query(
        `UPDATE licenses
         SET usage_count = usage_count + $2, last_used = NOW(), updated_at = NOW()
         WHERE license_key = $1`,
        [licenseKey, units]
      );
    } finally {
      client.release();
    }
  }

  /**
   * Get license by sale ID (for tracking sales → licenses)
   */
  static async getLicenseBySaleId(saleId: string): Promise<{
    id: number;
    license_key: string;
    status: string;
  } | null> {
    const client = await pool.connect();
    try {
      const result = await client.query(
        `SELECT l.id, l.license_key, l.status
         FROM licenses l
         JOIN sales s ON l.sale_id = s.id
         WHERE s.sale_id = $1
         LIMIT 1`,
        [saleId]
      );

      return result.rows[0] || null;
    } finally {
      client.release();
    }
  }

  /**
   * Get license status and details
   */
  static async getLicenseStatus(licenseKey: string): Promise<{
    id: number;
    license_key: string;
    status: string;
    usage_count: number;
    created_at: string;
    revoked_at: string | null;
  } | null> {
    const client = await pool.connect();
    try {
      const result = await client.query(
        `SELECT id, license_key, status, usage_count, created_at, revoked_at
         FROM licenses
         WHERE license_key = $1
         LIMIT 1`,
        [licenseKey]
      );

      return result.rows[0] || null;
    } finally {
      client.release();
    }
  }
}
