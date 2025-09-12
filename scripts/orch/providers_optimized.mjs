/**
 * Performance-Optimized Multi-Provider AI System
 * Based on December 2025 benchmarks for solo developer efficiency
 * Implements task-specific routing for maximum performance/cost ratio
 */

import fs from 'fs';
import path from 'path';

// Load performance configuration
const configPath = path.join(process.cwd(), 'configs/performance_optimized_llm_routing.json');
const config = JSON.parse(fs.readFileSync(configPath, 'utf8'));

/**
 * Detect task type from prompt content for intelligent routing
 */
function detectTaskType(prompt) {
  const lowerPrompt = prompt.toLowerCase();
  
  // Rapid prototyping indicators
  if (lowerPrompt.includes('quick') || lowerPrompt.includes('fast') || lowerPrompt.includes('prototype')) {
    return 'rapid_prototyping';
  }
  
  // Code generation indicators  
  if (lowerPrompt.includes('generate') || lowerPrompt.includes('create') || lowerPrompt.includes('implement')) {
    return 'code_generation';
  }
  
  // Code review indicators
  if (lowerPrompt.includes('review') || lowerPrompt.includes('refactor') || lowerPrompt.includes('optimize')) {
    return 'code_review';
  }
  
  // Mathematical analysis
  if (lowerPrompt.includes('calculate') || lowerPrompt.includes('math') || lowerPrompt.includes('algorithm')) {
    return 'mathematical_analysis';
  }
  
  // Document processing
  if (lowerPrompt.includes('analyze document') || lowerPrompt.includes('parse') || lowerPrompt.includes('extract')) {
    return 'document_processing';
  }
  
  // Research tasks
  if (lowerPrompt.includes('research') || lowerPrompt.includes('find') || lowerPrompt.includes('investigate')) {
    return 'research_tasks';
  }
  
  // Complex reasoning
  if (lowerPrompt.includes('reasoning') || lowerPrompt.includes('logic') || lowerPrompt.includes('complex')) {
    return 'complex_reasoning';
  }
  
  // Agent workflows
  if (lowerPrompt.includes('agent') || lowerPrompt.includes('workflow') || lowerPrompt.includes('automate')) {
    return 'agent_workflows';
  }
  
  // Default to rapid prototyping for speed
  return 'rapid_prototyping';
}

/**
 * Get optimal model for task type
 */
function getOptimalModel(taskType) {
  const routing = config.task_routing[taskType];
  if (!routing) return config.task_routing.rapid_prototyping;
  return routing;
}

/**
 * Ultra-fast Grok Code Fast 1 provider
 */
export async function callGrokCodeFast(prompt) {
  if (!process.env.GROK_API_KEY) {
    return { model: 'grok-code-fast-1', error: 'no_key', status: 401 };
  }

  const startTime = Date.now();
  try {
    const response = await fetch('https://api.x.ai/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${process.env.GROK_API_KEY}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        model: 'grok-code-fast-1',
        messages: [{ role: 'user', content: prompt }],
        temperature: 0.1,
        max_tokens: 4000
      })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const data = await response.json();
    const responseTime = Date.now() - startTime;
    
    return {
      model: 'grok-code-fast-1',
      status: 200,
      text: data.choices[0].message.content,
      metrics: {
        response_time_ms: responseTime,
        tokens_per_sec: Math.round((data.usage?.total_tokens || 1000) / (responseTime / 1000)),
        cost_estimate: calculateCost(data.usage, config.models.grok_code_fast_1.cost_per_1m_tokens)
      }
    };
  } catch (error) {
    return {
      model: 'grok-code-fast-1',
      status: 500,
      text: `Error: ${error.message}`,
      response_time_ms: Date.now() - startTime
    };
  }
}

/**
 * Enhanced Grok 4 for complex reasoning
 */
