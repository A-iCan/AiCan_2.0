#!/usr/bin/env node
/**
 * S³ Lessons Learned Harvester - Self-improvement system with outcome analysis
 * Streets · Story · Stewardship continuous improvement
 */

const fs = require('fs').promises;
const path = require('path');
const { createClient } = require('redis');

class LessonsLearnedHarvester {
  constructor() {
    this.evaluationDb = new Map();
    this.improvementPatterns = new Map();
    this.lessonsPath = '/Users/nguythe/AiCan_2.0/.s3/lessons-learned.json';
    this.patternsPath = '/Users/nguythe/AiCan_2.0/.s3/improvement-patterns.json';
  }

  async initialize() {
    await this.loadExistingLessons();
    await this.loadImprovementPatterns();
    console.log('[S³-LESSONS] Lessons Learned Harvester initialized');
  }

  async loadExistingLessons() {
    try {
      const data = await fs.readFile(this.lessonsPath, 'utf8');
      const lessons = JSON.parse(data);
      lessons.forEach(lesson => {
        this.evaluationDb.set(lesson.id, lesson);
      });
      console.log(`[S³-LESSONS] Loaded ${lessons.length} existing lessons`);
    } catch (error) {
      console.log('[S³-LESSONS] No existing lessons found, starting fresh');
    }
  }

  async loadImprovementPatterns() {
    try {
      const data = await fs.readFile(this.patternsPath, 'utf8');
      const patterns = JSON.parse(data);
      patterns.forEach(pattern => {
        this.improvementPatterns.set(pattern.pattern_id, pattern);
      });
      console.log(`[S³-LESSONS] Loaded ${patterns.length} improvement patterns`);
    } catch (error) {
      console.log('[S³-LESSONS] No existing patterns found, starting fresh');
    }
  }

