/**
 * Enterprise Secret Management System
 *
 * Implements industry best practices from:
 * - HashiCorp Vault
 * - AWS Secrets Manager
 * - Azure Key Vault
 * - Google Secret Manager
 * - Salesforce Shield Platform Encryption
 */

const crypto = require('crypto');
const fs = require('fs').promises;
const path = require('path');

class EnterpriseSecretManager {
  constructor(options = {}) {
    this.config = {
      encryptionAlgorithm: 'aes-256-gcm',
      keyDerivationRounds: 100000,
      secretRotationInterval: 86400000, // 24 hours in ms
      auditLogEnabled: true,
      complianceMode: options.complianceMode || 'SOC2', // SOC2, GDPR, PCI_DSS, HIPAA
      masterKeyPath: options.masterKeyPath || './security/master.key',
      vaultPath: options.vaultPath || './security/vault',
      ...options
    };

    this.secrets = new Map();
    this.auditLog = [];
    this.rotationSchedule = new Map();
    this.accessTokens = new Map();
  }

  // Initialize the secret manager
  async initialize() {
    await this.loadOrCreateMasterKey();
    await this.loadSecrets();
    await this.startRotationScheduler();
    await this.initializeAuditLogging();

    this.logAudit('SYSTEM_INITIALIZED', null, 'Secret manager initialized successfully');
  }

  // Master key management (Salesforce-style encryption)
  async loadOrCreateMasterKey() {
    try {
      const masterKeyData = await fs.readFile(this.config.masterKeyPath);
      this.masterKey = JSON.parse(masterKeyData.toString());
      this.logAudit('MASTER_KEY_LOADED', null, 'Master key loaded from file');
    } catch (error) {
      // Generate new master key
      this.masterKey = {
        id: crypto.randomUUID(),
        key: crypto.randomBytes(32),
        created: new Date().toISOString(),
        version: 1
      };

      await this.saveMasterKey();
      this.logAudit('MASTER_KEY_CREATED', null, 'New master key generated');
    }
  }

  async saveMasterKey() {
    await fs.mkdir(path.dirname(this.config.masterKeyPath), { recursive: true });
    await fs.writeFile(
      this.config.masterKeyPath,
      JSON.stringify(this.masterKey, null, 2),
      { mode: 0o600 } // Restrict to owner only
    );
  }

  // Secret encryption/decryption (AWS Secrets Manager style)
  encryptSecret(plaintext, additionalData = '') {
    const iv = crypto.randomBytes(12); // 96-bit IV for GCM
    const cipher = crypto.createCipher(this.config.encryptionAlgorithm, this.masterKey.key, { iv });

    if (additionalData) {
      cipher.setAAD(Buffer.from(additionalData));
    }

    let encrypted = cipher.update(plaintext, 'utf8');
    encrypted = Buffer.concat([encrypted, cipher.final()]);

    const authTag = cipher.getAuthTag();

    return {
      encrypted: encrypted.toString('base64'),
      iv: iv.toString('base64'),
      authTag: authTag.toString('base64'),
      algorithm: this.config.encryptionAlgorithm
    };
  }

  decryptSecret(encryptedData, additionalData = '') {
    const decipher = crypto.createDecipher(
      encryptedData.algorithm,
      this.masterKey.key,
      { iv: Buffer.from(encryptedData.iv, 'base64') }
    );

    if (additionalData) {
      decipher.setAAD(Buffer.from(additionalData));
    }

    decipher.setAuthTag(Buffer.from(encryptedData.authTag, 'base64'));

    let decrypted = decipher.update(Buffer.from(encryptedData.encrypted, 'base64'));
    decrypted = Buffer.concat([decrypted, decipher.final()]);

    return decrypted.toString('utf8');
  }

  // Secret storage and retrieval (HashiCorp Vault style)
  async storeSecret(secretId, secretValue, metadata = {}) {
    const secretData = {
      id: secretId,
      value: secretValue,
      metadata: {
        ...metadata,
        created: new Date().toISOString(),
        createdBy: metadata.createdBy || 'system',
        version: 1,
        tags: metadata.tags || []
      },
      access: {
        lastAccessed: null,
        accessCount: 0,
        allowedRoles: metadata.allowedRoles || ['admin'],
        expiry: metadata.expiry || null
      },
      compliance: {
        classification: metadata.classification || 'confidential', // public, internal, confidential, restricted
        retentionPeriod: metadata.retentionPeriod || '7y',
        piiData: metadata.piiData || false,
        regulatoryFlags: this.getComplianceFlags(metadata)
      }
    };

    // Encrypt the secret value
    const encryptedValue = this.encryptSecret(
      JSON.stringify(secretValue),
      secretId // Use secretId as additional authenticated data
    );

    secretData.encryptedValue = encryptedValue;
    delete secretData.value; // Remove plaintext

    // Store in memory (in production, this would be persisted)
    this.secrets.set(secretId, secretData);

    // Schedule rotation if needed
    if (metadata.rotationInterval) {
      this.scheduleRotation(secretId, metadata.rotationInterval);
    }

    // Audit logging
    this.logAudit('SECRET_STORED', secretId, 'Secret stored successfully', {
      classification: secretData.compliance.classification,
      hasExpiry: !!secretData.access.expiry
    });

    // Persist to disk (encrypted)
    await this.persistSecrets();

    return {
      success: true,
      secretId,
      version: secretData.metadata.version,
      expiresAt: secretData.access.expiry
    };
  }

