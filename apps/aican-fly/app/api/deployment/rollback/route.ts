import { NextResponse } from 'next/server';

export const runtime = 'nodejs';

// Configuration for deployment rollback system
const getDefaultConfig = () => ({
  version: '1.0.0',
  timestamp: new Date().toISOString(),
  environment: (process.env.NODE_ENV as 'development' | 'staging' | 'production') || 'development',
  rollback_enabled: true,
  health_check_url: 'http://localhost:3007/api/health',
  rollback_triggers: {
    error_rate_threshold: 5.0, // 5% error rate triggers rollback
    latency_threshold: 1000, // 1 second P95 latency triggers rollback
    success_rate_threshold: 95.0, // Below 95% success rate triggers rollback
    memory_threshold: 85.0 // Above 85% memory usage triggers rollback
  }
});

// Lazy load rollback manager only when needed
let rollbackManagerPromise: Promise<any> | null = null;

const getRollbackManager = async () => {
  if (!rollbackManagerPromise) {
    rollbackManagerPromise = import('../../../../lib/deployment/rollback-manager').then(module => {
      const { AutomatedRollbackManager } = module;
      const manager = AutomatedRollbackManager.getInstance(getDefaultConfig());
      manager.startMonitoring(30000); // Monitor every 30 seconds
      return manager;
    });
  }
  return rollbackManagerPromise;
};

export async function GET() {
  try {
    const rollbackManager = await getRollbackManager();
    const history = rollbackManager.getRollbackHistory();
    const config = getDefaultConfig();
    
    return NextResponse.json({
      status: 'active',
      configuration: config,
      rollback_history: history,
      monitoring: {
        enabled: true,
        interval_ms: 30000,
        last_check: new Date().toISOString()
      },
      statistics: {
        total_rollbacks: history.length,
        successful_rollbacks: history.filter((r: any) => r.status === 'completed').length,
        failed_rollbacks: history.filter((r: any) => r.status === 'failed').length,
        average_rollback_time: history.length > 0 
          ? Math.round(history.reduce((sum: number, r: any) => sum + (r.duration_ms || 0), 0) / history.length)
          : 0
      }
    });
  } catch (error: any) {
    return NextResponse.json({
      error: error instanceof Error ? error.message : 'Rollback manager initialization failed'
    }, { status: 500 });
  }
}

export async function POST(request: Request) {
  try {
    const rollbackManager = await getRollbackManager();
    const body = await request.json();
    const { action, ...params } = body;

    switch (action) {
      case 'trigger_manual_rollback':
        const rollbackAction = await rollbackManager.triggerManualRollback(
          params.reason || 'Manual rollback requested via API'
        );
        
        return NextResponse.json({
          status: 'success',
          message: 'Manual rollback triggered',
          rollback_action: rollbackAction
        });

      case 'update_config':
        rollbackManager.updateConfig(params.config);
        
        return NextResponse.json({
          status: 'success',
          message: 'Configuration updated',
          new_config: params.config
        });

      case 'start_monitoring':
        rollbackManager.startMonitoring(params.interval_ms || 30000);
        
        return NextResponse.json({
          status: 'success',
          message: 'Monitoring started',
          interval_ms: params.interval_ms || 30000
        });

      case 'stop_monitoring':
        rollbackManager.stopMonitoring();
        
        return NextResponse.json({
          status: 'success',
          message: 'Monitoring stopped'
        });

      default:
        return NextResponse.json({
          error: `Unknown action: ${action}`,
          available_actions: [
            'trigger_manual_rollback',
            'update_config', 
            'start_monitoring',
            'stop_monitoring'
          ]
        }, { status: 400 });
    }
  } catch (error: any) {
    return NextResponse.json({
      error: error instanceof Error ? error.message : 'Rollback operation failed'
    }, { status: 500 });
  }
}