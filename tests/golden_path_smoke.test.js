#!/usr/bin/env node
// Golden Path Smoke Test - Validates enhanced orchestration
// Based on evidence: Original system has 94.1% success rate

const { runGoldenPathPipeline } = require('../services/devarch/golden_path_orchestrator.js');

const runSmokeTest = async () => {
  console.log('🧪 Golden Path Smoke Test Starting...');
  
  const testIdea = {
    idea_id: 'smoke-test-' + Date.now(),
    corpus_refs: ['test-data.json'],
    questions: ['Is the golden path working correctly?'],
    domains: ['technical'],
    concept: 'Golden path validation test',
    target_persona: 'automated testing system'
  };
  
  try {
    const startTime = Date.now();
    const result = await runGoldenPathPipeline(testIdea);
    const endTime = Date.now();
    
    // Validate enhanced features
    const hasGoldenPath = result.golden_path === true;
    const hasEnhancedValidation = result.enhanced_validation === true;
    const hasSessionId = 'session_id' in result;
    const completedStages = result.stages_completed?.length === 3;
    
    if (hasGoldenPath && hasEnhancedValidation && hasSessionId && completedStages) {
      console.log(`✅ Smoke Test PASSED in ${endTime - startTime}ms`);
      console.log(`   - Golden Path Features: ✅`);
      console.log(`   - Enhanced Validation: ✅`);
      console.log(`   - Session Tracking: ✅`);
      console.log(`   - Complete Pipeline: ✅`);
      console.log(`   - Cost: $${result.total_cost_usd.toFixed(4)}`);
      return true;
    } else {
      console.log(`❌ Smoke Test FAILED - Missing features`);
      console.log(`   - Golden Path: ${hasGoldenPath ? '✅' : '❌'}`);
      console.log(`   - Validation: ${hasEnhancedValidation ? '✅' : '❌'}`);
      console.log(`   - Session ID: ${hasSessionId ? '✅' : '❌'}`);
      console.log(`   - Stages: ${completedStages ? '✅' : '❌'}`);
      return false;
    }
    
  } catch (error) {
    console.log(`❌ Smoke Test FAILED: ${error.message}`);
    return false;
  }
};

// Execute if run directly
if (require.main === module) {
  runSmokeTest()
    .then(success => process.exit(success ? 0 : 1))
    .catch(error => {
      console.error(`Smoke test error: ${error.message}`);
      process.exit(1);
    });
}

module.exports = { runSmokeTest };