  async retrieveSecret(secretId, accessContext = {}) {
    const secretData = this.secrets.get(secretId);

    if (!secretData) {
      this.logAudit('SECRET_ACCESS_DENIED', secretId, 'Secret not found');
      throw new Error('Secret not found');
    }

    // Check expiry
    if (secretData.access.expiry && new Date() > new Date(secretData.access.expiry)) {
      this.logAudit('SECRET_ACCESS_DENIED', secretId, 'Secret expired');
      throw new Error('Secret has expired');
    }

    // Role-based access control
    if (!this.checkAccess(secretData, accessContext)) {
      this.logAudit('SECRET_ACCESS_DENIED', secretId, 'Access denied by RBAC', {
        requestedBy: accessContext.userId,
        requiredRoles: secretData.access.allowedRoles
      });
      throw new Error('Access denied');
    }

    // Decrypt secret
    const decryptedValue = this.decryptSecret(
      secretData.encryptedValue,
      secretId
    );

    // Update access tracking
    secretData.access.lastAccessed = new Date().toISOString();
    secretData.access.accessCount += 1;

    // Audit logging
    this.logAudit('SECRET_RETRIEVED', secretId, 'Secret retrieved successfully', {
      accessedBy: accessContext.userId,
      ipAddress: accessContext.ipAddress,
      userAgent: accessContext.userAgent
    });

    return {
      id: secretId,
      value: JSON.parse(decryptedValue),
      metadata: secretData.metadata,
      access: {
        lastAccessed: secretData.access.lastAccessed,
        accessCount: secretData.access.accessCount
      }
    };
  }

  // Secret rotation (Azure Key Vault style)
  async rotateSecret(secretId, newValue) {
    const existingSecret = this.secrets.get(secretId);

    if (!existingSecret) {
      throw new Error('Secret not found for rotation');
    }

    // Create new version
    const newVersion = existingSecret.metadata.version + 1;
    const rotatedSecret = {
      ...existingSecret,
      metadata: {
        ...existingSecret.metadata,
        version: newVersion,
        rotated: new Date().toISOString(),
        previousVersion: existingSecret.metadata.version
      }
    };

    // Encrypt new value
    rotatedSecret.encryptedValue = this.encryptSecret(
      JSON.stringify(newValue),
      secretId
    );

    // Store rotated secret
    this.secrets.set(secretId, rotatedSecret);

    // Schedule next rotation
    if (existingSecret.metadata.rotationInterval) {
      this.scheduleRotation(secretId, existingSecret.metadata.rotationInterval);
    }

    this.logAudit('SECRET_ROTATED', secretId, 'Secret rotated successfully', {
      oldVersion: existingSecret.metadata.version,
      newVersion: newVersion
    });

    await this.persistSecrets();

    return {
      success: true,
      secretId,
      oldVersion: existingSecret.metadata.version,
      newVersion: newVersion
    };
  }

  // Automatic secret rotation scheduler
  async startRotationScheduler() {
    setInterval(async () => {
      const now = Date.now();

      for (const [secretId, rotationTime] of this.rotationSchedule.entries()) {
        if (now >= rotationTime) {
          try {
            await this.performAutomaticRotation(secretId);
            this.rotationSchedule.delete(secretId);
          } catch (error) {
            this.logAudit('SECRET_ROTATION_FAILED', secretId, `Automatic rotation failed: ${error.message}`);
          }
        }
      }
    }, 60000); // Check every minute
  }

  async performAutomaticRotation(secretId) {
    const secret = this.secrets.get(secretId);

    if (!secret) return;

    // Generate new secret based on type
    let newValue;

    switch (secret.metadata.type) {
      case 'api_key':
        newValue = this.generateApiKey();
        break;
      case 'password':
        newValue = this.generateSecurePassword();
        break;
      case 'jwt_secret':
        newValue = crypto.randomBytes(64).toString('hex');
        break;
      default:
        // For custom types, call registered rotation handler
        newValue = await this.callRotationHandler(secretId, secret.metadata.type);
    }

    await this.rotateSecret(secretId, newValue);

    // Notify applications of rotation (webhook, etc.)
    await this.notifyRotation(secretId, newValue);
  }

