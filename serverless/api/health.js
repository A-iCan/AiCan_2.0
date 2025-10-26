/**
 * Bridge-Ops Health Endpoint
 * Minimal health check for deployment orchestration
 * 
 * Returns: { service, health, timestamp }
 */

module.exports = async (req, res) => {
  try {
    // CORS headers
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
    
    if (req.method === 'OPTIONS') {
      return res.status(200).end();
    }

    const response = {
      service: 'bridge-ops',
      health: 'ok',
      timestamp: new Date().toISOString()
    };

    return res.status(200).json(response);

  } catch (error) {
    return res.status(500).json({
      service: 'bridge-ops',
      health: 'error',
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
};
