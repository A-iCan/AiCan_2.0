import { NextResponse } from 'next/server'
import { goldenSignals } from '../../../../src/lib/golden-signals'
import { rollbackSystem } from '../../../../src/lib/rollback-system'

// Enforce Node.js runtime for monitoring operations
export const runtime = 'nodejs'

/**
 * GET /api/monitoring/golden-signals
 * Returns current Golden Signals metrics and system health
 */
export async function GET() {
  try {
    const snapshot = goldenSignals.getGoldenSignalsSnapshot()
    const rollbackStatus = rollbackSystem.getStatus()
    const thresholds = goldenSignals.getThresholds()

    return NextResponse.json({
      status: 'success',
      timestamp: new Date().toISOString(),
      golden_signals: snapshot,
      rollback_system: rollbackStatus,
      thresholds,
      alerts: {
        active: snapshot.alertsTriggered.length > 0,
        count: snapshot.alertsTriggered.length,
        messages: snapshot.alertsTriggered
      },
      health_summary: {
        overall: snapshot.overallHealth,
        latency_ok: snapshot.latency.p95 <= thresholds.p95Latency,
        error_rate_ok: snapshot.errors.errorRate <= thresholds.errorRate,
        cpu_ok: snapshot.saturation.cpuUsage <= thresholds.cpuUsage,
        memory_ok: snapshot.saturation.memoryUsage <= thresholds.memoryUsage
      }
    }, {
      status: 200,
      headers: {
        'Content-Type': 'application/json',
        'X-Content-Type-Options': 'nosniff',
        'X-Health': snapshot.overallHealth,
        'X-Alert-Count': snapshot.alertsTriggered.length.toString(),
        'Cache-Control': 'no-store, must-revalidate'
      }
    })

  } catch (error) {
    return NextResponse.json({
      status: 'error',
      error: {
        message: 'Failed to retrieve Golden Signals metrics',
        details: error instanceof Error ? error.message : 'Unknown error'
      }
    }, { status: 500 })
  }
}

/**
 * POST /api/monitoring/golden-signals
 * Trigger manual rollback or update thresholds
 */
export async function POST(request: Request) {
  try {
    const body = await request.json()
    
    if (body.action === 'manual_rollback') {
      await rollbackSystem.triggerManualRollback()
      
      return NextResponse.json({
        status: 'success',
        message: 'Manual rollback initiated',
        timestamp: new Date().toISOString()
      })
    }
    
    if (body.action === 'update_thresholds' && body.thresholds) {
      goldenSignals.updateThresholds(body.thresholds)
      
      return NextResponse.json({
        status: 'success',
        message: 'Thresholds updated',
        new_thresholds: goldenSignals.getThresholds(),
        timestamp: new Date().toISOString()
      })
    }

    if (body.action === 'health_check') {
      const result = await rollbackSystem.performHealthCheckWithRollback()
      
      return NextResponse.json({
        status: 'success',
        message: 'Health check performed',
        result,
        timestamp: new Date().toISOString()
      })
    }

    return NextResponse.json({
      status: 'error',
      error: {
        message: 'Invalid action',
        supported_actions: ['manual_rollback', 'update_thresholds', 'health_check']
      }
    }, { status: 400 })

  } catch (error) {
    return NextResponse.json({
      status: 'error',
      error: {
        message: 'Failed to process monitoring action',
        details: error instanceof Error ? error.message : 'Unknown error'
      }
    }, { status: 500 })
  }
}