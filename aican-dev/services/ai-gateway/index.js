const express = require('express');
const app = express();
const port = 3003;

app.use(express.json());

app.get('/health', (req, res) => {
  res.json({
    service: 'ai-gateway',
    status: 'healthy',
    timestamp: new Date().toISOString()
  });
});

app.post('/recommendations', async (req, res) => {
  const { searchParams, userPreferences } = req.body;

  // AI recommendation logic here
  res.json({
    recommendations: [
      { type: 'price_alert', message: 'Prices typically drop 15% on this route' },
      { type: 'alternative_route', message: 'Consider flying via LAX for better prices' },
      { type: 'timing', message: 'Departing 2 hours earlier saves $150' }
    ],
    confidence: 0.85
  });
});

app.listen(port, () => {
  console.log(`🧠 AI Gateway running on port ${port}`);
});
