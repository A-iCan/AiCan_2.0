import { Project, CreateProjectRequest, UpdateProjectRequest, ProjectStatus } from '../../domain/models/Project';
import { ProjectRepository } from '../../domain/interfaces/ProjectRepository';

export class ProjectService {
  constructor(private readonly projectRepository: ProjectRepository) {}

  async getProjectById(id: string): Promise<Project | null> {
    return await this.projectRepository.findById(id);
  }

  async getAllProjects(): Promise<Project[]> {
    return await this.projectRepository.findAll();
  }

  async getProjectsByOwner(ownerId: string): Promise<Project[]> {
    return await this.projectRepository.findByOwnerId(ownerId);
  }

  async getProjectsByMember(memberId: string): Promise<Project[]> {
    return await this.projectRepository.findByMemberId(memberId);
  }

  async getProjectsByStatus(status: ProjectStatus): Promise<Project[]> {
    return await this.projectRepository.findByStatus(status);
  }

  async createProject(request: CreateProjectRequest): Promise<Project> {
    this.validateCreateProjectRequest(request);
    return await this.projectRepository.create(request);
  }

  async updateProject(request: UpdateProjectRequest): Promise<Project> {
    this.validateUpdateProjectRequest(request);
    const existingProject = await this.projectRepository.findById(request.id);
    if (!existingProject) {
      throw new Error(`Project with id ${request.id} not found`);
    }
    return await this.projectRepository.update(request);
  }

  async deleteProject(id: string): Promise<void> {
    const existingProject = await this.projectRepository.findById(id);
    if (!existingProject) {
      throw new Error(`Project with id ${id} not found`);
    }
    await this.projectRepository.delete(id);
  }

  async addMemberToProject(projectId: string, memberId: string): Promise<void> {
    const existingProject = await this.projectRepository.findById(projectId);
    if (!existingProject) {
      throw new Error(`Project with id ${projectId} not found`);
    }
    if (existingProject.memberIds.includes(memberId)) {
      throw new Error(`User ${memberId} is already a member of project ${projectId}`);
    }
    await this.projectRepository.addMember(projectId, memberId);
  }

  async removeMemberFromProject(projectId: string, memberId: string): Promise<void> {
    const existingProject = await this.projectRepository.findById(projectId);
    if (!existingProject) {
      throw new Error(`Project with id ${projectId} not found`);
    }
    if (!existingProject.memberIds.includes(memberId)) {
      throw new Error(`User ${memberId} is not a member of project ${projectId}`);
    }
    await this.projectRepository.removeMember(projectId, memberId);
  }

  private validateCreateProjectRequest(request: CreateProjectRequest): void {
    if (!request.name.trim()) {
      throw new Error('Project name is required');
    }
    if (!request.ownerId.trim()) {
      throw new Error('Project owner ID is required');
    }
    if (request.endDate && request.startDate && request.endDate < request.startDate) {
      throw new Error('End date cannot be before start date');
    }
  }

  private validateUpdateProjectRequest(request: UpdateProjectRequest): void {
    if (!request.id.trim()) {
      throw new Error('Project ID is required');
    }
    if (request.name !== undefined && !request.name.trim()) {
      throw new Error('Project name cannot be empty');
    }
    if (request.endDate && request.startDate && request.endDate < request.startDate) {
      throw new Error('End date cannot be before start date');
    }
  }
}