export async function callGrok4(prompt) {
  if (!process.env.GROK_API_KEY) {
    return { model: 'grok-4', error: 'no_key', status: 401 };
  }

  const startTime = Date.now();
  try {
    const response = await fetch('https://api.x.ai/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${process.env.GROK_API_KEY}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        model: 'grok-4',
        messages: [{ role: 'user', content: prompt }],
        temperature: 0.2,
        max_tokens: 4000
      })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const data = await response.json();
    const responseTime = Date.now() - startTime;
    
    return {
      model: 'grok-4',
      status: 200,
      text: data.choices[0].message.content,
      metrics: {
        response_time_ms: responseTime,
        cost_estimate: calculateCost(data.usage, config.models.grok_4.cost_per_1m_tokens)
      }
    };
  } catch (error) {
    return {
      model: 'grok-4',
      status: 500,
      text: `Error: ${error.message}`,
      response_time_ms: Date.now() - startTime
    };
  }
}

/**
 * GPT-5 for mathematical reasoning
 */
export async function callGPT5(prompt) {
  if (!process.env.OPENAI_API_KEY) {
    return { model: 'gpt-5', error: 'no_key', status: 401 };
  }

  const startTime = Date.now();
  try {
    const response = await fetch('https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${process.env.OPENAI_API_KEY}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        model: 'gpt-5',
        messages: [{ role: 'user', content: prompt }],
        temperature: 0.1,
        max_tokens: 4000
      })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const data = await response.json();
    const responseTime = Date.now() - startTime;
    
    return {
      model: 'gpt-5',
      status: 200,
      text: data.choices[0].message.content,
      metrics: {
        response_time_ms: responseTime,
        cost_estimate: calculateCost(data.usage, config.models.gpt_5.cost_per_1m_tokens)
      }
    };
  } catch (error) {
    return {
      model: 'gpt-5',
      status: 500,
      text: `Error: ${error.message}`,
      response_time_ms: Date.now() - startTime
    };
  }
}

/**
 * OpenAI O3 Mini for cost-effective reasoning
 */
export async function callO3Mini(prompt) {
  if (!process.env.OPENAI_API_KEY) {
    return { model: 'o3-mini', error: 'no_key', status: 401 };
  }

  const startTime = Date.now();
  try {
    const response = await fetch('https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${process.env.OPENAI_API_KEY}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        model: 'o3-mini',
        messages: [{ role: 'user', content: prompt }],
        temperature: 0.1,
        max_tokens: 4000
      })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const data = await response.json();
    const responseTime = Date.now() - startTime;
    
    return {
      model: 'o3-mini',
      status: 200,
      text: data.choices[0].message.content,
      metrics: {
        response_time_ms: responseTime,
        cost_estimate: calculateCost(data.usage, config.models.openai_o3.cost_per_1m_tokens)
      }
    };
  } catch (error) {
    return {
      model: 'o3-mini',
      status: 500,
      text: `Error: ${error.message}`,
      response_time_ms: Date.now() - startTime
    };
  }
}

/**
 * Enhanced Claude Sonnet 4 provider
 */
export async function callClaudeSonnet4(prompt) {
  if (!process.env.ANTHROPIC_API_KEY) {
    return { model: 'claude-sonnet-4', error: 'no_key', status: 401 };
  }

  const startTime = Date.now();
  try {
    const response = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: {
        'x-api-key': process.env.ANTHROPIC_API_KEY,
        'Content-Type': 'application/json',
        'anthropic-version': '2023-06-01'
      },
      body: JSON.stringify({
        model: 'claude-3-5-sonnet-20241022',
        messages: [{ role: 'user', content: prompt }],
        max_tokens: 4000
      })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const data = await response.json();
    const responseTime = Date.now() - startTime;
    
    return {
      model: 'claude-sonnet-4',
      status: 200,
      text: data.content[0].text,
      metrics: {
        response_time_ms: responseTime,
        cost_estimate: calculateCost(data.usage, config.models.claude_sonnet_4.cost_per_1m_tokens)
      }
    };
  } catch (error) {
    return {
      model: 'claude-sonnet-4',
      status: 500,
      text: `Error: ${error.message}`,
      response_time_ms: Date.now() - startTime
    };
  }
}

/**
 * Enhanced Gemini 2.5 Pro provider
 */
