// SRE Metrics endpoint - mandatory for all apps
export default function handler(req, res) {
  // Basic metrics - extend with actual application metrics
  const metrics = {
    timestamp: new Date().toISOString(),
    service: process.env.npm_package_name || 'unknown',
    uptime: process.uptime(),
    memory: process.memoryUsage(),
    version: process.env.npm_package_version || '0.0.0',
    node_version: process.version,
    // Add application-specific metrics here
  };
  
  res.status(200).json(metrics);
}
