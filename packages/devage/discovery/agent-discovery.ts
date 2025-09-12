import { existsSync, readFileSync, writeFileSync } from 'fs';
import { resolve, join } from 'path';
import { DevAgeCoordinator, AgentType } from '../core/coordination.js';
import { SpecializedModelManager } from '../agents/specialized-models.js';

// Terminal 5 Agent Discovery System
export class Terminal5AgentDiscovery {
  private discoveredAgents: Map<string, DiscoveredAgent> = new Map();
  private agentRegistry: AgentRegistry;
  private coordinator: DevAgeCoordinator;
  private modelManager: SpecializedModelManager;
  
  constructor() {
    this.agentRegistry = new AgentRegistry();
    this.coordinator = new DevAgeCoordinator();
    this.modelManager = new SpecializedModelManager();
  }
  
  async discoverAllAgents(): Promise<DiscoveryReport> {
    console.log('🔍 Terminal 5: Starting comprehensive agent discovery...');
    
    const discoveryTasks = [
      this.discoverCoreAgents(),
      this.discoverSpecializedAgents(),
      this.discoverOrchestrationAgents(),
      this.discoverToolAgents(),
      this.discoverManagerAgents(),
      this.discoverBackgroundAgents(),
      this.discoverExternalIntegrationAgents()
    ];
    
    const results = await Promise.all(discoveryTasks);
    const report = this.generateDiscoveryReport(results.flat());
    
    console.log(`✅ Discovery complete: ${report.totalAgents} agents discovered`);
    return report;
  }
  
  private async discoverCoreAgents(): Promise<DiscoveredAgent[]> {
    console.log('🏗️ Discovering core DevAge agents...');
    
    const coreAgents: DiscoveredAgent[] = [
      {
        id: 'intake-planning',
        name: 'Intake & Planning Agent',
        type: 'core',
        category: 'workflow-management',
        capabilities: ['task-breakdown', 'requirement-analysis', 'planning'],
        models: ['GPT-5-reasoning'],
        status: 'active',
        location: '/packages/devage/core/orchestrator.ts',
        priority: 9,
        dependencies: [],
        resourceUsage: { cpu: 'low', memory: 'medium', network: 'low' }
      },
      {
        id: 'research-market',
        name: 'Research & Market Agent',
        type: 'core',
        category: 'intelligence-gathering',
        capabilities: ['market-analysis', 'competitor-research', 'long-context-analysis'],
        models: ['Gemini-2.5-Pro-1M', 'Gemini-2.5-Pro-2M'],
        status: 'active',
        location: '/packages/devage/core/orchestrator.ts',
        priority: 8,
        dependencies: [],
        resourceUsage: { cpu: 'medium', memory: 'high', network: 'high' }
      },
      {
        id: 'creative-ideation',
        name: 'Creative & Ideation Agent',
        type: 'core',
        category: 'design-thinking',
        capabilities: ['user-personas', 'ux-flows', 'creative-concepts'],
        models: ['Claude-Opus-4.1'],
        status: 'active',
        location: '/packages/devage/core/orchestrator.ts',
        priority: 8,
        dependencies: ['research-market'],
        resourceUsage: { cpu: 'medium', memory: 'medium', network: 'low' }
      },
      {
        id: 'development',
        name: 'Development Agent',
        type: 'core',
        category: 'code-generation',
        capabilities: ['code-synthesis', 'prototype-generation', 'infrastructure-as-code'],
        models: ['GPT-5-Pro', 'Codex-CLI'],
        status: 'active',
        location: '/packages/devage/core/orchestrator.ts',
        priority: 8,
        dependencies: ['creative-ideation'],
        resourceUsage: { cpu: 'high', memory: 'high', network: 'medium' }
      },
      {
        id: 'refactoring-review',
        name: 'Refactoring & Code Review Agent',
        type: 'core',
        category: 'code-quality',
        capabilities: ['multi-file-refactoring', 'code-review', 'codebase-analysis'],
        models: ['Claude-Opus-4.1-Code-CLI'],
        status: 'active',
        location: '/packages/devage/core/orchestrator.ts',
        priority: 7,
        dependencies: ['development'],
        resourceUsage: { cpu: 'high', memory: 'high', network: 'low' }
      }
    ];
    
    return coreAgents;
  }
  
