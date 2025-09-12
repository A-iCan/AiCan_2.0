export interface DevAppTask {
  id: string;
  type: 'build' | 'test' | 'deploy' | 'monitor' | 'analyze';
  projectPath: string;
  config: Record<string, any>;
  priority: 'low' | 'medium' | 'high' | 'critical';
  createdAt: string;
  timeout: number;
}

export interface BuildResult {
  success: boolean;
  artifacts: string[];
  buildTime: number;
  warnings: string[];
  errors: string[];
  bundleSize?: number;
}

export interface TestResult {
  success: boolean;
  totalTests: number;
  passedTests: number;
  failedTests: number;
  coverage: number;
  duration: number;
  failureDetails?: string[];
}

export interface DeploymentResult {
  success: boolean;
  environment: string;
  url?: string;
  deploymentId: string;
  duration: number;
  rollbackAvailable: boolean;
}

export interface DevAppAgent {
  id: string;
  pid: number;
  startTime: Date;
  status: 'active' | 'idle' | 'busy' | 'error';
  currentTask?: string;
  totalTasks: number;
  successRate: number;
}

export interface SystemMetrics {
  activeAgents: number;
  queuedTasks: number;
  completedTasks: number;
  errorRate: number;
  avgBuildTime: number;
  avgTestTime: number;
  avgDeployTime: number;
  systemLoad: number;
}