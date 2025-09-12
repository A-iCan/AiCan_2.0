// Enterprise API Endpoint - Unified access to all enterprise systems
// Integrates Service Registry, Agent Orchestrator, Analytics Engine, and Security Framework

import { NextRequest, NextResponse } from 'next/server';
import { serviceRegistry } from '../../../lib/enterprise/service-registry';
import { agentOrchestrator, enterpriseWorkflowTemplates } from '../../../lib/enterprise/agent-orchestrator';
import { analyticsEngine, dashboardTemplates } from '../../../lib/enterprise/analytics-engine';
import { securityFramework, securityMiddleware } from '../../../lib/enterprise/security-framework';

// Microsoft Azure API Management / AWS API Gateway pattern
interface EnterpriseAPIResponse {
  success: boolean;
  data?: any;
  error?: string;
  metadata: {
    timestamp: string;
    requestId: string;
    version: string;
    source: string;
  };
}

interface EnterpriseStatus {
  services: {
    registry: any;
    agents: any;
    analytics: any;
    security: any;
  };
  health: {
    overall: 'healthy' | 'degraded' | 'unhealthy';
    uptime: number;
    lastCheck: string;
  };
  metrics: {
    totalRequests: number;
    averageResponseTime: number;
    errorRate: number;
  };
}

// Request counter for metrics
let requestMetrics = {
  total: 0,
  responses: [] as number[],
  errors: 0
};