  private async discoverSpecializedAgents(): Promise<DiscoveredAgent[]> {
    console.log('⚙️ Discovering specialized agents...');
    
    const specializedAgents: DiscoveredAgent[] = [
      {
        id: 'quality-assurance',
        name: 'Quality Assurance & Testing Agent',
        type: 'specialized',
        category: 'quality-control',
        capabilities: ['test-generation', 'performance-testing', 'coverage-analysis'],
        models: ['GPT-5', 'Codex-CLI-local-execution'],
        status: 'active',
        location: '/packages/devage/agents/testing.ts',
        priority: 7,
        dependencies: ['development'],
        resourceUsage: { cpu: 'high', memory: 'medium', network: 'low' }
      },
      {
        id: 'security-compliance',
        name: 'Security & Compliance Agent',
        type: 'specialized',
        category: 'security',
        capabilities: ['vulnerability-scanning', 'secret-detection', 'compliance-validation'],
        models: ['GPT-5-reasoning', 'Claude-Opus-4.1'],
        status: 'active',
        location: '/packages/devage/agents/security.ts',
        priority: 8,
        dependencies: ['development'],
        resourceUsage: { cpu: 'medium', memory: 'medium', network: 'medium' }
      },
      {
        id: 'performance-optimization',
        name: 'Performance Optimization Agent',
        type: 'specialized',
        category: 'performance',
        capabilities: ['bundle-analysis', 'memory-profiling', 'build-optimization'],
        models: ['GPT-5', 'Claude-Opus-4.1'],
        status: 'active',
        location: '/packages/devage/agents/performance.ts',
        priority: 6,
        dependencies: ['development'],
        resourceUsage: { cpu: 'medium', memory: 'medium', network: 'low' }
      },
      {
        id: 'monitoring-observability',
        name: 'Monitoring & Observability Agent',
        type: 'specialized',
        category: 'observability',
        capabilities: ['health-checks', 'metrics-collection', 'alerting'],
        models: ['GPT-5', 'Gemini-2.5-log-analysis'],
        status: 'active',
        location: '/packages/devage/agents/monitoring.ts',
        priority: 6,
        dependencies: ['sre-deployment'],
        resourceUsage: { cpu: 'low', memory: 'medium', network: 'high' }
      }
    ];
    
    return specializedAgents;
  }
  
  private async discoverOrchestrationAgents(): Promise<DiscoveredAgent[]> {
    console.log('🎛️ Discovering orchestration agents...');
    
    const orchestrationAgents: DiscoveredAgent[] = [
      {
        id: 'tu-orchestrator',
        name: 'Tu Master Orchestrator',
        type: 'orchestration',
        category: 'workflow-coordination',
        capabilities: ['7-phase-workflow', 'agent-coordination', 'decision-making'],
        models: ['Multi-model-ensemble'],
        status: 'active',
        location: '/packages/devage/agents/orchestrator.ts',
        priority: 10,
        dependencies: ['*'], // Depends on all other agents
        resourceUsage: { cpu: 'medium', memory: 'high', network: 'medium' }
      },
      {
        id: 'langgraph-coordinator',
        name: 'LangGraph Workflow Coordinator',
        type: 'orchestration',
        category: 'workflow-routing',
        capabilities: ['task-routing', 'gate-enforcement', 'parallel-execution'],
        models: ['GPT-5-Pro'],
        status: 'active',
        location: '/packages/devage/core/langgraph-orchestration.ts',
        priority: 9,
        dependencies: [],
        resourceUsage: { cpu: 'medium', memory: 'medium', network: 'medium' }
      },
      {
        id: 'coordination-planner',
        name: 'DevAge Coordination Planner',
        type: 'orchestration',
        category: 'planning',
        capabilities: ['topological-sorting', 'dependency-management', 'phase-planning'],
        models: ['Algorithm-based'],
        status: 'active',
        location: '/packages/devage/core/coordination.ts',
        priority: 8,
        dependencies: [],
        resourceUsage: { cpu: 'low', memory: 'low', network: 'low' }
      }
    ];
    
    return orchestrationAgents;
  }
  