  // Compliance and audit features (Salesforce Shield style)
  getComplianceFlags(metadata) {
    const flags = [];

    switch (this.config.complianceMode) {
      case 'GDPR':
        if (metadata.piiData) flags.push('GDPR_PERSONAL_DATA');
        if (metadata.rightToErasure) flags.push('GDPR_RIGHT_TO_ERASURE');
        break;
      case 'PCI_DSS':
        if (metadata.cardData) flags.push('PCI_DSS_CARDHOLDER_DATA');
        break;
      case 'HIPAA':
        if (metadata.healthData) flags.push('HIPAA_PHI');
        break;
      case 'SOC2':
        flags.push('SOC2_TYPE_II');
        break;
    }

    return flags;
  }

  logAudit(action, secretId, message, additionalData = {}) {
    const auditEntry = {
      id: crypto.randomUUID(),
      timestamp: new Date().toISOString(),
      action,
      secretId,
      message,
      ...additionalData,
      compliance: {
        gdprCompliant: this.isGDPRCompliant(action, additionalData),
        soc2Compliant: true,
        retentionPeriod: '7y'
      }
    };

    this.auditLog.push(auditEntry);

    // In production, forward to SIEM/audit systems
    if (this.config.auditLogEnabled) {
      console.log(`[AUDIT] ${auditEntry.timestamp}: ${message}`);
    }
  }

  // Enterprise integrations
  async integrateWithVaultSystems() {
    const integrations = {};

    // AWS Secrets Manager integration
    if (process.env.AWS_SECRETS_MANAGER_ENABLED) {
      integrations.awsSecretsManager = await this.connectAWSSecretsManager();
    }

    // Azure Key Vault integration
    if (process.env.AZURE_KEY_VAULT_ENABLED) {
      integrations.azureKeyVault = await this.connectAzureKeyVault();
    }

    // HashiCorp Vault integration
    if (process.env.HASHICORP_VAULT_ENABLED) {
      integrations.hashicorpVault = await this.connectHashiCorpVault();
    }

    return integrations;
  }

  // Helper methods
  generateApiKey() {
    return 'ak_' + crypto.randomBytes(32).toString('hex');
  }

  generateSecurePassword(length = 32) {
    const charset = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*';
    let password = '';

    for (let i = 0; i < length; i++) {
      password += charset.charAt(Math.floor(Math.random() * charset.length));
    }

    return password;
  }

  checkAccess(secretData, accessContext) {
    if (!accessContext.userRole) return false;
    return secretData.access.allowedRoles.includes(accessContext.userRole);
  }

  scheduleRotation(secretId, intervalMs) {
    const rotationTime = Date.now() + intervalMs;
    this.rotationSchedule.set(secretId, rotationTime);
  }

  async persistSecrets() {
    // In production, this would persist to encrypted storage
    const vaultData = {
      version: '1.0',
      encrypted: true,
      secrets: Array.from(this.secrets.entries())
    };

    await fs.mkdir(this.config.vaultPath, { recursive: true });
    await fs.writeFile(
      path.join(this.config.vaultPath, 'secrets.vault'),
      JSON.stringify(vaultData),
      { mode: 0o600 }
    );
  }

  async loadSecrets() {
    try {
      const vaultFile = path.join(this.config.vaultPath, 'secrets.vault');
      const vaultData = JSON.parse(await fs.readFile(vaultFile, 'utf8'));
      this.secrets = new Map(vaultData.secrets);
    } catch (error) {
      // No existing vault, start fresh
      this.secrets = new Map();
    }
  }

  isGDPRCompliant(action, data) {
    // GDPR compliance checks
    if (action === 'SECRET_RETRIEVED' && data.piiData) {
      return data.consentProvided === true;
    }
    return true;
  }

  async initializeAuditLogging() {
    // Initialize audit log persistence
    await fs.mkdir('./logs', { recursive: true });
  }

  // Placeholder methods for external integrations
  async connectAWSSecretsManager() { return { connected: true, service: 'AWS Secrets Manager' }; }
  async connectAzureKeyVault() { return { connected: true, service: 'Azure Key Vault' }; }
  async connectHashiCorpVault() { return { connected: true, service: 'HashiCorp Vault' }; }
  async callRotationHandler(secretId, type) { return this.generateSecurePassword(); }
  async notifyRotation(secretId, newValue) { /* Notify applications */ }
}

module.exports = EnterpriseSecretManager;

// CLI interface
if (require.main === module) {
  const secretManager = new EnterpriseSecretManager();

  async function demo() {
    await secretManager.initialize();

    // Store a sample secret
    await secretManager.storeSecret('database_password', 'super_secure_password_123', {
      type: 'password',
      classification: 'restricted',
      rotationInterval: 24 * 60 * 60 * 1000, // 24 hours
      allowedRoles: ['backend', 'admin'],
      createdBy: 'system',
      tags: ['database', 'production']
    });

    console.log('✅ Enterprise Secret Manager initialized and demo secret stored');
  }

  demo().catch(console.error);
}
