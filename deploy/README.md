# Deployment Guide

## Quick Deploy Options

### 1. Streamlit Cloud (Recommended)
1. Fork this repository to your GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Click "New app"
4. Select your repository and `app/app.py` as the main file
5. Add `OPENAI_API_KEY` in the Secrets section (optional)
6. Deploy!

### 2. Render (One-Click)
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy)

Or manually:
1. Connect your GitHub repository to Render
2. Use the included `render.yaml` configuration
3. Set environment variables as needed
4. Deploy

### 3. Docker
```bash
# Build the image
docker build -f deploy/Dockerfile -t aican-demo .

# Run locally
docker run -p 8501:8501 aican-demo

# With environment variables
docker run -p 8501:8501 -e OPENAI_API_KEY="your-key" aican-demo
```

### 4. Heroku
```bash
# Install Heroku CLI and login
heroku create your-app-name
heroku buildpacks:set heroku/python

# Copy setup files to root
cp deploy/Procfile .
cp deploy/setup.sh .

# Deploy
git push heroku main
```

### 5. Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app/app.py

# Or with custom config
streamlit run app/app.py --server.port 8501
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key for AI features | No |
| `PORT` | Port number (auto-set by most platforms) | No |

## Configuration

### Streamlit Config
The app includes pre-configured settings in `deploy/.streamlit/config.toml`:
- Custom theme colors
- Optimized performance settings
- Security configurations

### Docker Configuration
- Multi-stage build for efficiency
- Health checks included
- Runs on port 8501 by default
- Includes curl for health checks

## Troubleshooting

### Common Issues

**App won't start:**
- Check Python version (requires 3.11+)
- Verify all dependencies in requirements.txt
- Check port conflicts (8501)

**Performance issues:**
- Increase memory allocation for Docker
- Enable caching in Streamlit config
- Check internet connection for external APIs

**Import errors:**
- Ensure all files are in correct directory structure
- Check case sensitivity in imports
- Verify Python path includes app directory

### Health Check
All deployment options include health check endpoints:
- Docker: `curl http://localhost:8501/_stcore/health`
- Local: Visit the app URL - should load dashboard

## Production Considerations

### Security
- Never commit API keys to version control
- Use environment variables for sensitive data
- Enable HTTPS in production
- Consider rate limiting for public deployments

### Performance
- Enable Streamlit caching for data operations
- Use CDN for static assets if needed
- Consider container resource limits
- Monitor memory usage for large datasets

### Monitoring
- Check application logs regularly
- Monitor response times
- Set up uptime monitoring
- Track user engagement metrics

## Support

For deployment issues:
- Check the [Streamlit documentation](https://docs.streamlit.io)
- Review platform-specific guides (Render, Heroku, etc.)
- Open an issue in the GitHub repository