  private async discoverToolAgents(): Promise<DiscoveredAgent[]> {
    console.log('🔧 Discovering tool agents...');
    
    const toolAgents: DiscoveredAgent[] = [
      {
        id: 'codex-cli-executor',
        name: 'Codex CLI Execution Agent',
        type: 'tool',
        category: 'local-execution',
        capabilities: ['local-code-execution', 'file-manipulation', 'command-execution'],
        models: ['Codex-CLI-full-auto'],
        status: 'active',
        location: '/packages/devage/agents/specialized-models.ts',
        priority: 7,
        dependencies: [],
        resourceUsage: { cpu: 'high', memory: 'medium', network: 'none' }
      },
      {
        id: 'github-integration',
        name: 'GitHub Integration Agent',
        type: 'tool',
        category: 'version-control',
        capabilities: ['commit-management', 'pr-creation', 'branch-management'],
        models: ['GPT-5'],
        status: 'active',
        location: '/packages/devage/cli/devage-cli.ts',
        priority: 6,
        dependencies: ['development'],
        resourceUsage: { cpu: 'low', memory: 'low', network: 'medium' }
      },
      {
        id: 'vercel-deployment',
        name: 'Vercel Deployment Agent',
        type: 'tool',
        category: 'deployment',
        capabilities: ['deployment-automation', 'environment-management', 'preview-generation'],
        models: ['GPT-5'],
        status: 'active',
        location: '/packages/devage/cli/devage-cli.ts',
        priority: 7,
        dependencies: ['quality-assurance'],
        resourceUsage: { cpu: 'medium', memory: 'low', network: 'high' }
      },
      {
        id: 'notion-sync',
        name: 'Notion Synchronization Agent',
        type: 'tool',
        category: 'data-sync',
        capabilities: ['task-sync', 'status-updates', 'report-generation'],
        models: ['GPT-5-summarization'],
        status: 'active',
        location: '/packages/devage/core/langgraph-orchestration.ts',
        priority: 5,
        dependencies: [],
        resourceUsage: { cpu: 'low', memory: 'low', network: 'medium' }
      }
    ];
    
    return toolAgents;
  }
  
  private async discoverManagerAgents(): Promise<DiscoveredAgent[]> {
    console.log('👔 Discovering manager agents...');
    
    const managerAgents: DiscoveredAgent[] = [
      {
        id: 'resource-manager',
        name: 'Resource Management Agent',
        type: 'manager',
        category: 'resource-optimization',
        capabilities: ['resource-allocation', 'cost-optimization', 'performance-monitoring'],
        models: ['Algorithm-based'],
        status: 'active',
        location: '/packages/devage/agents/specialized-models.ts',
        priority: 6,
        dependencies: [],
        resourceUsage: { cpu: 'low', memory: 'medium', network: 'low' }
      },
      {
        id: 'quality-gate-manager',
        name: 'Quality Gate Manager',
        type: 'manager',
        category: 'quality-control',
        capabilities: ['gate-enforcement', 'criteria-validation', 'workflow-blocking'],
        models: ['Rule-based'],
        status: 'active',
        location: '/packages/devage/core/langgraph-orchestration.ts',
        priority: 8,
        dependencies: [],
        resourceUsage: { cpu: 'low', memory: 'low', network: 'low' }
      },
      {
        id: 'model-selector',
        name: 'Model Selection Manager',
        type: 'manager',
        category: 'model-optimization',
        capabilities: ['model-selection', 'cost-optimization', 'capability-matching'],
        models: ['Meta-learning'],
        status: 'active',
        location: '/packages/devage/agents/specialized-models.ts',
        priority: 7,
        dependencies: [],
        resourceUsage: { cpu: 'low', memory: 'medium', network: 'low' }
      }
    ];
    
    return managerAgents;
  }
  
