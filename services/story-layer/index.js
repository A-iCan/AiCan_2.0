const express = require('express');
const app = express();
const PORT = process.env.STORY_LAYER_PORT || 4001;

app.use(express.json());

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'story-layer',
    timestamp: new Date().toISOString(),
    port: PORT
  });
});

// Story endpoints
app.get('/api/stories', (req, res) => {
  res.json({ stories: [], message: 'Story Layer active' });
});

app.post('/api/stories', (req, res) => {
  console.log('Story created:', req.body);
  res.json({ success: true, story: req.body });
});

app.listen(PORT, () => {
  console.log(`🎭 Story Layer running on port ${PORT}`);
});
