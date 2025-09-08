/**
 * Google Cloud Function - Health Monitor
 * Ultra account health monitoring for all services
 */

const functions = require('@google-cloud/functions-framework');
const { Firestore } = require('@google-cloud/firestore');

// Initialize Firestore
const firestore = new Firestore();

const SERVICES_TO_MONITOR = [
  { name: 'Vercel Fly App', url: process.env.VERCEL_URL + '/api/health' },
  { name: 'Azure Container', url: 'http://aican-fly-agents.eastus.azurecontainer.io:8081/health' },
  { name: 'GCR Webhooks', url: process.env.GCR_WEBHOOK_URL + '/health' },
  { name: 'GCR CRM', url: process.env.GCR_CRM_URL + '/health' }
];

functions.http('healthCheck', async (req, res) => {
  const startTime = Date.now();

  try {
    const results = await Promise.allSettled(
      SERVICES_TO_MONITOR.map(service => checkServiceHealth(service))
    );

    const healthReport = {
      timestamp: new Date().toISOString(),
      total_services: SERVICES_TO_MONITOR.length,
      healthy_services: 0,
      unhealthy_services: 0,
      services: [],
      overall_status: 'healthy',
      response_time_ms: Date.now() - startTime,
      monitoring_location: process.env.FUNCTION_REGION || 'us-central1',
      ultra_account: 'monitoring'
    };

    results.forEach((result, index) => {
      const service = SERVICES_TO_MONITOR[index];

      if (result.status === 'fulfilled') {
        const serviceResult = result.value;
        healthReport.services.push(serviceResult);

        if (serviceResult.status === 'healthy') {
          healthReport.healthy_services++;
        } else {
          healthReport.unhealthy_services++;
        }
      } else {
        healthReport.services.push({
          name: service.name,
          url: service.url,
          status: 'error',
          error: result.reason?.message || 'Unknown error',
          response_time: 0
        });
        healthReport.unhealthy_services++;
      }
    });

    // Determine overall status
    if (healthReport.unhealthy_services === 0) {
      healthReport.overall_status = 'healthy';
    } else if (healthReport.healthy_services === 0) {
      healthReport.overall_status = 'critical';
    } else {
      healthReport.overall_status = 'degraded';
    }

    // Store health report in Firestore
    await firestore
      .collection('health-reports')
      .add(healthReport);

    // If there are issues, trigger alerts
    if (healthReport.overall_status !== 'healthy') {
      await triggerAlert(healthReport);
    }

    res.json({
      ok: healthReport.overall_status === 'healthy',
      ...healthReport
    });

  } catch (error) {
    console.error('Health monitoring error:', error);

    const errorReport = {
      timestamp: new Date().toISOString(),
      overall_status: 'monitor_error',
      error: error.message,
      response_time_ms: Date.now() - startTime,
      ultra_account: 'error'
    };

    res.status(500).json({
      ok: false,
      ...errorReport
    });
  }
});

async function checkServiceHealth(service) {
  const startTime = Date.now();

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 10000); // 10s timeout

    const response = await fetch(service.url, {
      method: 'GET',
      signal: controller.signal,
      headers: {
        'User-Agent': 'AiCan-Health-Monitor/1.0',
        'Accept': 'application/json'
      }
    });

    clearTimeout(timeoutId);

    const responseTime = Date.now() - startTime;
    const isHealthy = response.ok;

    let responseData = null;
    try {
      responseData = await response.json();
    } catch (e) {
      // Non-JSON response is OK for health checks
    }

    return {
      name: service.name,
      url: service.url,
      status: isHealthy ? 'healthy' : 'unhealthy',
      http_status: response.status,
      response_time: responseTime,
      response_data: responseData,
      checked_at: new Date().toISOString()
    };

  } catch (error) {
    return {
      name: service.name,
      url: service.url,
      status: 'error',
      error: error.message,
      response_time: Date.now() - startTime,
      checked_at: new Date().toISOString()
    };
  }
}

async function triggerAlert(healthReport) {
  // Log critical alerts to Firestore alerts collection
  await firestore
    .collection('health-alerts')
    .add({
      ...healthReport,
      alert_level: healthReport.overall_status === 'critical' ? 'critical' : 'warning',
      alert_message: `${healthReport.unhealthy_services} services are unhealthy`,
      requires_attention: true
    });

  // Could also integrate with Google Cloud Monitoring, Slack, etc.
  console.warn('HEALTH ALERT:', healthReport.overall_status, healthReport.unhealthy_services, 'services down');
}
