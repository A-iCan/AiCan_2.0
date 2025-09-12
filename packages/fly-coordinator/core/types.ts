export interface FlightCoordinatorTask {
  id: string;
  type: 'search' | 'booking' | 'monitoring' | 'analysis';
  payload: Record<string, any>;
  priority: 'low' | 'medium' | 'high' | 'critical';
  createdAt: string;
  retries: number;
}

export interface AgentResult {
  ok: boolean;
  data?: any;
  error?: string;
  metrics?: {
    executionTimeMs: number;
    memoryUsageMB: number;
    cpuUsagePercent: number;
  };
}

export interface CoordinatorConfig {
  redisUrl: string;
  maxConcurrentTasks: number;
  taskTimeout: number;
  healthCheckInterval: number;
  retryAttempts: number;
}

export interface SystemHealth {
  status: 'healthy' | 'degraded' | 'unhealthy';
  uptime: number;
  activeAgents: number;
  tasksProcessed: number;
  errorRate: number;
  avgResponseTime: number;
}