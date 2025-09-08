import fs from 'fs';

const env = process.env;
// Subscription Awareness: Check availability based on keys
const availability = {
  gpt5: !!env.OPENAI_API_KEY,
  gemini_pro: !!env.GOOGLE_API_KEY,
  gemini_ultra: !!env.GOOGLE_API_KEY, // Same key, usage gated by task complexity
  perplexity: !!env.PERPLEXITY_API_KEY,
  grok: !!env.XAI_API_KEY,
  claude: !!env.ANTHROPIC_API_KEY,
};

// The Model Cascade: Optimized routing (Cost/Capability trade-off)
const ROUTE = {
  news:       ['grok', 'perplexity', 'gpt5'],          // Real-time -> Cited Web -> Synthesis
  market_scan:['perplexity', 'gpt5', 'gemini_pro'],    // Cited Web -> Synthesis -> Reasoning
  ux_ideation:['gemini_pro', 'gemini_ultra'],          // Reasoning -> Deep/Ambiguous
  code_schema:['claude', 'gemini_pro', 'gpt5'],        // Code -> Reasoning -> Synthesis
  general_research:['gpt5', 'perplexity', 'gemini_pro'],
  flight_search_analysis: ['perplexity', 'gemini_pro', 'gpt5'], // Flight-specific routing
  arrival_optimization: ['gemini_pro', 'claude', 'gpt5'], // Complex optimization
};

const task = JSON.parse(process.argv[2] || '{"type":"general_research","query":"(empty)"}');
// Check if task type exists in routes
const taskRoute = ROUTE[task.type];
const usingFallback = !taskRoute;
// Filter the route by available keys
const seq = (taskRoute || ROUTE.general_research).filter(m => availability[m]);

const plan = {
  task,
  chosen: seq.length ? seq : ['(no-keys-available)'],
  availability,
  fallback_used: usingFallback ? 'general_research' : undefined,
  note: !seq.length ? 'No provider keys set; producing a placeholder record.' : undefined,
  ops: {
    router: {
      usedRoute: seq.length ? seq.join(' → ') : '(no-keys-available)',
      fallbackUsed: usingFallback,
      stdoutNote: usingFallback ? ' (fallback to general_research)' : ''
    },
    timestamp: new Date().toISOString()
  }
};

fs.writeFileSync('artifacts/route_plan.json', JSON.stringify(plan, null, 2));
const fallbackNote = usingFallback ? ' (fallback to general_research)' : '';
console.log(`Route Plan: ${plan.chosen.join(' → ')}${fallbackNote}`);