export async function callGemini25Pro(prompt) {
  if (!process.env.GEMINI_API_KEY) {
    return { model: 'gemini-2.5-pro', error: 'no_key', status: 401 };
  }

  const modelToUse = process.env.GEMINI_MODEL || 'gemini-2.5-pro';
  const startTime = Date.now();
  
  try {
    const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${modelToUse}:generateContent?key=${process.env.GEMINI_API_KEY}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{ parts: [{ text: prompt }] }],
        generationConfig: {
          temperature: 0.1,
          maxOutputTokens: 4000
        }
      })
    });
    
    if (!response.ok) {
      const errorData = await response.json();
      return {
        model: 'gemini-2.5-pro',
        status: response.status,
        text: JSON.stringify(errorData, null, 2),
        response_time_ms: Date.now() - startTime
      };
    }
    
    const data = await response.json();
    const responseTime = Date.now() - startTime;
    
    return {
      model: 'gemini-2.5-pro',
      status: 200,
      text: data.candidates[0].content.parts[0].text,
      metrics: {
        response_time_ms: responseTime,
        cost_estimate: calculateCost(data.usageMetadata, config.models.gemini_2_5_pro.cost_per_1m_tokens)
      }
    };
  } catch (error) {
    return {
      model: 'gemini-2.5-pro',
      status: 500,
      text: `Error: ${error.message}`,
      response_time_ms: Date.now() - startTime
    };
  }
}

/**
 * Calculate cost estimate
 */
function calculateCost(usage, pricing) {
  if (!usage || !pricing) return 0;
  const inputCost = (usage.promptTokens || usage.prompt_tokens || 0) / 1000000 * pricing.input;
  const outputCost = (usage.completionTokens || usage.completion_tokens || usage.candidatesTokenCount || 0) / 1000000 * pricing.output;
  return Math.round((inputCost + outputCost) * 1000) / 1000; // Round to 3 decimal places
}

/**
 * Intelligent model router based on task detection
 */
export async function callOptimalModel(prompt) {
  const taskType = detectTaskType(prompt);
  const routing = getOptimalModel(taskType);
  
  console.log(`🎯 Task detected: ${taskType}`);
  console.log(`🚀 Routing to: ${routing.primary} (Reason: ${routing.reason})`);
  
  // Map routing names to functions
  const modelMap = {
    'grok_code_fast_1': callGrokCodeFast,
    'claude_sonnet_4': callClaudeSonnet4,
    'gpt_5': callGPT5,
    'gemini_2_5_pro': callGemini25Pro,
    'openai_o3': callO3Mini,
    'grok_4': callGrok4
  };
  
  const primaryModel = modelMap[routing.primary];
  if (primaryModel) {
    const result = await primaryModel(prompt);
    
    // If primary fails and there's a secondary, try it
    if (result.status !== 200 && routing.secondary) {
      console.log(`⚠️ Primary failed, trying secondary: ${routing.secondary}`);
      const secondaryModel = modelMap[routing.secondary];
      if (secondaryModel) {
        return await secondaryModel(prompt);
      }
    }
    
    return result;
  }
  
  // Fallback to Grok Code Fast 1 for speed
  return await callGrokCodeFast(prompt);
}

/**
 * Performance monitoring and reporting
 */
export function getPerformanceReport(results) {
  const totalCost = results.reduce((sum, r) => sum + (r.metrics?.cost_estimate || 0), 0);
  const avgResponseTime = results.reduce((sum, r) => sum + (r.metrics?.response_time_ms || 0), 0) / results.length;
  const successRate = results.filter(r => r.status === 200).length / results.length * 100;
  
  return {
    total_cost_usd: Math.round(totalCost * 1000) / 1000,
    avg_response_time_ms: Math.round(avgResponseTime),
    success_rate_percent: Math.round(successRate * 10) / 10,
    fastest_model: results.sort((a, b) => (a.metrics?.response_time_ms || Infinity) - (b.metrics?.response_time_ms || Infinity))[0]?.model,
    most_cost_effective: results.sort((a, b) => (a.metrics?.cost_estimate || Infinity) - (b.metrics?.cost_estimate || Infinity))[0]?.model
  };
}