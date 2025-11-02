export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server';

// SOLID Principles: Interface-based metrics calculation
interface IMetric {
  value: number;
  unit: string;
  trend?: 'up' | 'down' | 'stable';
}

interface IMetricsCalculator {
  calculate(projectId: string): Promise<Record<string, IMetric>>;
}

class ProjectMetricsCalculator implements IMetricsCalculator {
  async calculate(projectId: string): Promise<Record<string, IMetric>> {
    // Simulated metrics calculation
    return {
      productivity: { 
        value: Math.floor(Math.random() * 40) + 60, 
        unit: '%',
        trend: 'up'
      },
      codeVelocity: { 
        value: Math.floor(Math.random() * 500) + 500, 
        unit: 'lines/hour',
        trend: 'stable'
      },
      testCoverage: { 
        value: Math.floor(Math.random() * 20) + 70, 
        unit: '%',
        trend: 'up'
      },
      activeAgents: { 
        value: Math.floor(Math.random() * 5) + 3, 
        unit: 'agents',
        trend: 'stable'
      }
    };
  }
}

export async function GET(
  request: NextRequest,
  { params }: { params: { projectId: string } }
) {
  try {
    const calculator = new ProjectMetricsCalculator();
    const metrics = await calculator.calculate(params.projectId);
    
    return NextResponse.json({
      projectId: params.projectId,
      metrics,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    console.error('Error fetching metrics:', error);
    return NextResponse.json(
      { error: 'Failed to fetch metrics' },
      { status: 500 }
    );
  }
}