import { AgentResult, Task } from '../core/types.js';

export type SecurityCheck = {
  name: string;
  command: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  timeoutMs?: number;
};

export type SecurityReport = {
  checks: SecurityCheckResult[];
  score: number;
  vulnerabilities: number;
  passed: boolean;
};

export type SecurityCheckResult = {
  name: string;
  passed: boolean;
  severity: 'low' | 'medium' | 'high' | 'critical';
  findings: string[];
  recommendation?: string;
};

async function runSecurityCheck(check: SecurityCheck): Promise<SecurityCheckResult> {
  const { execa } = await import('execa');
  
  try {
    const cp = execa({ shell: true })`${check.command}`;
    const timeout = setTimeout(() => cp.kill('SIGTERM', { forceKillAfterTimeout: 2000 }), check.timeoutMs ?? 60000);
    const { stdout } = await cp;
    clearTimeout(timeout);
    
    // Parse security findings
    const findings = stdout.split('\n').filter(line => 
      line.includes('vulnerability') || 
      line.includes('security') ||
      line.includes('warning') ||
      line.includes('error')
    );
    
    return {
      name: check.name,
      passed: findings.length === 0,
      severity: check.severity,
      findings,
      recommendation: findings.length > 0 ? `Fix ${findings.length} ${check.severity} security issue(s)` : undefined
    };
    
  } catch (error: any) {
    return {
      name: check.name,
      passed: false,
      severity: check.severity,
      findings: [`Security check failed: ${error.message || error}`],
      recommendation: 'Review security check configuration and permissions'
    };
  }
}

export async function SecurityAgent(task: Task): Promise<AgentResult> {
  const securityChecks: SecurityCheck[] = [
    {
      name: 'Dependency Vulnerabilities',
      command: 'npm audit --audit-level=moderate --json',
      severity: 'high',
      timeoutMs: 30000
    },
    {
      name: 'Secrets Detection',
      command: 'grep -r -i "api_key\\|password\\|secret\\|token" . --exclude-dir=node_modules --exclude-dir=.git || echo "no secrets found"',
      severity: 'critical',
      timeoutMs: 15000
    },
    {
      name: 'File Permissions',
      command: 'find . -type f -perm -002 -name "*.ts" -o -name "*.js" -o -name "*.json" 2>/dev/null | head -10',
      severity: 'medium',
      timeoutMs: 10000
    },
    {
      name: 'TypeScript Security',
      command: 'tsc --noEmit --strict --exactOptionalPropertyTypes 2>&1 || echo "typescript check complete"',
      severity: 'medium',
      timeoutMs: 20000
    },
    {
      name: 'Environment Variables',
      command: 'grep -r "process\\.env" . --include="*.ts" --include="*.js" | grep -v "NODE_ENV" | head -5 || echo "env vars check complete"',
      severity: 'low',
      timeoutMs: 10000
    }
  ];
  
  const results: SecurityCheckResult[] = [];
  
  for (const check of securityChecks) {
    const result = await runSecurityCheck(check);
    results.push(result);
  }
  
  // Calculate security score
  const totalChecks = results.length;
  const passedChecks = results.filter(r => r.passed).length;
  const score = Math.round((passedChecks / totalChecks) * 100);
  
  // Count vulnerabilities by severity
  const vulnerabilities = results.reduce((count, result) => {
    if (!result.passed) {
      const severityWeight = {
        critical: 4,
        high: 3,
        medium: 2,
        low: 1
      };
      return count + severityWeight[result.severity];
    }
    return count;
  }, 0);
  
  const report: SecurityReport = {
    checks: results,
    score,
    vulnerabilities,
    passed: score >= 80 && results.filter(r => !r.passed && r.severity === 'critical').length === 0
  };
  
  // Generate security report file
  const fs = await import('node:fs');
  fs.writeFileSync('security-report.json', JSON.stringify(report, null, 2));
  
  // Generate security summary
  const summary = {
    timestamp: new Date().toISOString(),
    score,
    vulnerabilities,
    status: report.passed ? 'SECURE' : 'NEEDS_ATTENTION',
    critical_issues: results.filter(r => !r.passed && r.severity === 'critical').length,
    recommendations: results.filter(r => !r.passed).map(r => r.recommendation).filter(Boolean)
  };
  
  fs.writeFileSync('security-summary.json', JSON.stringify(summary, null, 2));
  
  return {
    ok: report.passed,
    data: report
  };
}