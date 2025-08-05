export interface WorkflowConfiguration {
  id: string;
  name: string;
  type: 'kanban' | 'scrum' | 'gtd' | 'scrumban' | 'custom';
  stages: WorkflowStage[];
  automationRules: AutomationRule[];
  wipLimits?: Record<string, number>;
  cycleTimeTargets?: Record<string, number>;
}

export interface WorkflowStage {
  id: string;
  name: string;
  order: number;
  color: string;
  allowedTransitions: string[];
  automationTriggers?: AutomationTrigger[];
}

export interface AutomationRule {
  id: string;
  name: string;
  trigger: 'status_change' | 'due_date' | 'assignee_change' | 'time_based' | 'dependency_complete';
  conditions: Condition[];
  actions: Action[];
  enabled: boolean;
}

export interface AutomationTrigger {
  event: string;
  handler: string;
}

export interface Condition {
  field: string;
  operator: 'equals' | 'not_equals' | 'contains' | 'greater_than' | 'less_than' | 'in' | 'not_in';
  value: any;
}

export interface Action {
  type: 'notify' | 'assign' | 'move_status' | 'create_subtask' | 'update_field' | 'send_email' | 'webhook';
  parameters: Record<string, any>;
}

export interface TaskDependency {
  id: string;
  predecessorId: string;
  successorId: string;
  type: 'finish_to_start' | 'start_to_start' | 'finish_to_finish' | 'start_to_finish';
  lagTime?: number; // in hours
}

export interface CriticalPathResult {
  criticalTasks: string[];
  projectDuration: number;
  bottlenecks: Bottleneck[];
  slack: Record<string, number>;
}

export interface Bottleneck {
  taskId: string;
  impact: number;
  recommendations: string[];
}