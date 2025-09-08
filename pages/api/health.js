export default function handler(req, res) {
  res.status(200).json({
    status: 'ok',
    service: 'aicanfly',
    timestamp: new Date().toISOString(),
    environment: process.env.NODE_ENV || 'development',
    version: '1.0.0',
    uptime: process.uptime(),
    webhook: {
      url: 'http://localhost:8081/webhooks/llm/idea',
      status: 'connected'
    }
  })
}
