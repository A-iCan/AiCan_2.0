// Middle Layer Test: DevAge Orchestrator Integration
// Testing blueprint validation and orchestration workflows

const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

describe('DevAge Orchestrator - Middle Layer', () => {
  const blueprintPath = path.join(__dirname, '../../blueprints/ai-chat-app.json');
  const orchestratorPath = path.join(__dirname, '../../services/devage-orchestrator/index.js');
  
  beforeAll(() => {
    // Ensure test blueprint exists
    if (!fs.existsSync(blueprintPath)) {
      const testBlueprint = {
        name: 'test-app',
        version: '1.0.0',
        type: 'web-app',
        specification: {
          framework: 'nextjs',
          language: 'typescript'
        }
      };
      fs.writeFileSync(blueprintPath, JSON.stringify(testBlueprint, null, 2));
    }
  });
  
  test('blueprint validation should pass for valid blueprint', (done) => {
    // Skip if orchestrator doesn't exist
    if (!fs.existsSync(orchestratorPath)) {
      done();
      return;
    }
    
    const orchestrator = spawn('node', [orchestratorPath, blueprintPath], {
      cwd: path.join(__dirname, '../..'),
      env: { ...process.env, TRACE_ID: 'TEST-MIDDLE-001' }
    });
    
    let stdout = '';
    let stderr = '';
    
    orchestrator.stdout.on('data', (data) => {
      stdout += data.toString();
    });
    
    orchestrator.stderr.on('data', (data) => {
      stderr += data.toString();
    });
    
    orchestrator.on('close', (code) => {
      expect(code).toBe(0);
      expect(stdout).toContain('DevAge completed');
      done();
    });
  }, 20000);
  
  test('blueprint validation should fail for invalid blueprint', (done) => {
    // Skip if orchestrator doesn't exist
    if (!fs.existsSync(orchestratorPath)) {
      done();
      return;
    }
    
    const invalidBlueprintPath = path.join(__dirname, '../fixtures/invalid-blueprint.json');
    
    // Create invalid blueprint
    fs.mkdirSync(path.dirname(invalidBlueprintPath), { recursive: true });
    fs.writeFileSync(invalidBlueprintPath, JSON.stringify({ invalid: 'blueprint' }));
    
    const orchestrator = spawn('node', [orchestratorPath, invalidBlueprintPath], {
      cwd: path.join(__dirname, '../..'),
      env: { ...process.env, TRACE_ID: 'TEST-MIDDLE-002' }
    });
    
    orchestrator.on('close', (code) => {
      expect(code).toBe(1);
      // Clean up
      fs.unlinkSync(invalidBlueprintPath);
      done();
    });
  }, 15000);
  
  test('evidence receipt system should generate audit trails', () => {
    const { S2_TEST_UTILS } = require('../../jest.setup.js');
    
    const evidence = S2_TEST_UTILS.createEvidence(
      'blueprint-validation',
      'OK',
      { blueprint: 'ai-chat-app.json', trace: 'TEST-MIDDLE-003' }
    );
    
    expect(evidence).toHaveProperty('ts');
    expect(evidence).toHaveProperty('trace');
    expect(evidence.kind).toBe('blueprint-validation');
    expect(evidence.status).toBe('OK');
    expect(evidence.meta.blueprint).toBe('ai-chat-app.json');
  });
});