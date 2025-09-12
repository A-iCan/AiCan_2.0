#!/usr/bin/env node

/**
 * Performance-Optimized S² Fanout System
 * Intelligently routes tasks to optimal models based on latest benchmarks
 * Designed for solo developer efficiency and cost optimization
 */

import fs from 'fs/promises';
import path from 'path';
import { 
  callOptimalModel, 
  callGrokCodeFast, 
  callClaudeSonnet4, 
  callGPT5,
  callGemini25Pro,
  callO3Mini,
  callGrok4,
  getPerformanceReport
} from './providers_optimized.mjs';

const RECEIPTS_DIR = 'receipts';

/**
 * Generate unique trace ID
 */
function generateTraceId() {
  const timestamp = Date.now();
  const random = Math.random().toString(36).substring(2, 8);
  return `ROUTE-${timestamp}-${random}`;
}

/**
 * Performance-optimized fanout strategies
 */
const FANOUT_STRATEGIES = {
  // Ultra-fast for rapid iteration
  speed_focused: {
    models: ['grok_code_fast_1', 'openai_o3'],
    description: 'Prioritizes speed and cost efficiency for rapid development'
  },
  
  // Quality-focused for complex work
  quality_focused: {
    models: ['claude_sonnet_4', 'gpt_5', 'grok_4'],
    description: 'Prioritizes accuracy and reasoning depth for complex tasks'
  },
  
  // Research-focused for learning
  research_focused: {
    models: ['grok_4', 'gemini_2_5_pro', 'gpt_5'],
    description: 'Comprehensive analysis with real-time data and large context'
  },
  
  // Intelligent single model selection
  intelligent_single: {
    models: ['optimal'],
    description: 'Uses AI to select the single best model for the task'
  },
  
  // Traditional multi-provider (compatibility mode)
  multi_provider: {
    models: ['grok_code_fast_1', 'claude_sonnet_4', 'gpt_5'],
    description: 'Traditional approach with multiple providers for comparison'
  }
};

/**
 * Detect optimal strategy from prompt
 */
function detectOptimalStrategy(prompt) {
  const lowerPrompt = prompt.toLowerCase();
  
  if (lowerPrompt.includes('quick') || lowerPrompt.includes('fast') || lowerPrompt.includes('rapid')) {
    return 'speed_focused';
  }
  
  if (lowerPrompt.includes('research') || lowerPrompt.includes('analyze') || lowerPrompt.includes('investigate')) {
    return 'research_focused';
  }
  
  if (lowerPrompt.includes('complex') || lowerPrompt.includes('detailed') || lowerPrompt.includes('thorough')) {
    return 'quality_focused';
  }
  
  if (lowerPrompt.includes('best') || lowerPrompt.includes('optimal') || lowerPrompt.includes('efficient')) {
    return 'intelligent_single';
  }
  
  // Default to speed for solo developer efficiency
  return 'speed_focused';
}

/**
 * Enhanced model calling with performance metrics
 */
async function callModelWithMetrics(modelName, prompt) {
  const startTime = Date.now();
  let result;
  
  switch (modelName) {
    case 'grok_code_fast_1':
      result = await callGrokCodeFast(prompt);
      break;
    case 'claude_sonnet_4':
      result = await callClaudeSonnet4(prompt);
      break;
    case 'gpt_5':
      result = await callGPT5(prompt);
      break;
    case 'gemini_2_5_pro':
      result = await callGemini25Pro(prompt);
      break;
    case 'openai_o3':
      result = await callO3Mini(prompt);
      break;
    case 'grok_4':
      result = await callGrok4(prompt);
      break;
    case 'optimal':
      result = await callOptimalModel(prompt);
      break;
    default:
      result = await callGrokCodeFast(prompt); // Fast fallback
  }
  
  // Ensure metrics exist
  if (!result.metrics) {
    result.metrics = {
      response_time_ms: Date.now() - startTime,
      cost_estimate: 0
    };
  }
  
  return result;
}

/**
 * Main fanout orchestration
 */
