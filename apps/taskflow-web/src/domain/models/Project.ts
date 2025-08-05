export interface Project {
  readonly id: string;
  readonly name: string;
  readonly description: string;
  readonly ownerId: string;
  readonly status: ProjectStatus;
  readonly createdAt: Date;
  readonly updatedAt: Date;
  readonly startDate: Date | null;
  readonly endDate: Date | null;
  readonly memberIds: readonly string[];
}

export enum ProjectStatus {
  PLANNING = 'planning',
  ACTIVE = 'active',
  ON_HOLD = 'on_hold',
  COMPLETED = 'completed',
  ARCHIVED = 'archived'
}

export interface CreateProjectRequest {
  readonly name: string;
  readonly description: string;
  readonly ownerId: string;
  readonly startDate?: Date;
  readonly endDate?: Date;
  readonly memberIds?: readonly string[];
}

export interface UpdateProjectRequest {
  readonly id: string;
  readonly name?: string;
  readonly description?: string;
  readonly status?: ProjectStatus;
  readonly startDate?: Date | null;
  readonly endDate?: Date | null;
  readonly memberIds?: readonly string[];
}