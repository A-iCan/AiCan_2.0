// SRE Liveness endpoint - mandatory for all apps
export default function handler(req, res) {
  // Basic liveness check - service can respond
  res.status(200).json({
    status: 'alive',
    timestamp: new Date().toISOString(),
    service: process.env.npm_package_name || 'unknown'
  });
}