async function performanceFanout(prompt, strategy = null) {
  const trace = generateTraceId();
  const now = new Date().toISOString();
  const detectedStrategy = strategy || detectOptimalStrategy(prompt);
  const fanoutConfig = FANOUT_STRATEGIES[detectedStrategy];
  
  console.log(`🎯 S² Performance Fanout initiated (trace: ${trace})`);
  console.log(`📋 Strategy: ${detectedStrategy} - ${fanoutConfig.description}`);
  console.log(`🚀 Broadcasting to: ${fanoutConfig.models.join(', ')}...`);
  console.log();
  
  const startTime = Date.now();
  
  // Execute calls in parallel for maximum efficiency
  const promises = fanoutConfig.models.map(model => callModelWithMetrics(model, prompt));
  const results = await Promise.allSettled(promises);
  
  const totalTime = Date.now() - startTime;
  const processedResults = results.map(r => r.value || { error: String(r.reason) });
  
  // Generate performance report
  const performanceReport = getPerformanceReport(processedResults);
  
  console.log(`⚡ Total execution time: ${totalTime}ms`);
  console.log(`💰 Total cost: $${performanceReport.total_cost_usd}`);
  console.log(`🏆 Fastest model: ${performanceReport.fastest_model}`);
  console.log(`💡 Most cost-effective: ${performanceReport.most_cost_effective}`);
  console.log();
  
  // Create receipt with performance metrics
  const receipt = {
    ts: now,
    trace,
    strategy: detectedStrategy,
    kind: 'performance_fanout',
    lane: '1.Tu',
    inputs: { prompt },
    results: processedResults,
    performance: {
      ...performanceReport,
      total_time_ms: totalTime,
      strategy_used: detectedStrategy,
      models_called: fanoutConfig.models
    }
  };
  
  // Save detailed receipt
  await saveReceipt(receipt, trace);
  
  // Generate markdown summary
  await generateMarkdownSummary(receipt);
  
  // Display results
  console.log(`📊 Results: ${processedResults.filter(r => r.status === 200).length}/${processedResults.length} providers responded successfully`);
  console.log(`📝 Receipt: receipts/fanout-${trace}.md`);
  console.log(`🔍 Audit log: receipts/fanout.jsonl`);
  
  return receipt;
}

/**
 * Save receipt to audit log
 */
async function saveReceipt(receipt, trace) {
  try {
    await fs.mkdir(RECEIPTS_DIR, { recursive: true });
    
    // Append to JSONL audit log
    const jsonlPath = path.join(RECEIPTS_DIR, 'fanout.jsonl');
    await fs.appendFile(jsonlPath, JSON.stringify(receipt) + '\\n');
    
  } catch (error) {
    console.error('Failed to save receipt:', error);
  }
}

/**
 * Generate human-readable markdown summary
 */
async function generateMarkdownSummary(receipt) {
  const { trace, strategy, performance, results } = receipt;
  
  let markdown = `# S² Performance Fanout Results (trace: ${trace})\\n\\n`;
  markdown += `**Strategy:** ${strategy}\\n`;
  markdown += `**Execution Time:** ${performance.total_time_ms}ms\\n`;
  markdown += `**Total Cost:** $${performance.total_cost_usd}\\n`;
  markdown += `**Success Rate:** ${performance.success_rate_percent}%\\n\\n`;
  markdown += `---\\n\\n`;
  
  for (const result of results) {
    const status = result.status === 200 ? '✅' : '❌';
    const metrics = result.metrics || {};
    
    markdown += `## ${status} ${result.model.toUpperCase()} (status:${result.status})\\n`;
    
    if (metrics.response_time_ms) {
      markdown += `**Response Time:** ${metrics.response_time_ms}ms\\n`;
    }
    if (metrics.cost_estimate) {
      markdown += `**Cost:** $${metrics.cost_estimate}\\n`;
    }
    if (metrics.tokens_per_sec) {
      markdown += `**Speed:** ${metrics.tokens_per_sec} tokens/sec\\n`;
    }
    
    markdown += `\\n${result.text || result.error}\\n\\n---\\n\\n`;
  }
  
  // Performance summary
  markdown += `## 📊 Performance Summary\\n\\n`;
  markdown += `- **Fastest Model:** ${performance.fastest_model}\\n`;
  markdown += `- **Most Cost-Effective:** ${performance.most_cost_effective}\\n`;
  markdown += `- **Average Response Time:** ${performance.avg_response_time_ms}ms\\n`;
  markdown += `- **Strategy Efficiency:** Optimized for solo developer workflow\\n`;
  
  try {
    const markdownPath = path.join(RECEIPTS_DIR, `fanout-${trace}.md`);
    await fs.writeFile(markdownPath, markdown);
  } catch (error) {
    console.error('Failed to generate markdown summary:', error);
  }
}

/**
 * CLI interface
 */
async function main() {
  const args = process.argv.slice(2);
  if (args.length === 0) {
    console.log('Usage: node fanout_optimized.mjs <prompt> [strategy]');
    console.log('');
    console.log('Available strategies:');
    Object.entries(FANOUT_STRATEGIES).forEach(([key, config]) => {
      console.log(`  ${key}: ${config.description}`);
    });
    console.log('');
    console.log('Examples:');
    console.log('  node fanout_optimized.mjs "Generate a React component for user login"');
    console.log('  node fanout_optimized.mjs "Research latest AI trends" research_focused');
    console.log('  node fanout_optimized.mjs "Quick bug fix for authentication" speed_focused');
    process.exit(1);
  }
  
  const prompt = args[0];
  const strategy = args[1];
  
  try {
    await performanceFanout(prompt, strategy);
  } catch (error) {
    console.error('Fanout failed:', error);
    process.exit(1);
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main();
}