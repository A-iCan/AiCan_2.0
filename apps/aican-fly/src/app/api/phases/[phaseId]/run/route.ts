export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server';

// SOLID: Interface segregation for phase operations
interface IPhase {
  id: string;
  name: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
}

interface IPhaseRunner {
  run(phaseId: string): Promise<IPhase>;
}

class PhaseRunner implements IPhaseRunner {
  private phases: Map<string, IPhase> = new Map([
    ['capture', { id: 'capture', name: 'Capture', status: 'pending', progress: 0 }],
    ['enrich', { id: 'enrich', name: 'Enrich', status: 'pending', progress: 0 }],
    ['research', { id: 'research', name: 'Research', status: 'pending', progress: 0 }],
    ['build', { id: 'build', name: 'Build', status: 'pending', progress: 0 }],
    ['deploy', { id: 'deploy', name: 'Deploy', status: 'pending', progress: 0 }]
  ]);

  async run(phaseId: string): Promise<IPhase> {
    const phase = this.phases.get(phaseId);
    if (!phase) {
      throw new Error(`Phase ${phaseId} not found`);
    }

    phase.status = 'running';
    phase.progress = 50;
    
    // Simulate phase completion after delay
    setTimeout(() => {
      phase.status = 'completed';
      phase.progress = 100;
    }, 5000);

    return phase;
  }
}

export async function POST(
  request: NextRequest,
  { params }: { params: { phaseId: string } }
) {
  try {
    const runner = new PhaseRunner();
    const phase = await runner.run(params.phaseId);
    
    return NextResponse.json({
      phase,
      message: `Phase ${params.phaseId} started`
    });
  } catch (error) {
    console.error('Phase run error:', error);
    return NextResponse.json(
      { error: 'Failed to run phase' },
      { status: 500 }
    );
  }
}