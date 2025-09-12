// Foundation Layer Test: Tu CLI Core Functionality
// Testing basic Tu orchestrator capabilities

const { spawn } = require('child_process');
const path = require('path');

describe('Tu CLI - Foundation Layer', () => {
  const tuBin = path.join(__dirname, '../../bin/tu');
  
  test('tu status command should return system overview', (done) => {
    const tu = spawn('python3', [tuBin, 'status'], {
      cwd: path.join(__dirname, '../..')
    });
    
    let stdout = '';
    let stderr = '';
    
    tu.stdout.on('data', (data) => {
      stdout += data.toString();
    });
    
    tu.stderr.on('data', (data) => {
      stderr += data.toString();
    });
    
    tu.on('close', (code) => {
      expect(code).toBe(0);
      expect(stdout).toContain('Tu Orchestrator Status');
      expect(stdout).toContain('DevAge');
      expect(stdout).toContain('DevMon');
      expect(stdout).toContain('DevApp');
      expect(stdout).toContain('DevOps');
      done();
    });
  }, 15000);
  
  test('tu test health should validate SRE endpoints', (done) => {
    const tu = spawn('python3', [tuBin, 'test', 'health'], {
      cwd: path.join(__dirname, '../..')
    });
    
    let stdout = '';
    
    tu.stdout.on('data', (data) => {
      stdout += data.toString();
    });
    
    tu.on('close', (code) => {
      expect(code).toBe(0);
      expect(stdout).toContain('Running S² test suite (health)');
      done();
    });
  }, 15000);
  
  test('tu should handle unknown commands gracefully', (done) => {
    const tu = spawn('python3', [tuBin, 'unknown-command'], {
      cwd: path.join(__dirname, '../..')
    });
    
    let stdout = '';
    let stderr = '';
    
    tu.stdout.on('data', (data) => {
      stdout += data.toString();
    });
    
    tu.stderr.on('data', (data) => {
      stderr += data.toString();
    });
    
    tu.on('close', (code) => {
      expect(code).toBe(1);
      expect(stdout).toContain('Unknown Tu command');
      expect(stdout).toContain('Available commands');
      done();
    });
  }, 10000);
});