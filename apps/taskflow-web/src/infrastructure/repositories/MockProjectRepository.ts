import { Project, CreateProjectRequest, UpdateProjectRequest, ProjectStatus } from '../../domain/models/Project';
import { ProjectRepository } from '../../domain/interfaces/ProjectRepository';

export class MockProjectRepository implements ProjectRepository {
  private projects: Project[] = [
    {
      id: 'proj1',
      name: 'TaskFlow Development',
      description: 'Development of the TaskFlow project management application',
      ownerId: 'user1',
      status: ProjectStatus.ACTIVE,
      createdAt: new Date('2024-01-01'),
      updatedAt: new Date('2024-01-02'),
      startDate: new Date('2024-01-01'),
      endDate: new Date('2024-03-01'),
      memberIds: ['user1', 'user2', 'user3']
    }
  ];

  async findById(id: string): Promise<Project | null> {
    return this.projects.find(project => project.id === id) || null;
  }

  async findAll(): Promise<Project[]> {
    return [...this.projects];
  }

  async findByOwnerId(ownerId: string): Promise<Project[]> {
    return this.projects.filter(project => project.ownerId === ownerId);
  }

  async findByMemberId(memberId: string): Promise<Project[]> {
    return this.projects.filter(project => project.memberIds.includes(memberId));
  }

  async findByStatus(status: ProjectStatus): Promise<Project[]> {
    return this.projects.filter(project => project.status === status);
  }

  async create(request: CreateProjectRequest): Promise<Project> {
    const newProject: Project = {
      id: Math.random().toString(36).substr(2, 9),
      name: request.name,
      description: request.description,
      ownerId: request.ownerId,
      status: ProjectStatus.PLANNING,
      createdAt: new Date(),
      updatedAt: new Date(),
      startDate: request.startDate || null,
      endDate: request.endDate || null,
      memberIds: request.memberIds || []
    };

    this.projects.push(newProject);
    return newProject;
  }

  async update(request: UpdateProjectRequest): Promise<Project> {
    const projectIndex = this.projects.findIndex(project => project.id === request.id);
    if (projectIndex === -1) {
      throw new Error(`Project with id ${request.id} not found`);
    }

    const existingProject = this.projects[projectIndex]!;
    const updatedProject: Project = {
      ...existingProject,
      name: request.name ?? existingProject.name,
      description: request.description ?? existingProject.description,
      status: request.status ?? existingProject.status,
      startDate: request.startDate ?? existingProject.startDate,
      endDate: request.endDate ?? existingProject.endDate,
      memberIds: request.memberIds ?? existingProject.memberIds,
      updatedAt: new Date()
    };

    this.projects[projectIndex] = updatedProject;
    return updatedProject;
  }

  async delete(id: string): Promise<void> {
    const projectIndex = this.projects.findIndex(project => project.id === id);
    if (projectIndex === -1) {
      throw new Error(`Project with id ${id} not found`);
    }
    this.projects.splice(projectIndex, 1);
  }

  async addMember(projectId: string, memberId: string): Promise<void> {
    const project = await this.findById(projectId);
    if (!project) {
      throw new Error(`Project with id ${projectId} not found`);
    }

    const updatedProject: Project = {
      ...project,
      memberIds: [...project.memberIds, memberId],
      updatedAt: new Date()
    };

    const projectIndex = this.projects.findIndex(p => p.id === projectId);
    this.projects[projectIndex] = updatedProject;
  }

  async removeMember(projectId: string, memberId: string): Promise<void> {
    const project = await this.findById(projectId);
    if (!project) {
      throw new Error(`Project with id ${projectId} not found`);
    }

    const updatedProject: Project = {
      ...project,
      memberIds: project.memberIds.filter(id => id !== memberId),
      updatedAt: new Date()
    };

    const projectIndex = this.projects.findIndex(p => p.id === projectId);
    this.projects[projectIndex] = updatedProject;
  }
}