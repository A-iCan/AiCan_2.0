#!/usr/bin/env node
// Tu Terminal: Policy-as-Code Guardrail Simulation
// Evidence: SRE policy enforcement patterns + safe defaults approach
// Purpose: Lightweight policy validation without breaking working system

class TuPolicyEngine {
    constructor() {
        this.policies = {
            // Input validation policies
            input_constraints: {
                max_questions: 10,
                max_corpus_refs: 20,
                idea_id_pattern: /^[a-zA-Z0-9-_]{3,50}$/,
                required_domains: ['market', 'technical', 'competitive', 'regulatory']
            },
            
            // Resource policies
            resource_limits: {
                max_pipeline_duration_ms: 10000, // 10 seconds
                max_cost_usd: 0.10, // 10 cents
                max_concurrent_requests: 5
            },
            
            // Quality gates
            quality_requirements: {
                min_acceptance_criteria: 1,
                required_stages: ['research', 'blueprint', 'prototype'],
                min_confidence_score: 0.7
            }
        };
        
        this.active_requests = 0;
        this.policy_violations = [];
    }
    
    evaluateInputPolicy(input) {
        const violations = [];
        const policies = this.policies.input_constraints;
        
        // Check idea_id format
        if (!policies.idea_id_pattern.test(input.idea_id || '')) {
            violations.push('idea_id must be 3-50 alphanumeric characters, hyphens, or underscores');
        }
        
        // Check questions limit
        if (input.questions && input.questions.length > policies.max_questions) {
            violations.push(`questions array exceeds maximum of ${policies.max_questions}`);
        }
        
        // Check corpus_refs limit
        if (input.corpus_refs && input.corpus_refs.length > policies.max_corpus_refs) {
            violations.push(`corpus_refs array exceeds maximum of ${policies.max_corpus_refs}`);
        }
        
        // Check domains are valid
        if (input.domains) {
            const invalidDomains = input.domains.filter(domain => 
                !policies.required_domains.includes(domain)
            );
            if (invalidDomains.length > 0) {
                violations.push(`invalid domains: ${invalidDomains.join(', ')}`);
            }
        }
        
        return {
            allowed: violations.length === 0,
            violations: violations,
            policy_type: 'input_constraints'
        };
    }
    
    evaluateResourcePolicy(duration_ms, cost_usd) {
        const violations = [];
        const policies = this.policies.resource_limits;
        
        // Check pipeline duration
        if (duration_ms > policies.max_pipeline_duration_ms) {
            violations.push(`pipeline duration ${duration_ms}ms exceeds limit ${policies.max_pipeline_duration_ms}ms`);
        }
        
        // Check cost limit
        if (cost_usd > policies.max_cost_usd) {
            violations.push(`cost $${cost_usd.toFixed(4)} exceeds limit $${policies.max_cost_usd.toFixed(4)}`);
        }
        
        // Check concurrent requests
        if (this.active_requests > policies.max_concurrent_requests) {
            violations.push(`concurrent requests ${this.active_requests} exceeds limit ${policies.max_concurrent_requests}`);
        }
        
        return {
            allowed: violations.length === 0,
            violations: violations,
            policy_type: 'resource_limits'
        };
    }
    
    evaluateQualityPolicy(result) {
        const violations = [];
        const policies = this.policies.quality_requirements;
        
        // Check stages completion
        const completedStages = result.stages_completed || [];
        const missingStages = policies.required_stages.filter(stage => 
            !completedStages.includes(stage)
        );
        if (missingStages.length > 0) {
            violations.push(`missing required stages: ${missingStages.join(', ')}`);
        }
        
        // Check acceptance criteria (from blueprint stage)
        if (result.blueprint && result.blueprint.acceptance_criteria) {
            const criteriaCount = result.blueprint.acceptance_criteria.length || 0;
            if (criteriaCount < policies.min_acceptance_criteria) {
                violations.push(`insufficient acceptance criteria: ${criteriaCount} < ${policies.min_acceptance_criteria}`);
            }
        }
        
        return {
            allowed: violations.length === 0,
            violations: violations,
            policy_type: 'quality_requirements'
        };
    }
    
    recordViolation(violation) {
        this.policy_violations.push({
            timestamp: new Date().toISOString(),
            ...violation
        });
    }
    
