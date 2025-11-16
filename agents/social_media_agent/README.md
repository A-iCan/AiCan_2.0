# Social Media Agent - FB/IG Content Generator

AI-powered content generation for Facebook and Instagram. Generate engaging posts, captions, ads, and stories in seconds.

## Features

✅ **Facebook Posts** - Engaging posts with hooks and CTAs
✅ **Instagram Captions** - Authentic captions with hashtags
✅ **Facebook Ads** - High-converting ad copy
✅ **Instagram Stories** - Punchy, attention-grabbing text
✅ **Batch Generation** - Generate multiple posts at once
✅ **Web Interface** - Beautiful client portal
✅ **REST API** - Integration-ready endpoints
✅ **Cost Tracking** - Per-generation cost reporting

## Quick Start

### 1. Install Dependencies

```bash
cd agents/social_media_agent
pip install -r requirements.txt
```

### 2. Set API Key

```bash
export ANTHROPIC_API_KEY='sk-ant-your-key-here'
```

### 3. Run the Application

```bash
# Development mode
python client_app.py

# Production mode (with gunicorn)
gunicorn client_app:app --bind 0.0.0.0:5000 --workers 2
```

### 4. Access the Portal

Open your browser to: http://localhost:5000

## Usage Examples

### Python API

```python
from agents.social_media_agent import SocialMediaAgent

agent = SocialMediaAgent()

# Generate Facebook post
fb_post = agent.generate_fb_post("launching new AI product", tone="excited")
print(fb_post['content'])

# Generate Instagram post
ig_post = agent.generate_ig_post("behind the scenes", hashtag_count=15)
print(ig_post['content'])

# Generate Facebook ad
fb_ad = agent.generate_fb_ad(
    product="AI email assistant",
    target_audience="small business owners",
    goal="conversions"
)
print(fb_ad['content'])

# Batch generation
posts = [
    {"platform": "facebook", "topic": "product launch", "tone": "excited"},
    {"platform": "instagram", "topic": "team celebration", "hashtags": 10}
]
results = agent.batch_generate(posts)
```

### REST API

**Generate Single Post:**
```bash
curl -X POST http://localhost:5000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "facebook",
    "topic": "Announcing our new product",
    "tone": "excited"
  }'
```

**Batch Generation:**
```bash
curl -X POST http://localhost:5000/batch \
  -H "Content-Type: application/json" \
  -d '{
    "posts": [
      {"platform": "facebook", "topic": "Topic 1"},
      {"platform": "instagram", "topic": "Topic 2"}
    ]
  }'
```

**Health Check:**
```bash
curl http://localhost:5000/health
```

## Testing

### Test the Agent Directly

```bash
python fb_ig_agent.py
```

This will:
- Generate a sample Facebook post
- Generate a sample Instagram post
- Test batch generation
- Show token usage and costs

### Test the Web Application

```bash
# Run the app
python client_app.py

# In another terminal, test the API
curl -X POST http://localhost:5000/generate \
  -H "Content-Type: application/json" \
  -d '{"platform": "facebook", "topic": "test post", "tone": "casual"}'
```

## Deployment

### Option 1: Heroku (Free Tier)

```bash
# Login to Heroku
heroku login

# Create app
heroku create your-social-media-ai

# Set environment variable
heroku config:set ANTHROPIC_API_KEY=sk-ant-your-key-here

# Deploy
git add .
git commit -m "Deploy social media agents"
git push heroku main

# Open app
heroku open
```

### Option 2: Railway

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Initialize
railway init

# Set environment variable
railway variables set ANTHROPIC_API_KEY=sk-ant-your-key-here

# Deploy
railway up
```

### Option 3: Docker

```bash
# Build image
docker build -t social-media-agent .

# Run container
docker run -p 5000:5000 \
  -e ANTHROPIC_API_KEY=sk-ant-your-key-here \
  social-media-agent
