export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server';

// SOLID: Open/Closed principle - extend through interfaces
interface IOrchestrator {
  orchestrate(task: ITask): Promise<IOrchestrationResult>;
}

interface ITask {
  id: string;
  type: string;
  payload: any;
  priority: 'low' | 'medium' | 'high' | 'critical';
}

interface IOrchestrationResult {
  taskId: string;
  status: 'queued' | 'processing' | 'completed' | 'failed';
  result?: any;
  error?: string;
  timestamp: string;
}

interface ITaskValidator {
  validate(task: any): boolean;
}

// Single Responsibility: Only handles Tu orchestration
class TuOrchestrator implements IOrchestrator {
  private taskQueue: ITask[] = [];

  async orchestrate(task: ITask): Promise<IOrchestrationResult> {
    // Add to queue based on priority
    this.taskQueue.push(task);
    this.taskQueue.sort((a, b) => {
      const priorities = { critical: 4, high: 3, medium: 2, low: 1 };
      return priorities[b.priority] - priorities[a.priority];
    });

    // Simulate processing
    await new Promise(resolve => setTimeout(resolve, 500));

    return {
      taskId: task.id,
      status: 'processing',
      timestamp: new Date().toISOString()
    };
  }
}

class TaskValidator implements ITaskValidator {
  validate(task: any): boolean {
    return task && 
           task.type && 
           typeof task.type === 'string' &&
           task.payload !== undefined;
  }
}

// Singleton instance for orchestrator
const orchestrator = new TuOrchestrator();

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    
    const validator = new TaskValidator();
    if (!validator.validate(body)) {
      return NextResponse.json(
        { error: 'Invalid task format' },
        { status: 400 }
      );
    }
    
    const task: ITask = {
      id: Math.random().toString(36).substr(2, 9),
      type: body.type,
      payload: body.payload,
      priority: body.priority || 'medium'
    };
    
    const result = await orchestrator.orchestrate(task);
    
    return NextResponse.json({
      message: 'Task queued for Tu orchestration',
      ...result
    });
  } catch (error) {
    console.error('Tu orchestration error:', error);
    return NextResponse.json(
      { error: 'Failed to orchestrate task' },
      { status: 500 }
    );
  }
}

export async function GET(request: NextRequest) {
  try {
    return NextResponse.json({
      status: 'active',
      message: 'Tu orchestrator is running',
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    return NextResponse.json(
      { error: 'Orchestrator unavailable' },
      { status: 500 }
    );
  }
}