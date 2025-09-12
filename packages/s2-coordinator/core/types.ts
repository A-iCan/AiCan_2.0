export interface S2Task {
  id: string;
  type: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  payload: Record<string, any>;
  metadata: {
    project: string;
    group: string;
    createdAt: string;
    timeout: number;
    retries: number;
    maxRetries: number;
  };
  routing: {
    targetAgent?: string;
    capabilities?: string[];
    region?: string;
  };
}

export interface S2Agent {
  id: string;
  pid: number;
  capabilities: string[];
  status: 'active' | 'busy' | 'idle' | 'offline';
  region: string;
  lastHeartbeat: Date;
  currentTasks: string[];
  maxConcurrentTasks: number;
  performance: {
    tasksCompleted: number;
    averageExecutionTime: number;
    successRate: number;
    errorRate: number;
  };
}

export interface TaskResult {
  taskId: string;
  agentId: string;
  success: boolean;
  result?: any;
  error?: string;
  executionTime: number;
  timestamp: string;
  metrics: {
    memoryUsage: number;
    cpuUsage: number;
    networkLatency?: number;
  };
}

export interface S2CoordinatorConfig {
  redis: {
    url: string;
    keyPrefix: string;
    taskChannel: string;
    resultChannel: string;
    heartbeatChannel: string;
  };
  routing: {
    strategy: 'round-robin' | 'least-loaded' | 'capability-based' | 'geographic';
    loadBalancingEnabled: boolean;
    affinityEnabled: boolean;
  };
  monitoring: {
    healthCheckInterval: number;
    metricsRetention: number;
    alertingEnabled: boolean;
  };
  security: {
    signingKey: string;
    encryptionEnabled: boolean;
    rateLimitEnabled: boolean;
  };
}

export interface SystemMetrics {
  totalAgents: number;
  activeAgents: number;
  queuedTasks: number;
  completedTasks: number;
  failedTasks: number;
  averageQueueTime: number;
  averageExecutionTime: number;
  systemThroughput: number;
  errorRate: number;
  uptime: number;
}