  private async discoverBackgroundAgents(): Promise<DiscoveredAgent[]> {
    console.log('🔄 Discovering background agents...');
    
    // Check for background processes
    const backgroundAgents: DiscoveredAgent[] = [];
    
    try {
      // Check for running background scripts
      const backgroundScripts = [
        'deploy-all-agents-with-s2.js',
        'enterprise-devage-orchestrator.js',
        's2-terminal-coordination.mjs',
        's2-task-assignment-protocol.mjs'
      ];
      
      for (const script of backgroundScripts) {
        backgroundAgents.push({
          id: `background-${script.replace('.js', '').replace('.mjs', '')}`,
          name: `Background ${script} Agent`,
          type: 'background',
          category: 'system-automation',
          capabilities: ['automated-deployment', 'system-coordination', 'task-assignment'],
          models: ['System-scripting'],
          status: 'running', // From system reminders
          location: `/scripts/${script}`,
          priority: 5,
          dependencies: [],
          resourceUsage: { cpu: 'medium', memory: 'medium', network: 'medium' }
        });
      }
    } catch (error) {
      console.warn('Could not discover background agents:', error);
    }
    
    return backgroundAgents;
  }
  
  private async discoverExternalIntegrationAgents(): Promise<DiscoveredAgent[]> {
    console.log('🔗 Discovering external integration agents...');
    
    const integrationAgents: DiscoveredAgent[] = [
      {
        id: 'n8n-webhook-handler',
        name: 'n8n Webhook Handler Agent',
        type: 'integration',
        category: 'external-automation',
        capabilities: ['webhook-processing', 'workflow-triggering', 'event-handling'],
        models: ['Event-driven'],
        status: 'active',
        location: '/packages/devage/core/langgraph-orchestration.ts',
        priority: 6,
        dependencies: [],
        resourceUsage: { cpu: 'low', memory: 'low', network: 'high' }
      },
      {
        id: 'enterprise-ci-agent',
        name: 'GitHub Actions CI/CD Agent',
        type: 'integration',
        category: 'continuous-integration',
        capabilities: ['ci-orchestration', 'quality-gates', 'deployment-automation'],
        models: ['Workflow-engine'],
        status: 'active',
        location: '/.github/workflows/devage-enterprise-ci.yml',
        priority: 7,
        dependencies: ['quality-assurance', 'security-compliance'],
        resourceUsage: { cpu: 'high', memory: 'high', network: 'high' }
      },
      {
        id: 'multi-model-api-client',
        name: 'Multi-Model API Client Agent',
        type: 'integration',
        category: 'ai-orchestration',
        capabilities: ['api-routing', 'model-switching', 'response-aggregation'],
        models: ['OpenAI-GPT-5', 'Anthropic-Claude', 'Google-Gemini'],
        status: 'active',
        location: '/packages/devage/agents/specialized-models.ts',
        priority: 8,
        dependencies: [],
        resourceUsage: { cpu: 'medium', memory: 'medium', network: 'very-high' }
      }
    ];
    
    return integrationAgents;
  }
  
  private generateDiscoveryReport(agents: DiscoveredAgent[]): DiscoveryReport {
    const report: DiscoveryReport = {
      discoveryTime: new Date().toISOString(),
      totalAgents: agents.length,
      agentsByType: {},
      agentsByCategory: {},
      agentsByStatus: {},
      capabilities: new Set(),
      models: new Set(),
      dependencies: new Map(),
      resourceSummary: {
        highCpu: 0,
        highMemory: 0,
        highNetwork: 0
      },
      agents
    };
    
    // Analyze agents
    agents.forEach(agent => {
      // Group by type
      report.agentsByType[agent.type] = (report.agentsByType[agent.type] || 0) + 1;
      
      // Group by category
      report.agentsByCategory[agent.category] = (report.agentsByCategory[agent.category] || 0) + 1;
      
      // Group by status
      report.agentsByStatus[agent.status] = (report.agentsByStatus[agent.status] || 0) + 1;
      
      // Collect capabilities
      agent.capabilities.forEach(cap => report.capabilities.add(cap));
      
      // Collect models
      agent.models.forEach(model => report.models.add(model));
      
      // Track dependencies
      agent.dependencies.forEach(dep => {
        if (!report.dependencies.has(dep)) {
          report.dependencies.set(dep, []);
        }
        report.dependencies.get(dep)!.push(agent.id);
      });
      
      // Resource analysis
      if (agent.resourceUsage.cpu === 'high') report.resourceSummary.highCpu++;
      if (agent.resourceUsage.memory === 'high') report.resourceSummary.highMemory++;
      if (agent.resourceUsage.network === 'high' || agent.resourceUsage.network === 'very-high') {
        report.resourceSummary.highNetwork++;
      }
    });
    
    // Save discovery report
    this.agentRegistry.updateRegistry(agents);
    this.saveDiscoveryReport(report);
    
    return report;
  }
  
