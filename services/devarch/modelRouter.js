// Dynamic Model Router - Cloned from AWS Bedrock patterns
// Scores models on latency, cost, accuracy and selects optimal provider at runtime

const providers = [
  { 
    name: "gemini-2.5-pro", 
    latency: 150, 
    cost: 0.002, 
    accuracy: 0.90,
    specialties: ["research", "long-context", "market-analysis"],
    max_tokens: 2000000
  },
  { 
    name: "claude-opus-4.1", 
    latency: 180, 
    cost: 0.003, 
    accuracy: 0.92,
    specialties: ["creative", "refactor", "code-review", "writing"],
    max_tokens: 200000
  },
  { 
    name: "gpt-5-pro", 
    latency: 220, 
    cost: 0.004, 
    accuracy: 0.95,
    specialties: ["reasoning", "analysis", "problem-solving"],
    max_tokens: 128000
  },
  { 
    name: "deepseek-v2", 
    latency: 130, 
    cost: 0.0015, 
    accuracy: 0.88,
    specialties: ["optimization", "performance", "scaling"],
    max_tokens: 64000
  },
  { 
    name: "codex-cli", 
    latency: 160, 
    cost: 0.0025, 
    accuracy: 0.91,
    specialties: ["codegen", "testing", "debugging"],
    max_tokens: 32000
  },
  { 
    name: "perplexity-pro", 
    latency: 140, 
    cost: 0.002, 
    accuracy: 0.87,
    specialties: ["real-time", "research", "fact-checking"],
    max_tokens: 16000
  }
];

// Scoring algorithm following AWS Bedrock patterns
function calculateScore(provider, task_type, constraints = {}) {
  const { 
    max_latency = 5000, 
    max_cost = 0.01, 
    min_accuracy = 0.85,
    preferred_specialties = []
  } = constraints;

  // Base score from provider metrics
  const latency_score = provider.latency <= max_latency ? (1 / provider.latency) * 1000 : 0;
  const cost_score = provider.cost <= max_cost ? (1 / provider.cost) * 100 : 0;
  const accuracy_score = provider.accuracy >= min_accuracy ? provider.accuracy * 100 : 0;
  
  // Specialty bonus (Google DeepMind pattern)
  const specialty_bonus = preferred_specialties.length > 0 ? 
    provider.specialties.filter(s => preferred_specialties.includes(s)).length * 10 : 0;
  
  // Task-specific scoring
  let task_bonus = 0;
  switch (task_type) {
    case 'research':
      task_bonus = provider.specialties.includes('research') ? 20 : 0;
      break;
    case 'creative':
      task_bonus = provider.specialties.includes('creative') ? 20 : 0;
      break;
    case 'code':
      task_bonus = provider.specialties.includes('codegen') ? 20 : 0;
      break;
    case 'reasoning':
      task_bonus = provider.specialties.includes('reasoning') ? 20 : 0;
      break;
  }

  // Weighted composite score (Microsoft Azure ML pattern)
  const composite_score = 
    (accuracy_score * 0.4) +     // Accuracy is most important
    (latency_score * 0.3) +      // Speed matters for UX
    (cost_score * 0.2) +         // Cost optimization
    (specialty_bonus * 0.05) +   // Domain expertise
    (task_bonus * 0.05);         // Task alignment

  return {
    provider: provider.name,
    score: Math.round(composite_score * 100) / 100,
    breakdown: {
      accuracy_score: Math.round(accuracy_score * 100) / 100,
      latency_score: Math.round(latency_score * 100) / 100,
      cost_score: Math.round(cost_score * 100) / 100,
      specialty_bonus,
      task_bonus,
      composite_score: Math.round(composite_score * 100) / 100
    }
  };
}

// Main selection function
function selectProvider(task_type, constraints = {}) {
  const scores = providers.map(provider => 
    calculateScore(provider, task_type, constraints)
  );

  // Sort by composite score (descending)
  scores.sort((a, b) => b.score - a.score);
  
  const selected = scores[0];
  const provider = providers.find(p => p.name === selected.provider);

  return {
    selected_provider: provider,
    score_breakdown: selected.breakdown,
    alternatives: scores.slice(1, 3), // Top 2 alternatives
    selection_metadata: {
      task_type,
      constraints,
      timestamp: new Date().toISOString(),
      selection_reason: `Optimal score: ${selected.score} (accuracy: ${provider.accuracy}, latency: ${provider.latency}ms, cost: $${provider.cost})`
    }
  };
}

// Circuit breaker pattern for failed providers
const circuit_breaker = {
  failures: new Map(),
  failure_threshold: 3,
  recovery_time: 300000, // 5 minutes
  
  isProviderAvailable(provider_name) {
    const failures = this.failures.get(provider_name);
    if (!failures) return true;
    
    const { count, last_failure } = failures;
    const time_since_failure = Date.now() - last_failure;
    
    // Reset circuit if recovery time has passed
    if (time_since_failure > this.recovery_time) {
      this.failures.delete(provider_name);
      return true;
    }
    
    return count < this.failure_threshold;
  },
  
  recordFailure(provider_name) {
    const failures = this.failures.get(provider_name) || { count: 0, last_failure: 0 };
    failures.count++;
    failures.last_failure = Date.now();
    this.failures.set(provider_name, failures);
  }
};

// Enhanced selection with circuit breaker
function selectProviderWithFallback(task_type, constraints = {}) {
  const initial_selection = selectProvider(task_type, constraints);
  
  // Check if primary selection is available
  if (circuit_breaker.isProviderAvailable(initial_selection.selected_provider.name)) {
    return initial_selection;
  }
  
  // Find first available alternative
  for (const alternative of initial_selection.alternatives) {
    if (circuit_breaker.isProviderAvailable(alternative.provider)) {
      const fallback_provider = providers.find(p => p.name === alternative.provider);
      return {
        ...initial_selection,
        selected_provider: fallback_provider,
        fallback_reason: `Primary provider ${initial_selection.selected_provider.name} unavailable, using fallback`
      };
    }
  }
  
  // If all alternatives are down, return lowest latency available provider
  const available_providers = providers.filter(p => 
    circuit_breaker.isProviderAvailable(p.name)
  );
  
  if (available_providers.length === 0) {
    throw new Error('All model providers unavailable - system degraded');
  }
  
  const emergency_provider = available_providers.sort((a, b) => a.latency - b.latency)[0];
  
  return {
    selected_provider: emergency_provider,
    emergency_fallback: true,
    fallback_reason: 'All optimal providers unavailable, using emergency fallback',
    timestamp: new Date().toISOString()
  };
}

module.exports = {
  selectProvider,
  selectProviderWithFallback,
  calculateScore,
  circuit_breaker,
  providers
};