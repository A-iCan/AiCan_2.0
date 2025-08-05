export interface TaskMetrics {
  completedTasks: number;
  totalTasks: number;
  averageCompletionTime: number; // in hours
  onTimeDeliveryRate: number; // percentage
  velocityTrend: TrendData[];
  tasksByStatus: Record<string, number>;
  tasksByPriority: Record<string, number>;
}

export interface TrendData {
  date: Date;
  value: number;
  label?: string;
}

export interface ProductivityReport {
  userId: string;
  period: DateRange;
  tasksCompleted: number;
  averageCompletionTime: number;
  productivityScore: number;
  productivityTrend: TrendData[];
  burndownChart: ChartData;
  velocityChart: ChartData;
  bottlenecks: Bottleneck[];
  recommendations: Recommendation[];
}

export interface TeamInsights {
  teamId: string;
  workloadDistribution: WorkloadData[];
  collaborationMetrics: CollaborationMetrics;
  skillGaps: SkillGap[];
  predictedDelivery: DeliveryPrediction;
  teamHealth: TeamHealthScore;
}

export interface WorkloadData {
  userId: string;
  userName: string;
  assignedTasks: number;
  completedTasks: number;
  workloadScore: number; // 0-100
  capacity: number; // hours per week
}

export interface CollaborationMetrics {
  averageResponseTime: number;
  collaborationIndex: number;
  communicationFrequency: number;
  knowledgeSharing: number;
}

export interface SkillGap {
  skill: string;
  required: number;
  current: number;
  gap: number;
  recommendations: string[];
}

export interface DeliveryPrediction {
  projectId: string;
  predictedCompletionDate: Date;
  confidence: number;
  risks: Risk[];
  criticalPath: string[];
}

export interface Risk {
  id: string;
  type: 'resource' | 'dependency' | 'scope' | 'timeline';
  severity: 'low' | 'medium' | 'high' | 'critical';
  description: string;
  mitigation: string;
  probability: number;
}

export interface TeamHealthScore {
  overall: number;
  dimensions: {
    velocity: number;
    quality: number;
    morale: number;
    collaboration: number;
    efficiency: number;
  };
  trend: 'improving' | 'stable' | 'declining';
}

export interface ChartData {
  labels: string[];
  datasets: Dataset[];
}

export interface Dataset {
  label: string;
  data: number[];
  color?: string;
  type?: 'line' | 'bar' | 'area';
}

export interface Recommendation {
  id: string;
  type: 'optimization' | 'warning' | 'insight';
  title: string;
  description: string;
  impact: 'low' | 'medium' | 'high';
  actionItems: string[];
}

export interface DateRange {
  start: Date;
  end: Date;
}

export interface Bottleneck {
  taskId: string;
  taskTitle: string;
  impact: number;
  duration: number;
  recommendations: string[];
}