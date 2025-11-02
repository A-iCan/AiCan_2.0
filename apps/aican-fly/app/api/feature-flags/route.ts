import { NextResponse } from 'next/server';
import { FeatureFlagManager } from '../../../lib/feature-flags/feature-flag-manager';

export const runtime = 'nodejs';

// Initialize feature flag manager
let flagManager: FeatureFlagManager;

try {
  flagManager = FeatureFlagManager.getInstance();
} catch (error) {
  console.error('Failed to initialize feature flag manager:', error);
}

export async function GET(request: Request) {
  try {
    if (!flagManager) {
      return NextResponse.json({
        error: 'Feature flag manager not initialized'
      }, { status: 500 });
    }

    const { searchParams } = new URL(request.url);
    const action = searchParams.get('action');
    const flagKey = searchParams.get('flag_key');

    switch (action) {
      case 'list':
        const flags = flagManager.getAllFlags();
        return NextResponse.json({
          status: 'success',
          data: {
            flags,
            total_count: flags.length
          }
        });

      case 'get':
        if (!flagKey) {
          return NextResponse.json({
            error: 'flag_key parameter required for get action'
          }, { status: 400 });
        }
        
        const flag = flagManager.getFlag(flagKey);
        if (!flag) {
          return NextResponse.json({
            error: `Feature flag '${flagKey}' not found`
          }, { status: 404 });
        }

        return NextResponse.json({
          status: 'success',
          data: flag
        });

      case 'analytics':
        if (flagKey) {
          const analytics = flagManager.getFlagAnalytics(flagKey);
          return NextResponse.json({
            status: 'success',
            data: analytics
          });
        } else {
          const allFlags = flagManager.getAllFlags();
          const allAnalytics = allFlags.map(flag => ({
            flag_key: flag.key,
            flag_name: flag.name,
            ...flagManager.getFlagAnalytics(flag.key)
          }));
          return NextResponse.json({
            status: 'success',
            data: allAnalytics
          });
        }

      case 'history':
        const limit = parseInt(searchParams.get('limit') || '100');
        const history = flagManager.getEvaluationHistory(limit);
        return NextResponse.json({
          status: 'success',
          data: {
            evaluations: history,
            total_count: history.length
          }
        });

      case 'export':
        const exportData = flagManager.exportConfiguration();
        return NextResponse.json({
          status: 'success',
          data: exportData
        });

      default:
        // Default to listing all flags
        const allFlags = flagManager.getAllFlags();
        return NextResponse.json({
          status: 'success',
          data: {
            flags: allFlags,
            total_count: allFlags.length
          }
        });
    }
  } catch (error: any) {
    return NextResponse.json({
      status: 'error',
      error: error.message,
      timestamp: new Date().toISOString()
    }, { status: 500 });
  }
}

export async function POST(request: Request) {
  try {
    if (!flagManager) {
      return NextResponse.json({
        error: 'Feature flag manager not initialized'
      }, { status: 500 });
    }

    const body = await request.json();
    const { action, ...params } = body;

    switch (action) {
      case 'evaluate':
        const { flag_key, user_context, default_value } = params;
        
        if (!flag_key || !user_context) {
          return NextResponse.json({
            error: 'flag_key and user_context are required for evaluation'
          }, { status: 400 });
        }

        const evaluation = await flagManager.evaluateFlag(
          flag_key,
          user_context,
          default_value
        );

        return NextResponse.json({
          status: 'success',
          data: evaluation
        });

      case 'evaluate_multiple':
        const { flag_keys, user_context: userCtx, default_values } = params;
        
        if (!flag_keys || !Array.isArray(flag_keys) || !userCtx) {
          return NextResponse.json({
            error: 'flag_keys (array) and user_context are required'
          }, { status: 400 });
        }

        const evaluations: any = {};
        
        await Promise.all(
          flag_keys.map(async (key: string) => {
            const defaultVal = default_values?.[key] ?? false;
            evaluations[key] = await flagManager.evaluateFlag(key, userCtx, defaultVal);
          })
        );

        return NextResponse.json({
          status: 'success',
          data: evaluations
        });

      case 'create':
        const { flag_data } = params;
        
        if (!flag_data) {
          return NextResponse.json({
            error: 'flag_data is required for creating flags'
          }, { status: 400 });
        }

        const newFlag = flagManager.createFlag(flag_data);
        
        return NextResponse.json({
          status: 'success',
          message: 'Feature flag created successfully',
          data: newFlag
        });

      case 'update':
        const { flag_key: updateKey, updates } = params;
        
        if (!updateKey || !updates) {
          return NextResponse.json({
            error: 'flag_key and updates are required'
          }, { status: 400 });
        }

        const updatedFlag = flagManager.updateFlag(updateKey, updates);
        
        if (!updatedFlag) {
          return NextResponse.json({
            error: `Feature flag '${updateKey}' not found`
          }, { status: 404 });
        }

        return NextResponse.json({
          status: 'success',
          message: 'Feature flag updated successfully',
          data: updatedFlag
        });

      case 'delete':
        const { flag_key: deleteKey } = params;
        
        if (!deleteKey) {
          return NextResponse.json({
            error: 'flag_key is required for deletion'
          }, { status: 400 });
        }

        const deleted = flagManager.deleteFlag(deleteKey);
        
        if (!deleted) {
          return NextResponse.json({
            error: `Feature flag '${deleteKey}' not found`
          }, { status: 404 });
        }

        return NextResponse.json({
          status: 'success',
          message: 'Feature flag deleted successfully'
        });

      case 'toggle':
        const { flag_key: toggleKey } = params;
        
        if (!toggleKey) {
          return NextResponse.json({
            error: 'flag_key is required for toggle'
          }, { status: 400 });
        }

        const flagToToggle = flagManager.getFlag(toggleKey);
        if (!flagToToggle) {
          return NextResponse.json({
            error: `Feature flag '${toggleKey}' not found`
          }, { status: 404 });
        }

        const toggledFlag = flagManager.updateFlag(toggleKey, {
          enabled: !flagToToggle.enabled
        });

        return NextResponse.json({
          status: 'success',
          message: `Feature flag '${toggleKey}' ${toggledFlag?.enabled ? 'enabled' : 'disabled'}`,
          data: toggledFlag
        });

      case 'set_fallback':
        const { flag_key: fallbackKey, fallback_value } = params;
        
        if (!fallbackKey || fallback_value === undefined) {
          return NextResponse.json({
            error: 'flag_key and fallback_value are required'
          }, { status: 400 });
        }

        flagManager.setFallback(fallbackKey, fallback_value);

        return NextResponse.json({
          status: 'success',
          message: `Fallback value set for flag '${fallbackKey}'`
        });

      default:
        return NextResponse.json({
          error: `Unknown action: ${action}`,
          available_actions: [
            'evaluate',
            'evaluate_multiple',
            'create',
            'update',
            'delete',
            'toggle',
            'set_fallback'
          ]
        }, { status: 400 });
    }
  } catch (error: any) {
    return NextResponse.json({
      status: 'error',
      error: error.message,
      timestamp: new Date().toISOString()
    }, { status: 500 });
  }
}