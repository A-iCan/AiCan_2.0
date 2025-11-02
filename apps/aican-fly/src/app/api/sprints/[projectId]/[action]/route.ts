export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server';

type SprintAction = 'start' | 'pause' | 'resume' | 'stop';

interface ISprintController {
  handleAction(projectId: string, action: SprintAction): Promise<any>;
}

class SprintController implements ISprintController {
  async handleAction(projectId: string, action: SprintAction): Promise<any> {
    switch (action) {
      case 'start':
        return this.startSprint(projectId);
      case 'pause':
        return this.pauseSprint(projectId);
      case 'resume':
        return this.resumeSprint(projectId);
      case 'stop':
        return this.stopSprint(projectId);
      default:
        throw new Error(`Invalid action: ${action}`);
    }
  }

  private async startSprint(projectId: string) {
    return {
      projectId,
      status: 'running',
      startTime: new Date().toISOString(),
      duration: 24 * 60 * 60
    };
  }

  private async pauseSprint(projectId: string) {
    return {
      projectId,
      status: 'paused',
      pausedAt: new Date().toISOString()
    };
  }

  private async resumeSprint(projectId: string) {
    return {
      projectId,
      status: 'running',
      resumedAt: new Date().toISOString()
    };
  }

  private async stopSprint(projectId: string) {
    return {
      projectId,
      status: 'completed',
      endTime: new Date().toISOString()
    };
  }
}

export async function POST(
  request: NextRequest,
  { params }: { params: { projectId: string; action: string } }
) {
  try {
    const controller = new SprintController();
    const result = await controller.handleAction(
      params.projectId,
      params.action as SprintAction
    );
    
    return NextResponse.json(result);
  } catch (error) {
    console.error('Sprint action error:', error);
    return NextResponse.json(
      { error: `Failed to ${params.action} sprint` },
      { status: 500 }
    );
  }
}