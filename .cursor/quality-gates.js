/**
 * Cursor Quality Gates Configuration
 * Implements SOP v22 Quality Gates for Cursor Background Agents
 */

const QUALITY_GATES = {
  P0_SECURITY: {
    enabled: true,
    checks: [
      'no-secrets-in-code',
      'no-hardcoded-credentials',
      'no-sql-injection',
      'no-xss-vulnerabilities',
      'no-cors-misconfiguration'
    ],
    action: 'BLOCK_COMMIT',
    severity: 'CRITICAL'
  },
  
  P1_PERFORMANCE: {
    enabled: true,
    thresholds: {
      response_time_p95: 2000, // ms
      memory_usage: 512, // MB
      cpu_usage: 80, // %
      bundle_size: 500 // KB
    },
    action: 'WARN',
    severity: 'HIGH'
  },
  
  P2_QUALITY: {
    enabled: true,
    thresholds: {
      test_coverage: 0.80,
      code_complexity: 10,
      hallucination_ratio: 0.05,
      maintainability_index: 70
    },
    action: 'WARN',
    severity: 'MEDIUM'
  },
  
  SOP_COMPLIANCE: {
    enabled: true,
    checks: [
      'correlation_id_present',
      'var_logging_enabled',
      'bus_message_format',
      'agent_meta_complete'
    ],
    action: 'WARN',
    severity: 'LOW'
  },

  PRODUCT_HEALTH: {
    enabled: true,
    requiredStatus: 'READY',
    action: 'BLOCK_COMMIT',
    severity: 'CRITICAL'
  }
};

/**
 * Validate code against quality gates
 */
function validateQualityGates(code, metadata) {
  const results = {
    passed: true,
    violations: [],
    warnings: []
  };
  
  // Product health check takes precedence
  if (QUALITY_GATES.PRODUCT_HEALTH.enabled) {
    const status = metadata?.deploymentStatus;
    if (status && status !== QUALITY_GATES.PRODUCT_HEALTH.requiredStatus) {
      results.passed = false;
      results.violations.push({
        type: 'PRODUCT_HEALTH',
        message: `Deployment status "${status}" is not ${QUALITY_GATES.PRODUCT_HEALTH.requiredStatus}. Resolve P0 before proceeding.`,
        severity: QUALITY_GATES.PRODUCT_HEALTH.severity
      });
      return results;
    }
  }

  // P0: Security checks
  if (QUALITY_GATES.P0_SECURITY.enabled) {
    const securityViolations = checkSecurity(code);
    if (securityViolations.length > 0) {
      results.passed = false;
      results.violations.push(...securityViolations);
    }
  }
  
  // P1: Performance checks
  if (QUALITY_GATES.P1_PERFORMANCE.enabled) {
    const perfWarnings = checkPerformance(code, metadata);
    if (perfWarnings.length > 0) {
      results.warnings.push(...perfWarnings);
    }
  }
  
  // P2: Quality checks
  if (QUALITY_GATES.P2_QUALITY.enabled) {
    const qualityWarnings = checkQuality(code, metadata);
    if (qualityWarnings.length > 0) {
      results.warnings.push(...qualityWarnings);
    }
  }
  
  // SOP Compliance checks (warn only)
  if (QUALITY_GATES.SOP_COMPLIANCE.enabled) {
    const sopViolations = checkSOPCompliance(code, metadata);
    if (sopViolations.length > 0) {
      results.warnings.push(...sopViolations);
    }
  }
  
  return results;
}

function checkSecurity(code) {
  const violations = [];
  
  // Check for hardcoded secrets
  const secretPatterns = [
    /api[_-]?key\s*=\s*['"][^'"]+['"]/i,
    /password\s*=\s*['"][^'"]+['"]/i,
    /token\s*=\s*['"][^'"]+['"]/i,
    /secret\s*=\s*['"][^'"]+['"]/i
  ];
  
  secretPatterns.forEach((pattern) => {
    if (pattern.test(code)) {
      violations.push({
        type: 'P0_SECURITY',
        message: 'Potential hardcoded secret detected',
        severity: 'CRITICAL',
        pattern: pattern.toString()
      });
    }
  });
  
  return violations;
}

function checkPerformance(code, metadata) {
  const warnings = [];
  
  // Check bundle size if available
  if (metadata.bundleSize && metadata.bundleSize > QUALITY_GATES.P1_PERFORMANCE.thresholds.bundle_size) {
    warnings.push({
      type: 'P1_PERFORMANCE',
      message: `Bundle size ${metadata.bundleSize}KB exceeds threshold ${QUALITY_GATES.P1_PERFORMANCE.thresholds.bundle_size}KB`,
      severity: 'HIGH'
    });
  }
  
  return warnings;
}

function checkQuality(code, metadata) {
  const warnings = [];
  
  // Check test coverage if available
  if (metadata.testCoverage && metadata.testCoverage < QUALITY_GATES.P2_QUALITY.thresholds.test_coverage) {
    warnings.push({
      type: 'P2_QUALITY',
      message: `Test coverage ${(metadata.testCoverage * 100).toFixed(1)}% below threshold ${(QUALITY_GATES.P2_QUALITY.thresholds.test_coverage * 100)}%`,
      severity: 'MEDIUM'
    });
  }
  
  return warnings;
}

function checkSOPCompliance(code, metadata) {
  const violations = [];
  
  // Check for correlation_id in bus messages
  if (code.includes('message_bus.jsonl') && !code.includes('correlation_id')) {
    violations.push({
      type: 'SOP_COMPLIANCE',
      message: 'Bus message missing correlation_id (SOP v22 requirement)',
      severity: 'CRITICAL'
    });
  }
  
  return violations;
}

module.exports = {
  QUALITY_GATES,
  validateQualityGates
};