    getPolicyReport() {
        return {
            total_violations: this.policy_violations.length,
            violations_by_type: this.policy_violations.reduce((acc, v) => {
                acc[v.policy_type] = (acc[v.policy_type] || 0) + 1;
                return acc;
            }, {}),
            recent_violations: this.policy_violations.slice(-5),
            policy_health: this.policy_violations.length === 0 ? 'HEALTHY' : 'VIOLATIONS_DETECTED',
            evidence_base: 'SRE policy enforcement patterns'
        };
    }
}

// Policy simulation test
const runPolicySimulation = () => {
    console.log('🛡️  Tu Terminal: Policy-as-Code Guardrail Simulation');
    console.log('===================================================');
    console.log('Evidence: SRE policy enforcement + safe defaults approach');
    
    const policyEngine = new TuPolicyEngine();
    
    console.log('');
    console.log('🧪 Testing policy evaluation...');
    
    const testCases = [
        {
            name: 'Valid Input Policy Test',
            type: 'input',
            data: {
                idea_id: 'valid-test-idea',
                corpus_refs: ['data1.json', 'data2.json'],
                questions: ['Test question 1?', 'Test question 2?'],
                domains: ['market', 'technical']
            },
            shouldPass: true
        },
        {
            name: 'Invalid Input Policy Test (Bad ID)',
            type: 'input',
            data: {
                idea_id: 'x', // Too short
                corpus_refs: ['data1.json'],
                questions: ['Test question?'],
                domains: ['market']
            },
            shouldPass: false
        },
        {
            name: 'Valid Resource Policy Test',
            type: 'resource',
            data: {
                duration_ms: 1500,
                cost_usd: 0.025
            },
            shouldPass: true
        },
        {
            name: 'Invalid Resource Policy Test (Expensive)',
            type: 'resource',
            data: {
                duration_ms: 2000,
                cost_usd: 0.50 // Exceeds limit
            },
            shouldPass: false
        },
        {
            name: 'Valid Quality Policy Test',
            type: 'quality',
            data: {
                stages_completed: ['research', 'blueprint', 'prototype'],
                blueprint: {
                    acceptance_criteria: ['Criterion 1', 'Criterion 2']
                }
            },
            shouldPass: true
        }
    ];
    
    let testsPassed = 0;
    let testsTotal = 0;
    
    for (const testCase of testCases) {
        testsTotal++;
        
        let evaluation;
        
        switch (testCase.type) {
            case 'input':
                evaluation = policyEngine.evaluateInputPolicy(testCase.data);
                break;
            case 'resource':
                evaluation = policyEngine.evaluateResourcePolicy(
                    testCase.data.duration_ms,
                    testCase.data.cost_usd
                );
                break;
            case 'quality':
                evaluation = policyEngine.evaluateQualityPolicy(testCase.data);
                break;
            default:
                console.log(`  ⏭️  ${testCase.name}: Unknown test type`);
                continue;
        }
        
        const testPassed = evaluation.allowed === testCase.shouldPass;
        
        if (testPassed) {
            console.log(`  ✅ ${testCase.name}: ${evaluation.allowed ? 'Allowed' : 'Blocked'} (as expected)`);
            testsPassed++;
        } else {
            console.log(`  ❌ ${testCase.name}: Unexpected result`);
            if (evaluation.violations.length > 0) {
                console.log(`     Violations: ${evaluation.violations.join('; ')}`);
            }
            
            // Record violation for reporting
            if (!evaluation.allowed) {
                policyEngine.recordViolation({
                    test_case: testCase.name,
                    policy_type: evaluation.policy_type,
                    violations: evaluation.violations
                });
            }
        }
    }
    
    const testPassRate = testsTotal > 0 ? (testsPassed / testsTotal * 100).toFixed(1) : '0';
    console.log('');
    console.log(`📊 Policy Simulation Results: ${testsPassed}/${testsTotal} (${testPassRate}%)`);
    
    // Display policy report
    const policyReport = policyEngine.getPolicyReport();
    console.log('');
    console.log('📋 Policy Engine Report:');
    console.log(`  Total Violations: ${policyReport.total_violations}`);
    console.log(`  Policy Health: ${policyReport.policy_health}`);
    console.log(`  Evidence Base: ${policyReport.evidence_base}`);
    
    const overallSuccess = testsPassed >= Math.ceil(testsTotal * 0.8); // 80% pass threshold
    console.log(`🎯 Guardrail Simulation: ${overallSuccess ? '✅ PASSED' : '❌ FAILED'}`);
    
    return overallSuccess;
};

// CLI execution
if (require.main === module) {
    const success = runPolicySimulation();
    process.exit(success ? 0 : 1);
}

module.exports = { TuPolicyEngine, runPolicySimulation };