```

### Option 4: Local with ngrok

```bash
# Run the app
python client_app.py &

# Expose with ngrok
ngrok http 5000

# Share the ngrok URL with clients
```

## Client Onboarding

```bash
# Edit client_onboard.py with real client data
python client_onboard.py
```

This generates:
- Welcome emails for each client
- API documentation
- Setup instructions

## Configuration

### Environment Variables

- `ANTHROPIC_API_KEY` - Your Anthropic API key (required)
- `PORT` - Server port (default: 5000)
- `FLASK_ENV` - Environment (development/production)

### Customization

Edit `fb_ig_agent.py` to customize:
- Model selection (Haiku vs Sonnet)
- Max tokens per generation
- System prompts
- Cost calculation

## Cost Estimation

**Haiku (Default for posts):**
- Input: $0.25 per million tokens
- Output: $1.25 per million tokens
- Typical cost per post: $0.0001 - $0.0003

**Sonnet (Used for ads):**
- Input: $3 per million tokens
- Output: $15 per million tokens
- Typical cost per ad: $0.001 - $0.003

**Example monthly cost for 1000 posts/month:** ~$0.20 - $0.50

## Architecture

```
agents/social_media_agent/
├── __init__.py           # Package initialization
├── fb_ig_agent.py        # Core agent logic
├── client_app.py         # Flask web application
├── client_onboard.py     # Client onboarding tools
├── requirements.txt      # Python dependencies
├── Procfile             # Heroku deployment config
└── README.md            # This file
```

## API Reference

### SocialMediaAgent Class

**Methods:**

- `generate_fb_post(topic: str, tone: str) -> Dict`
  - Generate Facebook post
  - Tones: professional, casual, excited, informative, inspirational, friendly

- `generate_ig_post(topic: str, hashtag_count: int) -> Dict`
  - Generate Instagram caption with hashtags
  - Hashtag count: 5-20 (default: 10)

- `generate_fb_ad(product: str, target_audience: str, goal: str) -> Dict`
  - Generate Facebook ad copy
  - Goals: conversions, awareness, engagement, traffic

- `generate_ig_story(topic: str) -> Dict`
  - Generate Instagram story text (max 3 lines)

- `batch_generate(posts: List[Dict]) -> List[Dict]`
  - Generate multiple posts in one call

**Return Format:**

```python
{
    "platform": "facebook",
    "content": "Generated content...",
    "tokens": 150,
    "cost": 0.000125,
    "timestamp": "2024-11-16T10:30:00"
}
```

## Troubleshooting

### Error: "ANTHROPIC_API_KEY not found"

```bash
export ANTHROPIC_API_KEY='sk-ant-your-key-here'
```

### Error: "Module not found"

```bash
pip install -r requirements.txt
```

### Port Already in Use

```bash
# Use different port
PORT=8080 python client_app.py
```

### Generation Taking Too Long

- Check your internet connection
- Verify API key is valid
- Try reducing max_tokens in templates

## Best Practices

### For Facebook Posts

- Include a hook in the first line
- Keep it conversational
- Add a clear call-to-action
- Test different tones

### For Instagram Captions

- Start with an engaging first line
- Use emojis strategically
- Keep it authentic, not salesy
- Let hashtags be generated automatically

### For Facebook Ads

- Specify target audience clearly
- Define your goal precisely
- Test multiple variations
- Use action-oriented language

### For Instagram Stories

- Keep it punchy (max 3 lines)
- Make it attention-grabbing
- Use for time-sensitive content

## Support

For questions or issues:
- Email: support@yourdomain.com
- GitHub Issues: [Your repo URL]

## License

[Your License Here]

## Version

1.0.0 - Initial release

## Changelog

### v1.0.0 (2024-11-16)
- Initial release
- Facebook post generation
- Instagram caption generation
- Facebook ad generation
- Instagram story generation
- Web interface
- REST API
- Batch generation
- Client onboarding tools