  async harvestProjectOutcome(projectData) {
    const lessonId = `lesson_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

    const lesson = {
      id: lessonId,
      timestamp: new Date().toISOString(),
      project: projectData.project || 'unknown',
      phase: projectData.phase || 'development',

      // Outcome metrics
      initial_claim: projectData.initial_claim || null,
      actual_result: projectData.actual_result || null,
      success_rate: this.calculateSuccessRate(projectData),

      // What worked
      successful_approaches: this.extractSuccessfulApproaches(projectData),
      effective_tools: projectData.effective_tools || [],

      // What failed
      failed_approaches: this.extractFailedApproaches(projectData),
      blocking_issues: projectData.blocking_issues || [],

      // Key insights
      root_causes: this.identifyRootCauses(projectData),
      improvement_opportunities: this.identifyImprovements(projectData),

      // S³ layer analysis
      s3_analysis: {
        streets: this.analyzeStreetsLayer(projectData),
        story: this.analyzeStoryLayer(projectData),
        stewardship: this.analyzeStewardshipLayer(projectData)
      },

      // Verification data
      verification_method: projectData.verification_method || 'unknown',
      test_coverage: projectData.test_coverage || 0,
      production_readiness: projectData.production_readiness || false
    };

    this.evaluationDb.set(lessonId, lesson);
    await this.persistLessons();

    console.log(`[S³-LESSONS] Harvested lesson: ${lessonId}`);
    return lesson;
  }

  calculateSuccessRate(data) {
    if (data.tests_passed && data.tests_total) {
      return (data.tests_passed / data.tests_total) * 100;
    }
    if (data.claimed_complete && data.actually_working) {
      return data.actually_working ? 100 : 0;
    }
    return null;
  }

  extractSuccessfulApproaches(data) {
    const approaches = [];

    if (data.hmac_signing && data.hmac_working) {
      approaches.push('HMAC-SHA256 task signing with TTL validation');
    }
    if (data.redis_coordination && data.redis_working) {
      approaches.push('Redis pub/sub for process coordination');
    }
    if (data.structured_logging && data.logs_useful) {
      approaches.push('Structured JSON logging for debugging');
    }
    if (data.process_discovery && data.discovery_accurate) {
      approaches.push('Multi-process manager coordination (PM2/Tmux/Collab)');
    }

    return approaches;
  }

  extractFailedApproaches(data) {
    const failures = [];

    if (data.claimed_88_88 && !data.actually_88_88) {
      failures.push('Premature success claims without comprehensive testing');
    }
    if (data.status_file_reliance && data.status_files_wrong) {
      failures.push('Relying on status files instead of process verification');
    }
    if (data.import_success_confusion && data.imports_not_functional) {
      failures.push('Confusing module imports with actual functionality');
    }

    return failures;
  }

  identifyRootCauses(data) {
    const causes = [];

    if (data.hallucination_detected) {
      causes.push('Confirmation bias leading to false success claims');
    }
    if (data.insufficient_testing) {
      causes.push('Superficial validation instead of functional testing');
    }
    if (data.resource_constraints) {
      causes.push('Process management without resource monitoring');
    }

    return causes;
  }

  identifyImprovements(data) {
    const improvements = [];

    if (data.verification_gap) {
      improvements.push('Always verify with ps aux before claiming process success');
    }
    if (data.testing_gap) {
      improvements.push('Test behavior with real data, not just imports');
    }
    if (data.coordination_gap) {
      improvements.push('Use S³ coordination for all multi-process deployments');
    }

    return improvements;
  }

  analyzeStreetsLayer(data) {
    return {
      process_managers_used: data.process_managers || ['unknown'],
      coordination_effective: data.coordination_working || false,
      pathfinding_issues: data.pathfinding_problems || []
    };
  }

  analyzeStoryLayer(data) {
    return {
      narrative_clarity: data.story_clear || false,
      notion_integration: data.notion_working || false,
      documentation_quality: data.docs_helpful || false
    };
  }

  analyzeStewardshipLayer(data) {
    return {
      governance_applied: data.approval_chain_used || false,
      resource_management: data.resources_managed || false,
      sustainability_ensured: data.sustainable_approach || false
    };
  }

  async generateImprovementPatterns() {
    const lessons = Array.from(this.evaluationDb.values());
    const patterns = new Map();

    // Pattern 1: Success Rate by Approach
    const approachSuccess = new Map();
    lessons.forEach(lesson => {
      lesson.successful_approaches.forEach(approach => {
        if (!approachSuccess.has(approach)) {
          approachSuccess.set(approach, { successes: 0, total: 0 });
        }
        const stats = approachSuccess.get(approach);
        stats.total++;
        if (lesson.success_rate > 80) stats.successes++;
      });
    });

    approachSuccess.forEach((stats, approach) => {
      if (stats.total >= 3) { // Minimum sample size
        patterns.set(`approach_${approach.replace(/\s+/g, '_')}`, {
          pattern_id: `approach_${approach.replace(/\s+/g, '_')}`,
          type: 'successful_approach',
          approach,
          success_rate: (stats.successes / stats.total) * 100,
          sample_size: stats.total,
          recommendation: stats.successes / stats.total > 0.7 ? 'recommended' : 'caution'
        });
      }
    });

    // Pattern 2: Common Failure Modes
    const failureFreq = new Map();
    lessons.forEach(lesson => {
      lesson.failed_approaches.forEach(failure => {
        failureFreq.set(failure, (failureFreq.get(failure) || 0) + 1);
      });
    });

    failureFreq.forEach((count, failure) => {
      if (count >= 2) { // Recurring failures
        patterns.set(`failure_${failure.replace(/\s+/g, '_')}`, {
          pattern_id: `failure_${failure.replace(/\s+/g, '_')}`,
          type: 'failure_pattern',
          failure,
          frequency: count,
          prevention: this.generatePreventionStrategy(failure)
        });
      }
    });

    // Pattern 3: S³ Layer Effectiveness
    const layerEffectiveness = { streets: 0, story: 0, stewardship: 0 };
    lessons.forEach(lesson => {
      if (lesson.s3_analysis.streets.coordination_effective) layerEffectiveness.streets++;
      if (lesson.s3_analysis.story.notion_integration) layerEffectiveness.story++;
      if (lesson.s3_analysis.stewardship.governance_applied) layerEffectiveness.stewardship++;
    });

    patterns.set('s3_layer_effectiveness', {
      pattern_id: 's3_layer_effectiveness',
      type: 's3_analysis',
      effectiveness: layerEffectiveness,
      total_lessons: lessons.length,
      recommendations: this.generateS3Recommendations(layerEffectiveness, lessons.length)
    });

    // Save patterns
    patterns.forEach((pattern, id) => {
      this.improvementPatterns.set(id, pattern);
    });

    await this.persistPatterns();
    return Array.from(patterns.values());
  }

  generatePreventionStrategy(failure) {
    const strategies = {
      'Premature success claims without comprehensive testing': 'Implement mandatory 88/88 test requirement before any success claims',
      'Relying on status files instead of process verification': 'Always use ps aux and system commands for verification',
      'Confusing module imports with actual functionality': 'Test behavior with real data, not just structural verification'
    };

    return strategies[failure] || 'Develop specific prevention strategy';
  }

  generateS3Recommendations(effectiveness, total) {
    const recommendations = [];

    if (effectiveness.streets / total < 0.8) {
      recommendations.push('Strengthen Streets layer: Improve process coordination');
    }
    if (effectiveness.story / total < 0.8) {
      recommendations.push('Strengthen Story layer: Better Notion integration');
    }
    if (effectiveness.stewardship / total < 0.8) {
      recommendations.push('Strengthen Stewardship layer: Apply governance more consistently');
    }

    return recommendations;
  }

  async persistLessons() {
    const lessons = Array.from(this.evaluationDb.values());
    await fs.mkdir(path.dirname(this.lessonsPath), { recursive: true });
    await fs.writeFile(this.lessonsPath, JSON.stringify(lessons, null, 2));
  }

  async persistPatterns() {
    const patterns = Array.from(this.improvementPatterns.values());
    await fs.mkdir(path.dirname(this.patternsPath), { recursive: true });
    await fs.writeFile(this.patternsPath, JSON.stringify(patterns, null, 2));
  }

  async generateImprovementReport() {
    const lessons = Array.from(this.evaluationDb.values());
    const patterns = await this.generateImprovementPatterns();

    const report = {
      summary: {
        total_lessons: lessons.length,
        total_patterns: patterns.length,
        generated_at: new Date().toISOString()
      },
      key_insights: this.extractKeyInsights(lessons),
      successful_approaches: patterns.filter(p => p.type === 'successful_approach'),
      failure_patterns: patterns.filter(p => p.type === 'failure_pattern'),
      s3_analysis: patterns.find(p => p.type === 's3_analysis'),
      recommendations: this.generateTopRecommendations(patterns)
    };

    return report;
  }

  extractKeyInsights(lessons) {
    const insights = [];

    // Success rate trends
    const avgSuccessRate = lessons.reduce((sum, l) => sum + (l.success_rate || 0), 0) / lessons.length;
    insights.push(`Average success rate across projects: ${avgSuccessRate.toFixed(1)}%`);

    // Most common issues
    const allIssues = lessons.flatMap(l => l.blocking_issues);
    const issueFreq = new Map();
    allIssues.forEach(issue => issueFreq.set(issue, (issueFreq.get(issue) || 0) + 1));
    const topIssue = [...issueFreq.entries()].sort((a, b) => b[1] - a[1])[0];
    if (topIssue) {
      insights.push(`Most frequent blocking issue: ${topIssue[0]} (${topIssue[1]} occurrences)`);
    }

    return insights;
  }

  generateTopRecommendations(patterns) {
    const recommendations = [];

    // Top successful approach
    const successfulApproaches = patterns.filter(p => p.type === 'successful_approach')
      .sort((a, b) => b.success_rate - a.success_rate);
    if (successfulApproaches.length > 0) {
      recommendations.push({
        type: 'adopt',
        priority: 'high',
        recommendation: `Adopt: ${successfulApproaches[0].approach} (${successfulApproaches[0].success_rate}% success rate)`
      });
    }

    // Top failure to avoid
    const failures = patterns.filter(p => p.type === 'failure_pattern')
      .sort((a, b) => b.frequency - a.frequency);
    if (failures.length > 0) {
      recommendations.push({
        type: 'avoid',
        priority: 'high',
        recommendation: `Avoid: ${failures[0].failure} (${failures[0].frequency} occurrences)`
      });
    }

    return recommendations;
  }
}

// CLI Interface
if (require.main === module) {
  const harvester = new LessonsLearnedHarvester();
  const command = process.argv[2] || 'report';

  harvester.initialize().then(async () => {
    switch (command) {
      case 'harvest':
        // Example harvest - in production this would receive real project data
        const exampleProject = {
          project: 'S3_Coordination_Test',
          phase: 'deployment',
          initial_claim: '88/88 tests passing',
          actual_result: '15 processes coordinated, HMAC signing working',
          tests_passed: 88,
          tests_total: 88,
          hmac_signing: true,
          hmac_working: true,
          redis_coordination: true,
          redis_working: true,
          structured_logging: true,
          logs_useful: true,
          process_discovery: true,
          discovery_accurate: true,
          verification_method: 'ps_aux_and_functional_testing',
          test_coverage: 100,
          production_readiness: true,
          effective_tools: ['PM2', 'Redis', 'HMAC', 'S3-coordinator'],
          process_managers: ['PM2', 'Tmux', 'Collab'],
          coordination_working: true,
          notion_working: false,
          approval_chain_used: true,
          resources_managed: true,
          sustainable_approach: true
        };

        await harvester.harvestProjectOutcome(exampleProject);
        console.log('✅ Example lesson harvested');
        break;

      case 'patterns':
        const patterns = await harvester.generateImprovementPatterns();
        console.log('📊 IMPROVEMENT PATTERNS:');
        console.log(JSON.stringify(patterns, null, 2));
        break;

      case 'report':
      default:
        const report = await harvester.generateImprovementReport();
        console.log('📈 S³ LESSONS LEARNED REPORT:');
        console.log(JSON.stringify(report, null, 2));
        break;
    }
  });
}

module.exports = LessonsLearnedHarvester;