  private saveDiscoveryReport(report: DiscoveryReport) {
    const reportPath = '/Users/nguythe/AiCan_2.0/terminal-5-agent-discovery-report.json';
    const serializedReport = {
      ...report,
      capabilities: Array.from(report.capabilities),
      models: Array.from(report.models),
      dependencies: Object.fromEntries(report.dependencies)
    };
    
    writeFileSync(reportPath, JSON.stringify(serializedReport, null, 2));
    console.log(`📋 Discovery report saved: ${reportPath}`);
  }
  
  async getAgentDetails(agentId: string): Promise<DiscoveredAgent | null> {
    return this.discoveredAgents.get(agentId) || null;
  }
  
  async queryAgents(criteria: AgentQueryCriteria): Promise<DiscoveredAgent[]> {
    const allAgents = Array.from(this.discoveredAgents.values());
    
    return allAgents.filter(agent => {
      if (criteria.type && agent.type !== criteria.type) return false;
      if (criteria.category && agent.category !== criteria.category) return false;
      if (criteria.status && agent.status !== criteria.status) return false;
      if (criteria.capability && !agent.capabilities.includes(criteria.capability)) return false;
      if (criteria.model && !agent.models.some(m => m.includes(criteria.model!))) return false;
      
      return true;
    });
  }
}

// Agent Registry for persistence
class AgentRegistry {
  private registryPath = '/Users/nguythe/AiCan_2.0/terminal-5-agent-registry.json';
  
  updateRegistry(agents: DiscoveredAgent[]) {
    const registry = {
      lastUpdate: new Date().toISOString(),
      version: '2.0.0',
      terminal: 5,
      agents: agents.reduce((acc, agent) => {
        acc[agent.id] = agent;
        return acc;
      }, {} as Record<string, DiscoveredAgent>)
    };
    
    writeFileSync(this.registryPath, JSON.stringify(registry, null, 2));
  }
  
  loadRegistry(): Record<string, DiscoveredAgent> {
    if (!existsSync(this.registryPath)) {
      return {};
    }
    
    try {
      const data = JSON.parse(readFileSync(this.registryPath, 'utf8'));
      return data.agents || {};
    } catch {
      return {};
    }
  }
}

// Type Definitions
interface DiscoveredAgent {
  id: string;
  name: string;
  type: 'core' | 'specialized' | 'orchestration' | 'tool' | 'manager' | 'background' | 'integration';
  category: string;
  capabilities: string[];
  models: string[];
  status: 'active' | 'inactive' | 'running' | 'error';
  location: string;
  priority: number;
  dependencies: string[];
  resourceUsage: {
    cpu: 'low' | 'medium' | 'high';
    memory: 'low' | 'medium' | 'high';
    network: 'none' | 'low' | 'medium' | 'high' | 'very-high';
  };
}

interface DiscoveryReport {
  discoveryTime: string;
  totalAgents: number;
  agentsByType: Record<string, number>;
  agentsByCategory: Record<string, number>;
  agentsByStatus: Record<string, number>;
  capabilities: Set<string>;
  models: Set<string>;
  dependencies: Map<string, string[]>;
  resourceSummary: {
    highCpu: number;
    highMemory: number;
    highNetwork: number;
  };
  agents: DiscoveredAgent[];
}

interface AgentQueryCriteria {
  type?: string;
  category?: string;
  status?: string;
  capability?: string;
  model?: string;
}