export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server';
import { promises as fs } from 'fs';
import path from 'path';

// SOLID Principles Applied:
// Single Responsibility: Each interface and class has one reason to change
// Open/Closed: Extensible through interfaces, closed for modification
// Liskov Substitution: IProjectRepository implementations are interchangeable
// Interface Segregation: Specific interfaces for specific needs
// Dependency Inversion: Depend on abstractions (interfaces) not concretions

// Interface Segregation Principle - specific interfaces
interface IProject {
  id: string;
  name: string;
  description: string;
  status: 'active' | 'completed' | 'paused';
  createdAt: string;
  updatedAt: string;
  metrics?: {
    productivity: number;
    codeVelocity: number;
    testCoverage: number;
    activeAgents: number;
  };
}

interface IProjectRepository {
  findAll(): Promise<IProject[]>;
  findById(id: string): Promise<IProject | null>;
  create(project: Omit<IProject, 'id' | 'createdAt' | 'updatedAt'>): Promise<IProject>;
  update(id: string, project: Partial<IProject>): Promise<IProject | null>;
  delete(id: string): Promise<boolean>;
}

interface IProjectValidator {
  validate(data: any): { isValid: boolean; errors?: string[] };
}

// Single Responsibility: Only handles file-based storage
class FileProjectRepository implements IProjectRepository {
  private dataPath: string;

  constructor() {
    this.dataPath = path.join(process.cwd(), 'data', 'projects.json');
  }

  private async ensureDataFile(): Promise<void> {
    try {
      await fs.access(this.dataPath);
    } catch {
      const dir = path.dirname(this.dataPath);
      await fs.mkdir(dir, { recursive: true });
      await fs.writeFile(this.dataPath, JSON.stringify([]), 'utf-8');
    }
  }

  async findAll(): Promise<IProject[]> {
    await this.ensureDataFile();
    const data = await fs.readFile(this.dataPath, 'utf-8');
    return JSON.parse(data);
  }

  async findById(id: string): Promise<IProject | null> {
    const projects = await this.findAll();
    return projects.find(p => p.id === id) || null;
  }

  async create(project: Omit<IProject, 'id' | 'createdAt' | 'updatedAt'>): Promise<IProject> {
    const projects = await this.findAll();
    const newProject: IProject = {
      ...project,
      id: Math.random().toString(36).substr(2, 9),
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString()
    };
    projects.push(newProject);
    await this.saveProjects(projects);
    return newProject;
  }

  async update(id: string, updates: Partial<IProject>): Promise<IProject | null> {
    const projects = await this.findAll();
    const index = projects.findIndex(p => p.id === id);
    if (index === -1) return null;
    
    projects[index] = {
      ...projects[index],
      ...updates,
      id: projects[index].id,
      createdAt: projects[index].createdAt,
      updatedAt: new Date().toISOString()
    };
    await this.saveProjects(projects);
    return projects[index];
  }

  async delete(id: string): Promise<boolean> {
    const projects = await this.findAll();
    const filtered = projects.filter(p => p.id !== id);
    if (filtered.length === projects.length) return false;
    await this.saveProjects(filtered);
    return true;
  }

  private async saveProjects(projects: IProject[]): Promise<void> {
    await this.ensureDataFile();
    await fs.writeFile(this.dataPath, JSON.stringify(projects, null, 2), 'utf-8');
  }
}

// Single Responsibility: Only validates project data
class ProjectValidator implements IProjectValidator {
  validate(data: any): { isValid: boolean; errors?: string[] } {
    const errors: string[] = [];
    
    if (!data.name || typeof data.name !== 'string') {
      errors.push('Name is required and must be a string');
    }
    
    if (!data.description || typeof data.description !== 'string') {
      errors.push('Description is required and must be a string');
    }
    
    if (data.status && !['active', 'completed', 'paused'].includes(data.status)) {
      errors.push('Invalid status value');
    }
    
    return {
      isValid: errors.length === 0,
      errors: errors.length > 0 ? errors : undefined
    };
  }
}

// Factory Pattern - Open/Closed Principle
class ProjectServiceFactory {
  static createRepository(): IProjectRepository {
    return new FileProjectRepository();
  }
  
  static createValidator(): IProjectValidator {
    return new ProjectValidator();
  }
}

// GET handler
export async function GET(request: NextRequest) {
  try {
    const repository = ProjectServiceFactory.createRepository();
    const projects = await repository.findAll();
    
    return NextResponse.json({
      projects,
      count: projects.length,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    console.error('Error fetching projects:', error);
    return NextResponse.json(
      { error: 'Failed to fetch projects' },
      { status: 500 }
    );
  }
}

// POST handler
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    
    const validator = ProjectServiceFactory.createValidator();
    const validation = validator.validate(body);
    
    if (!validation.isValid) {
      return NextResponse.json(
        { error: 'Invalid project data', errors: validation.errors },
        { status: 400 }
      );
    }
    
    const repository = ProjectServiceFactory.createRepository();
    const project = await repository.create({
      name: body.name,
      description: body.description,
      status: body.status || 'active'
    });
    
    return NextResponse.json(project, { status: 201 });
  } catch (error) {
    console.error('Error creating project:', error);
    return NextResponse.json(
      { error: 'Failed to create project' },
      { status: 500 }
    );
  }
}