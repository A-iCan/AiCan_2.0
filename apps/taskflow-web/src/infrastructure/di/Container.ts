import { TaskService } from '../../application/services/TaskService';
import { ProjectService } from '../../application/services/ProjectService';
import { TaskRepository } from '../../domain/interfaces/TaskRepository';
import { ProjectRepository } from '../../domain/interfaces/ProjectRepository';
import { UserRepository } from '../../domain/interfaces/UserRepository';
import { MockTaskRepository } from '../repositories/MockTaskRepository';
import { MockProjectRepository } from '../repositories/MockProjectRepository';
import { MockUserRepository } from '../repositories/MockUserRepository';

export interface ServiceContainer {
  taskService: TaskService;
  projectService: ProjectService;
  taskRepository: TaskRepository;
  projectRepository: ProjectRepository;
  userRepository: UserRepository;
}

class DIContainer {
  private static instance: DIContainer;
  private services: ServiceContainer;

  private constructor() {
    const taskRepository = new MockTaskRepository();
    const projectRepository = new MockProjectRepository();
    const userRepository = new MockUserRepository();

    this.services = {
      taskRepository,
      projectRepository,
      userRepository,
      taskService: new TaskService(taskRepository),
      projectService: new ProjectService(projectRepository),
    };
  }

  public static getInstance(): DIContainer {
    if (!DIContainer.instance) {
      DIContainer.instance = new DIContainer();
    }
    return DIContainer.instance;
  }

  public getServices(): ServiceContainer {
    return this.services;
  }

  public getTaskService(): TaskService {
    return this.services.taskService;
  }

  public getProjectService(): ProjectService {
    return this.services.projectService;
  }
}

export const container = DIContainer.getInstance();