function generateRequestId(): string {
  return `req-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

function createResponse(success: boolean, data?: any, error?: string, requestId?: string): NextResponse {
  const response: EnterpriseAPIResponse = {
    success,
    data,
    error,
    metadata: {
      timestamp: new Date().toISOString(),
      requestId: requestId || generateRequestId(),
      version: '1.0.0',
      source: 'devapp-enterprise-api'
    }
  };

  return NextResponse.json(response, { 
    status: success ? 200 : error?.includes('not found') ? 404 : 400,
    headers: {
      'X-Enterprise-API': 'DevApp-1.0',
      'X-Request-ID': response.metadata.requestId,
      'X-Response-Time': String(Date.now())
    }
  });
}

// GET /api/enterprise - Enterprise system status and overview
export async function GET(request: NextRequest) {
  const requestId = generateRequestId();
  const startTime = Date.now();

  try {
    requestMetrics.total++;

    // Gather status from all enterprise systems
    const serviceStatus = serviceRegistry.getHealthDashboard();
    const agentStatus = agentOrchestrator.getAgentStatus();
    const workflowStatus = agentOrchestrator.getWorkflowStatus();
    const analyticsStatus = analyticsEngine.getAnalyticsStatus();
    const securityStatus = securityFramework.getSecurityStatus();

    // Calculate overall health
    const systemHealth = calculateOverallHealth(serviceStatus, agentStatus, analyticsStatus, securityStatus);

    const enterpriseStatus: EnterpriseStatus = {
      services: {
        registry: {
          totalServices: serviceStatus.totalServices,
          healthyServices: serviceStatus.healthyServices,
          degradedServices: serviceStatus.degradedServices,
          unhealthyServices: serviceStatus.unhealthyServices,
          averageLatency: serviceStatus.averageLatency
        },
        agents: {
          totalAgents: agentStatus.totalAgents,
          activeAgents: agentStatus.activeAgents,
          degradedAgents: agentStatus.degradedAgents,
          failedAgents: agentStatus.failedAgents,
          runningTasks: workflowStatus.runningTasks
        },
        analytics: {
          dataSources: analyticsStatus.dataSources,
          queries: analyticsStatus.queries,
          dashboards: analyticsStatus.dashboards,
          cacheHitRate: analyticsStatus.cacheStats.hitRate
        },
        security: {
          principals: securityStatus.principals,
          threats: securityStatus.threats,
          activeSessions: securityStatus.sessions.active,
          complianceStandards: securityStatus.compliance
        }
      },
      health: {
        overall: systemHealth.status,
        uptime: process.uptime(),
        lastCheck: new Date().toISOString()
      },
      metrics: {
        totalRequests: requestMetrics.total,
        averageResponseTime: requestMetrics.responses.length > 0 
          ? requestMetrics.responses.reduce((a, b) => a + b, 0) / requestMetrics.responses.length 
          : 0,
        errorRate: requestMetrics.total > 0 ? (requestMetrics.errors / requestMetrics.total) : 0
      }
    };

    const responseTime = Date.now() - startTime;
    requestMetrics.responses.push(responseTime);

    // Keep only last 100 response times for moving average
    if (requestMetrics.responses.length > 100) {
      requestMetrics.responses = requestMetrics.responses.slice(-100);
    }

    return createResponse(true, enterpriseStatus, undefined, requestId);

  } catch (error) {
    requestMetrics.errors++;
    console.error('❌ Enterprise API error:', error);
    return createResponse(false, undefined, error instanceof Error ? error.message : String(error), requestId);
  }
}

// POST /api/enterprise - Enterprise operations (workflows, queries, etc.)
export async function POST(request: NextRequest) {
  const requestId = generateRequestId();
  const startTime = Date.now();

  try {
    requestMetrics.total++;

    const body = await request.json();
    const { operation, type, data } = body;

    if (!operation || !type) {
      return createResponse(false, undefined, 'Missing required parameters: operation, type', requestId);
    }

    let result: any;

    switch (operation) {
      case 'execute':
        result = await handleExecuteOperation(type, data);
        break;
      
      case 'create':
        result = await handleCreateOperation(type, data);
        break;
      
      case 'query':
        result = await handleQueryOperation(type, data);
        break;
      
      case 'analyze':
        result = await handleAnalyzeOperation(type, data);
        break;

      default:
        return createResponse(false, undefined, `Unsupported operation: ${operation}`, requestId);
    }

    const responseTime = Date.now() - startTime;
    requestMetrics.responses.push(responseTime);

    return createResponse(true, result, undefined, requestId);

  } catch (error) {
    requestMetrics.errors++;
    console.error('❌ Enterprise API operation error:', error);
    return createResponse(false, undefined, error instanceof Error ? error.message : String(error), requestId);
  }
}

// Handle execute operations (workflows, queries, etc.)
async function handleExecuteOperation(type: string, data: any): Promise<any> {
  switch (type) {
    case 'workflow':
      if (!data.workflowId) {
        throw new Error('workflowId is required for workflow execution');
      }
      return await agentOrchestrator.executeWorkflow(data.workflowId, data.input);

    case 'analytics-query':
      if (!data.queryId) {
        throw new Error('queryId is required for analytics query execution');
      }
      const query = analyticsEngine.getQuery(data.queryId);
      if (!query) {
        throw new Error(`Query not found: ${data.queryId}`);
      }
      return await analyticsEngine.executeQuery(query);

    case 'compliance-assessment':
      if (!data.standardId) {
        throw new Error('standardId is required for compliance assessment');
      }
      return await securityFramework.assessCompliance(data.standardId);

    case 'health-check':
      if (!data.serviceId) {
        throw new Error('serviceId is required for health check');
      }
      return await serviceRegistry.performHealthCheck(data.serviceId);

    default:
      throw new Error(`Unsupported execute type: ${type}`);
  }
}

// Handle create operations (services, dashboards, etc.)
async function handleCreateOperation(type: string, data: any): Promise<any> {
  switch (type) {
    case 'workflow':
      if (!data.definition) {
        throw new Error('workflow definition is required');
      }
      return await agentOrchestrator.createWorkflow(data.definition);

    case 'dashboard':
      if (!data.dashboard) {
        throw new Error('dashboard configuration is required');
      }
      return analyticsEngine.createDashboard(data.dashboard);

    case 'security-principal':
      if (!data.principal) {
        throw new Error('principal data is required');
      }
      return securityFramework.createPrincipal(data.principal);

    case 'analytics-query':
      if (!data.query) {
        throw new Error('query configuration is required');
      }
      analyticsEngine.saveQuery(data.query);
      return { queryId: data.query.id, message: 'Query saved successfully' };

    default:
      throw new Error(`Unsupported create type: ${type}`);
  }
}

// Handle query operations (status, lists, etc.)
async function handleQueryOperation(type: string, data: any): Promise<any> {
  switch (type) {
    case 'services':
      return serviceRegistry.getLoadBalancerTargets(data.serviceType || 'any');

    case 'agents':
      return agentOrchestrator.getAgentStatus();

    case 'workflows':
      return agentOrchestrator.getWorkflowStatus();

    case 'dashboards':
      if (data.dashboardId) {
        return await analyticsEngine.renderDashboard(data.dashboardId);
      }
      return analyticsEngine.getDashboards();

    case 'data-sources':
      return analyticsEngine.getDataSources();

    case 'audit-logs':
      return securityFramework.getRecentAuditLogs(data.limit || 100);

    case 'security-threats':
      return securityFramework.getActiveThreats();

    case 'scaling-recommendations':
      return serviceRegistry.getScalingRecommendations();

    default:
      throw new Error(`Unsupported query type: ${type}`);
  }
}

// Handle analyze operations (insights, recommendations, etc.)
async function handleAnalyzeOperation(type: string, data: any): Promise<any> {
  switch (type) {
    case 'system-health':
      const serviceHealth = serviceRegistry.getHealthDashboard();
      const agentHealth = agentOrchestrator.getAgentStatus();
      const analyticsHealth = analyticsEngine.getAnalyticsStatus();
      const securityHealth = securityFramework.getSecurityStatus();

      return {
        analysis: calculateOverallHealth(serviceHealth, agentHealth, analyticsHealth, securityHealth),
        recommendations: generateHealthRecommendations(serviceHealth, agentHealth, analyticsHealth, securityHealth),
        insights: generateSystemInsights(serviceHealth, agentHealth, analyticsHealth, securityHealth)
      };

    case 'performance':
      return {
        services: serviceRegistry.getHealthDashboard(),
        scalingRecommendations: serviceRegistry.getScalingRecommendations(),
        loadBalancing: serviceRegistry.getLoadBalancerTargets('any')
      };

    case 'security':
      return {
        status: securityFramework.getSecurityStatus(),
        threats: securityFramework.getActiveThreats(),
        recentActivity: securityFramework.getRecentAuditLogs(50)
      };

    default:
      throw new Error(`Unsupported analyze type: ${type}`);
  }
}

// Helper functions
function calculateOverallHealth(serviceStatus: any, agentStatus: any, analyticsStatus: any, securityStatus: any): {
  status: 'healthy' | 'degraded' | 'unhealthy';
  score: number;
  issues: string[];
} {
  const issues: string[] = [];
  let score = 100;

  // Service health scoring
  const serviceHealthRatio = serviceStatus.totalServices > 0 
    ? serviceStatus.healthyServices / serviceStatus.totalServices 
    : 1;
  if (serviceHealthRatio < 0.8) {
    issues.push(`Service health below threshold: ${(serviceHealthRatio * 100).toFixed(1)}%`);
    score -= (1 - serviceHealthRatio) * 30;
  }

  // Agent health scoring
  const agentHealthRatio = agentStatus.totalAgents > 0 
    ? agentStatus.activeAgents / agentStatus.totalAgents 
    : 1;
  if (agentHealthRatio < 0.8) {
    issues.push(`Agent availability below threshold: ${(agentHealthRatio * 100).toFixed(1)}%`);
    score -= (1 - agentHealthRatio) * 25;
  }

  // Analytics health scoring
  if (analyticsStatus.dataSources.error > 0) {
    issues.push(`Analytics data source errors: ${analyticsStatus.dataSources.error}`);
    score -= analyticsStatus.dataSources.error * 10;
  }

  // Security health scoring
  if (securityStatus.threats.critical > 0) {
    issues.push(`Critical security threats detected: ${securityStatus.threats.critical}`);
    score -= securityStatus.threats.critical * 20;
  }

  // Determine overall status
  let status: 'healthy' | 'degraded' | 'unhealthy';
  if (score >= 90) status = 'healthy';
  else if (score >= 70) status = 'degraded';
  else status = 'unhealthy';

  return { status, score: Math.max(0, score), issues };
}

function generateHealthRecommendations(serviceStatus: any, agentStatus: any, analyticsStatus: any, securityStatus: any): string[] {
  const recommendations: string[] = [];

  if (serviceStatus.unhealthyServices > 0) {
    recommendations.push('Investigate unhealthy services and restore to operational status');
  }

  if (serviceStatus.averageLatency > 2000) {
    recommendations.push('High service latency detected - consider performance optimization');
  }

  if (agentStatus.failedAgents > 0) {
    recommendations.push('Failed AI agents detected - restart or troubleshoot agent processes');
  }

  if (analyticsStatus.dataSources.error > 0) {
    recommendations.push('Fix analytics data source connections to restore reporting capabilities');
  }

  if (securityStatus.threats.active > 0) {
    recommendations.push('Address active security threats to maintain system security posture');
  }

  if (securityStatus.compliance.compliant < securityStatus.compliance.standards) {
    recommendations.push('Complete compliance requirements to meet regulatory standards');
  }

  return recommendations;
}

function generateSystemInsights(serviceStatus: any, agentStatus: any, analyticsStatus: any, securityStatus: any): Array<{
  category: string;
  insight: string;
  impact: 'low' | 'medium' | 'high';
  trend?: 'improving' | 'stable' | 'declining';
}> {
  const insights = [];

  // Service insights
  if (serviceStatus.totalServices > 0) {
    const healthRatio = serviceStatus.healthyServices / serviceStatus.totalServices;
    insights.push({
      category: 'Services',
      insight: `${(healthRatio * 100).toFixed(1)}% service availability with ${serviceStatus.averageLatency.toFixed(0)}ms average latency`,
      impact: healthRatio > 0.95 ? 'low' : healthRatio > 0.8 ? 'medium' : 'high',
      trend: 'stable'
    });
  }

  // Agent insights
  if (agentStatus.totalAgents > 0) {
    insights.push({
      category: 'AI Agents',
      insight: `${agentStatus.activeAgents}/${agentStatus.totalAgents} agents operational with ${agentStatus.runningTasks} active tasks`,
      impact: agentStatus.activeAgents === agentStatus.totalAgents ? 'low' : 'medium'
    });
  }

  // Analytics insights
  insights.push({
    category: 'Analytics',
    insight: `${analyticsStatus.dataSources.active}/${analyticsStatus.dataSources.total} data sources active with ${(analyticsStatus.cacheStats.hitRate * 100).toFixed(1)}% cache hit rate`,
    impact: 'low'
  });

  // Security insights
  if (securityStatus.threats.total > 0) {
    insights.push({
      category: 'Security',
      insight: `${securityStatus.threats.active} active threats detected from ${securityStatus.threats.total} total incidents`,
      impact: securityStatus.threats.critical > 0 ? 'high' : securityStatus.threats.active > 5 ? 'medium' : 'low'
    });
  }

  return insights;
}

// Template endpoints for quick access to common workflows and dashboards
export async function PUT(request: NextRequest) {
  const requestId = generateRequestId();

  try {
    const { action, template } = await request.json();

    if (action === 'deploy-template') {
      switch (template) {
        case 'code-deployment-workflow':
          const workflowId = await agentOrchestrator.createWorkflow(enterpriseWorkflowTemplates.codeDeploymentWorkflow);
          return createResponse(true, { 
            workflowId, 
            message: 'Enterprise code deployment workflow template deployed',
            template: enterpriseWorkflowTemplates.codeDeploymentWorkflow
          }, undefined, requestId);

        case 'devapp-dashboard':
          const dashboardId = analyticsEngine.createDashboard(dashboardTemplates.devappOverview);
          return createResponse(true, { 
            dashboardId, 
            message: 'DevApp overview dashboard template deployed',
            dashboard: dashboardTemplates.devappOverview
          }, undefined, requestId);

        default:
          return createResponse(false, undefined, `Unknown template: ${template}`, requestId);
      }
    }

    return createResponse(false, undefined, 'Invalid action', requestId);

  } catch (error) {
    return createResponse(false, undefined, error instanceof Error ? error.message : String(error), requestId);
  }
}

console.log('✅ Enterprise API endpoint initialized with unified system access');