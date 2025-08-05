import { Project, CreateProjectRequest, UpdateProjectRequest, ProjectStatus } from '../models/Project';

export interface ProjectRepository {
  findById(id: string): Promise<Project | null>;
  findAll(): Promise<Project[]>;
  findByOwnerId(ownerId: string): Promise<Project[]>;
  findByMemberId(memberId: string): Promise<Project[]>;
  findByStatus(status: ProjectStatus): Promise<Project[]>;
  create(request: CreateProjectRequest): Promise<Project>;
  update(request: UpdateProjectRequest): Promise<Project>;
  delete(id: string): Promise<void>;
  addMember(projectId: string, memberId: string): Promise<void>;
  removeMember(projectId: string, memberId: string): Promise<void>;
}