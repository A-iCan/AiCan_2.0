import { Task, AgentResult } from './types.js';

export type AgentType = 
  | 'testing' 
  | 'security' 
  | 'performance' 
  | 'monitoring' 
  | 'design' 
  | 'code' 
  | 'deployment'
  | 'orchestration';

export type AgentCapability = {
  name: string;
  type: AgentType;
  description: string;
  dependencies: AgentType[];
  concurrent: boolean;
  priority: number; // 1-10, higher = more important
};

export type CoordinationPlan = {
  phases: AgentPhase[];
  totalEstimatedTime: number;
  parallelizable: boolean;
};

export type AgentPhase = {
  name: string;
  agents: AgentType[];
  parallel: boolean;
  optional: boolean;
  estimatedTimeMs: number;
};

export class DevAgeCoordinator {
  private capabilities: Map<AgentType, AgentCapability> = new Map();
  
  constructor() {
    this.initializeCapabilities();
  }
  
  private initializeCapabilities(): void {
    const capabilities: AgentCapability[] = [
      {
        name: 'Design Agent',
        type: 'design',
        description: 'System architecture and component design',
        dependencies: [],
        concurrent: false,
        priority: 9
      },
      {
        name: 'Code Agent',
        type: 'code',
        description: 'Code generation and implementation',
        dependencies: ['design'],
        concurrent: false,
        priority: 8
      },
      {
        name: 'Testing Agent',
        type: 'testing',
        description: 'Comprehensive testing with real command execution',
        dependencies: ['code'],
        concurrent: true,
        priority: 7
      },
      {
        name: 'Security Agent',
        type: 'security',
        description: 'Security analysis and vulnerability scanning',
        dependencies: ['code'],
        concurrent: true,
        priority: 8
      },
      {
        name: 'Performance Agent',
        type: 'performance',
        description: 'Performance analysis and optimization',
        dependencies: ['code'],
        concurrent: true,
        priority: 6
      },
      {
        name: 'Deployment Agent',
        type: 'deployment',
        description: 'Production deployment coordination',
        dependencies: ['testing', 'security'],
        concurrent: false,
        priority: 7
      },
      {
        name: 'Monitoring Agent',
        type: 'monitoring',
        description: 'Health monitoring and observability',
        dependencies: ['deployment'],
        concurrent: false,
        priority: 6
      },
      {
        name: 'Tu Orchestrator',
        type: 'orchestration',
        description: 'Complete workflow orchestration',
        dependencies: ['design', 'code', 'testing', 'security', 'performance', 'deployment', 'monitoring'],
        concurrent: false,
        priority: 10
      }
    ];
    
    capabilities.forEach(cap => {
      this.capabilities.set(cap.type, cap);
    });
  }
  
  public createCoordinationPlan(requiredAgents: AgentType[]): CoordinationPlan {
    // Create topological sort based on dependencies
    const plan = this.topologicalSort(requiredAgents);
    
    const phases: AgentPhase[] = [];
    let currentPhase: AgentType[] = [];
    let canRunInParallel = true;
    
    for (const agent of plan) {
      const capability = this.capabilities.get(agent)!;
      
      // Check if agent can run concurrently with current phase
      const canRunConcurrent = capability.concurrent && 
        currentPhase.every(phaseAgent => {
          const phaseCapability = this.capabilities.get(phaseAgent)!;
          return phaseCapability.concurrent;
        });
      
      if (canRunConcurrent && currentPhase.length > 0) {
        // Add to current phase
        currentPhase.push(agent);
      } else {
        // Start new phase
        if (currentPhase.length > 0) {
          phases.push({
            name: `Phase ${phases.length + 1}`,
            agents: [...currentPhase],
            parallel: currentPhase.length > 1,
            optional: false,
            estimatedTimeMs: this.estimatePhaseTime(currentPhase)
          });
        }
        currentPhase = [agent];
        canRunInParallel = capability.concurrent;
      }
    }
    
    // Add final phase
    if (currentPhase.length > 0) {
      phases.push({
        name: `Phase ${phases.length + 1}`,
        agents: [...currentPhase],
        parallel: currentPhase.length > 1,
        optional: false,
        estimatedTimeMs: this.estimatePhaseTime(currentPhase)
      });
    }
    
    const totalEstimatedTime = phases.reduce((total, phase) => total + phase.estimatedTimeMs, 0);
    
    return {
      phases,
      totalEstimatedTime,
      parallelizable: phases.some(p => p.parallel)
    };
  }
  
  private topologicalSort(agents: AgentType[]): AgentType[] {
    const visited = new Set<AgentType>();
    const visiting = new Set<AgentType>();
    const result: AgentType[] = [];
    
    const visit = (agent: AgentType): void => {
      if (visiting.has(agent)) {
        throw new Error(`Circular dependency detected involving ${agent}`);
      }
      
      if (!visited.has(agent)) {
        visiting.add(agent);
        
        const capability = this.capabilities.get(agent);
        if (capability) {
          // Visit dependencies first
          capability.dependencies.forEach(dep => {
            if (agents.includes(dep)) {
              visit(dep);
            }
          });
        }
        
        visiting.delete(agent);
        visited.add(agent);
        result.push(agent);
      }
    };
    
    // Sort agents by priority (higher priority first)
    const sortedAgents = [...agents].sort((a, b) => {
      const aPrio = this.capabilities.get(a)?.priority || 0;
      const bPrio = this.capabilities.get(b)?.priority || 0;
      return bPrio - aPrio;
    });
    
    sortedAgents.forEach(agent => visit(agent));
    
    return result;
  }
  
  private estimatePhaseTime(agents: AgentType[]): number {
    // Base time estimates for each agent type (in milliseconds)
    const timeEstimates: Record<AgentType, number> = {
      design: 2000,
      code: 3000,
      testing: 15000, // Longer due to real command execution
      security: 10000,
      performance: 8000,
      deployment: 5000,
      monitoring: 4000,
      orchestration: 1000
    };
    
    if (agents.length === 1) {
      return timeEstimates[agents[0]] || 5000;
    }
    
    // For parallel agents, take the longest running time
    return Math.max(...agents.map(agent => timeEstimates[agent] || 5000));
  }
  
  public validateCoordination(plan: CoordinationPlan): { valid: boolean; issues: string[] } {
    const issues: string[] = [];
    
    // Check for proper dependency order
    const processedAgents = new Set<AgentType>();
    
    for (const phase of plan.phases) {
      for (const agent of phase.agents) {
        const capability = this.capabilities.get(agent);
        if (capability) {
          // Check if all dependencies have been processed
          for (const dependency of capability.dependencies) {
            if (!processedAgents.has(dependency)) {
              issues.push(`Agent ${agent} requires ${dependency} but it hasn't been processed yet`);
            }
          }
        }
        processedAgents.add(agent);
      }
    }
    
    // Check for reasonable phase sizes
    for (const phase of plan.phases) {
      if (phase.parallel && phase.agents.length > 4) {
        issues.push(`Phase ${phase.name} has too many parallel agents (${phase.agents.length}), consider splitting`);
      }
      
      if (phase.estimatedTimeMs > 60000) { // 1 minute
        issues.push(`Phase ${phase.name} estimated time is very long (${phase.estimatedTimeMs}ms)`);
      }
    }
    
    return {
      valid: issues.length === 0,
      issues
    };
  }
  
  public getCapability(agent: AgentType): AgentCapability | undefined {
    return this.capabilities.get(agent);
  }
  
  public getAllCapabilities(): AgentCapability[] {
    return Array.from(this.capabilities.values());
  }
}