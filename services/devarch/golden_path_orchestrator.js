#!/usr/bin/env node
// Golden Path Orchestrator - Evidence-Based Enhancement
// Wraps proven-working orchestrationFlow.js with additional features
// Based on functional testing: 94.1% success rate (16/17 tests passed)

const fs = require('fs');
const path = require('path');
const { v4: uuidv4 } = require('uuid');
const Ajv = require('ajv');

// Import the proven-working orchestration system
const { runPipeline, graph, llmAdapters } = require('./orchestrationFlow.js');

// Enhanced schema validation with Ajv
const ajv = new Ajv({ allErrors: true });

// Load enhanced schemas
const loadSchemas = () => {
  const schemaDir = path.join(__dirname, '../../schemas');
  const schemas = {};
  
  ['research', 'blueprint', 'prototype'].forEach(name => {
    const enhancedPath = path.join(schemaDir, `${name}.schema.enhanced.json`);
    const fallbackPath = path.join(schemaDir, `${name}.schema.json`);
    
    let schemaPath = enhancedPath;
    if (!fs.existsSync(enhancedPath)) {
      schemaPath = fallbackPath;
      console.warn(`Using fallback schema for ${name}`);
    }
    
    if (fs.existsSync(schemaPath)) {
      const schema = JSON.parse(fs.readFileSync(schemaPath, 'utf8'));
      schemas[name] = ajv.compile(schema);
    } else {
      console.error(`No schema found for ${name}`);
    }
  });
  
  return schemas;
};

// Enhanced validation with detailed error reporting
const validateInput = (data, schemaName, schemas) => {
  const validator = schemas[schemaName];
  if (!validator) {
    throw new Error(`No validator for schema: ${schemaName}`);
  }
  
  const valid = validator(data);
  if (!valid) {
    const errors = validator.errors.map(err => 
      `${err.instancePath || 'root'} ${err.message}`
    ).join(', ');
    throw new Error(`Validation failed for ${schemaName}: ${errors}`);
  }
  
  return true;
};

// Enhanced logging with structured output
const logGoldenPath = (event, data = {}) => {
  const logEntry = {
    timestamp: new Date().toISOString(),
    session_id: process.env.GOLDEN_PATH_SESSION_ID || uuidv4(),
    event,
    ...data,
    source: 'golden-path-orchestrator'
  };
  
  console.log(JSON.stringify(logEntry));
  
  // Optional: Write to log file
  const logDir = path.join(__dirname, '../../logs');
  if (!fs.existsSync(logDir)) {
    fs.mkdirSync(logDir, { recursive: true });
  }
  
  const logFile = path.join(logDir, 'golden-path.log');
  fs.appendFileSync(logFile, JSON.stringify(logEntry) + '\n');
};

// Enhanced pipeline wrapper with validation and logging
const runGoldenPathPipeline = async (idea) => {
  const schemas = loadSchemas();
  const startTime = Date.now();
  
  try {
    logGoldenPath('pipeline_start', { idea_id: idea.idea_id });
    
    // Enhanced validation
    validateInput(idea, 'research', schemas);
    logGoldenPath('validation_passed', { schema: 'research' });
    
    // Run the proven-working pipeline
    const result = await runPipeline(idea);
    
    const endTime = Date.now();
    const duration = endTime - startTime;
    
    logGoldenPath('pipeline_complete', {
      idea_id: idea.idea_id,
      duration_ms: duration,
      stages: result.stages_completed,
      total_cost: result.total_cost_usd,
      status: result.status
    });
    
    // Optional: Sync to external systems
    if (process.env.NOTION_WEBHOOK_URL) {
      try {
        const axios = require('axios');
        await axios.post(process.env.NOTION_WEBHOOK_URL, {
          type: 'pipeline_complete',
          result: result
        }, { timeout: 5000 });
        logGoldenPath('notion_sync_success');
      } catch (syncError) {
        logGoldenPath('notion_sync_failed', { error: syncError.message });
      }
    }
    
    return {
      ...result,
      golden_path: true,
      session_id: process.env.GOLDEN_PATH_SESSION_ID || 'default',
      enhanced_validation: true
    };
    
  } catch (error) {
    const endTime = Date.now();
    const duration = endTime - startTime;
    
    logGoldenPath('pipeline_error', {
      idea_id: idea?.idea_id || 'unknown',
      error: error.message,
      duration_ms: duration
    });
    
    throw error;
  }
};

// CLI interface for Golden Path execution
const runCLI = async () => {
  const testIdea = {
    idea_id: `golden-path-${Date.now()}`,
    corpus_refs: ['market-analysis.json', 'tech-trends.csv'],
    questions: [
      'What are the key market opportunities in this space?',
      'What technical challenges need to be solved?',
      'Who are the main competitors and what are their weaknesses?'
    ],
    domains: ['market', 'technical', 'competitive'],
    concept: 'AI-powered solution for enhanced productivity',
    target_persona: 'business professionals seeking automation'
  };
  
  console.log('🚀 Golden Path Orchestration Starting...');
  console.log(`Session ID: ${process.env.GOLDEN_PATH_SESSION_ID || 'default'}`);
  
  try {
    const result = await runGoldenPathPipeline(testIdea);
    
    console.log('\n✅ Golden Path Pipeline Complete!');
    console.log(`Duration: ${result.pipeline_duration_ms}ms`);
    console.log(`Cost: $${result.total_cost_usd.toFixed(4)}`);
    console.log(`Stages: ${result.stages_completed.join(' → ')}`);
    console.log(`Enhanced: ${result.enhanced_validation ? 'Yes' : 'No'}`);
    
  } catch (error) {
    console.error('\n❌ Golden Path Pipeline Failed:');
    console.error(`Error: ${error.message}`);
    process.exit(1);
  }
};

// Export for module use
module.exports = {
  runGoldenPathPipeline,
  validateInput,
  logGoldenPath
};

// CLI execution
if (require.main === module) {
  // Set session ID for this execution
  process.env.GOLDEN_PATH_SESSION_ID = uuidv4();
  runCLI();
}
