// Peak Layer Test: SRE Health Checks & Production Readiness
// Testing enterprise-grade health monitoring and PRR compliance

const { S2_TEST_UTILS } = require('../../jest.setup.js');
const { spawn } = require('child_process');
const path = require('path');

describe('SRE Health Checks - Peak Layer', () => {
  const requireReadyScript = path.join(__dirname, '../../scripts/ci/require_ready.sh');
  
  test('health check utility should validate endpoints', async () => {
    // Test against a known reliable endpoint
    const result = await S2_TEST_UTILS.healthCheck('https://httpbin.org/status/200', 5000);
    
    expect(result.status).toBe(200);
    expect(result.ok).toBe(true);
    expect(result.health).toBe('healthy');
  }, 10000);
  
  test('health check should handle unhealthy endpoints', async () => {
    const result = await S2_TEST_UTILS.healthCheck('https://httpbin.org/status/500', 5000);
    
    expect(result.status).toBe(500);
    expect(result.ok).toBe(false);
    expect(result.health).toBe('unhealthy');
  }, 10000);
  
  test('health check should handle timeout scenarios', async () => {
    const result = await S2_TEST_UTILS.healthCheck('https://httpbin.org/delay/10', 2000);
    
    expect(result.ok).toBe(false);
    expect(result.health).toBe('unhealthy');
    expect(result).toHaveProperty('error');
  }, 15000);
  
  test('require_ready script should validate healthy endpoints', (done) => {
    if (!require('fs').existsSync(requireReadyScript)) {
      console.log('Skipping require_ready test - script not found');
      done();
      return;
    }
    
    const healthCheck = spawn('bash', [requireReadyScript, 'https://httpbin.org/status/200'], {
      cwd: path.join(__dirname, '../..')
    });
    
    let stdout = '';
    
    healthCheck.stdout.on('data', (data) => {
      stdout += data.toString();
    });
    
    healthCheck.on('close', (code) => {
      expect(code).toBe(0);
      expect(stdout).toContain('✅ READY');
      done();
    });
  }, 15000);
  
  test('PRR artifacts should be present for production readiness', () => {
    const fs = require('fs');
    const basePath = path.join(__dirname, '../..');
    
    // Check for core PRR artifacts
    const prr_artifacts = [
      '.github/workflows/s2-governance.yml',
      'scripts/ci/require_ready.sh',
      'jest.config.js',
      'bin/tu'
    ];
    
    prr_artifacts.forEach(artifact => {
      const artifactPath = path.join(basePath, artifact);
      expect(fs.existsSync(artifactPath)).toBe(true);
    });
  });
  
  test('governance workflow should include all required jobs', () => {
    const fs = require('fs');
    const workflowPath = path.join(__dirname, '../../.github/workflows/s2-governance.yml');
    
    if (!fs.existsSync(workflowPath)) {
      console.log('Skipping governance workflow test - workflow not found');
      return;
    }
    
    const workflowContent = fs.readFileSync(workflowPath, 'utf8');
    
    // Verify all required enterprise jobs are present
    expect(workflowContent).toContain('contracts:');
    expect(workflowContent).toContain('dependency-review:');
    expect(workflowContent).toContain('prr-checks:');
    expect(workflowContent).toContain('tests:');
    expect(workflowContent).toContain('security:');
    expect(workflowContent).toContain('codeql:');
    expect(workflowContent).toContain('deploy:');
    
    // Verify security scanning is present
    expect(workflowContent).toContain('sbom-action');
    expect(workflowContent).toContain('trivy-action');
    expect(workflowContent).toContain('codeql-action');
  });
});