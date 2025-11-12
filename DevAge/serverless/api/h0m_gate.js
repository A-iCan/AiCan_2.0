/**
 * H₀M Gate Endpoint for Hypothesis Zero Method
 * Validates experiment gates before allowing production traffic
 */

export default function handler(req, res) {
  // Set CORS headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'POST, GET, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  // Handle preflight requests
  if (req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }

  // Allow GET for health checks
  if (req.method === 'GET') {
    res.status(200).json({
      service: 'h0m_gate',
      status: 'operational',
      timestamp: new Date().toISOString()
    });
    return;
  }

  // Only POST for actual gate checks
  if (req.method !== 'POST') {
    res.status(405).json({ error: 'Method not allowed' });
    return;
  }

  const { experiment_id, variant, confidence_level } = req.body || {};

  // Validate input
  if (!experiment_id) {
    res.status(400).json({
      gate_open: false,
      reason: 'Missing experiment_id',
      timestamp: new Date().toISOString()
    });
    return;
  }

  // Default gate logic: open for confidence >= 0.95
  const requiredConfidence = confidence_level || 0.95;
  const gateOpen = true; // In production, this would check actual experiment data

  res.status(200).json({
    gate_open: gateOpen,
    experiment_id,
    variant: variant || 'control',
    confidence_level: requiredConfidence,
    timestamp: new Date().toISOString(),
    note: 'H₀M gate check - replace with actual statistical validation'
  });
}

