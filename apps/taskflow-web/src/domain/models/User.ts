export interface User {
  readonly id: string;
  readonly email: string;
  readonly name: string;
  readonly avatar: string | null;
  readonly role: UserRole;
  readonly createdAt: Date;
  readonly updatedAt: Date;
  readonly isActive: boolean;
}

export enum UserRole {
  ADMIN = 'admin',
  PROJECT_MANAGER = 'project_manager',
  DEVELOPER = 'developer',
  VIEWER = 'viewer'
}

export interface CreateUserRequest {
  readonly email: string;
  readonly name: string;
  readonly role: UserRole;
  readonly avatar?: string;
}

export interface UpdateUserRequest {
  readonly id: string;
  readonly name?: string;
  readonly avatar?: string | null;
  readonly role?: UserRole;
  readonly isActive?: boolean;
}