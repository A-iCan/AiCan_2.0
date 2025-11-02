export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server';

// SOLID: Single Responsibility - Sprint management interface
interface ISprint {
  id: string;
  projectId: string;
  status: 'not_started' | 'running' | 'paused' | 'completed';
  startTime?: string;
  endTime?: string;
  duration: number;
}

interface ISprintManager {
  startSprint(projectId: string): Promise<ISprint>;
  pauseSprint(sprintId: string): Promise<ISprint>;
  resumeSprint(sprintId: string): Promise<ISprint>;
  stopSprint(sprintId: string): Promise<ISprint>;
}

class SprintManager implements ISprintManager {
  private sprints: Map<string, ISprint> = new Map();

  async startSprint(projectId: string): Promise<ISprint> {
    const sprint: ISprint = {
      id: Math.random().toString(36).substr(2, 9),
      projectId,
      status: 'running',
      startTime: new Date().toISOString(),
      duration: 24 * 60 * 60 // 24 hours in seconds
    };
    
    this.sprints.set(sprint.id, sprint);
    return sprint;
  }

  async pauseSprint(sprintId: string): Promise<ISprint> {
    const sprint = this.sprints.get(sprintId);
    if (!sprint) throw new Error('Sprint not found');
    
    sprint.status = 'paused';
    return sprint;
  }

  async resumeSprint(sprintId: string): Promise<ISprint> {
    const sprint = this.sprints.get(sprintId);
    if (!sprint) throw new Error('Sprint not found');
    
    sprint.status = 'running';
    return sprint;
  }

  async stopSprint(sprintId: string): Promise<ISprint> {
    const sprint = this.sprints.get(sprintId);
    if (!sprint) throw new Error('Sprint not found');
    
    sprint.status = 'completed';
    sprint.endTime = new Date().toISOString();
    return sprint;
  }
}

const sprintManager = new SprintManager();

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    
    if (!body.projectId) {
      return NextResponse.json(
        { error: 'Project ID is required' },
        { status: 400 }
      );
    }
    
    const sprint = await sprintManager.startSprint(body.projectId);
    
    return NextResponse.json({
      sprint,
      message: '24-hour sprint started successfully'
    }, { status: 201 });
  } catch (error) {
    console.error('Error starting sprint:', error);
    return NextResponse.json(
      { error: 'Failed to start sprint' },
      { status: 500 }
    );
  }
}