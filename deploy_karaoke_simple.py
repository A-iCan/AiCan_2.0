#!/usr/bin/env python3
"""
Simplified Production Deployment for Vietnamese Karaoke System
"""

import os
import json
import subprocess
from datetime import datetime
from pathlib import Path


def create_deployment_config():
    """Create production deployment configuration"""
    
    print("🚀 Vietnamese Karaoke Production Deployment")
    print("=" * 60)
    
    # Create deployment directory
    deploy_dir = Path("deployment/karaoke-production")
    deploy_dir.mkdir(parents=True, exist_ok=True)
    
    # Docker Compose configuration
    docker_compose = """version: '3.8'

services:
  vietnamese-karaoke:
    build: .
    ports:
      - "3000:3000"
      - "8000:8000"
    environment:
      - NODE_ENV=production
      - PORT=3000
      - API_PORT=8000
      - VIETNAMESE_LYRICS_DB=enabled
      - TU_AGENT_MONITORING=true
    restart: always
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    depends_on:
      - vietnamese-karaoke
    restart: always
"""
    
    # Nginx configuration
    nginx_conf = """events {
    worker_connections 1024;
}

http {
    upstream karaoke_backend {
        server vietnamese-karaoke:3000;
    }
    
    server {
        listen 80;
        server_name karaoke.aican.app;
        
        location / {
            proxy_pass http://karaoke_backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
        
        location /health {
            access_log off;
            return 200 "healthy\\n";
        }
    }
}
"""
    
    # Dockerfile for production
    dockerfile = """FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements_karaoke.txt .
RUN pip install --no-cache-dir -r requirements_karaoke.txt

# Copy application files
COPY vietnamese_karaoke_*.py ./
COPY stable_karaoke_server.py ./
COPY ultra_stable_karaoke_server.py ./

# Create data directories
RUN mkdir -p /app/data /app/logs

# Expose ports
EXPOSE 3000 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \\
    CMD curl -f http://localhost:3000/health || exit 1

# Run the server
CMD ["python", "stable_karaoke_server.py"]
"""
    
    # Deployment script
    deploy_script = """#!/bin/bash
# Vietnamese Karaoke Deployment Script

set -e

echo "🎵 Deploying Vietnamese Karaoke System"
echo "Time: $(date)"

# Build and start services
echo "Building services..."
docker-compose -f docker-compose.yml build

echo "Starting services..."
docker-compose -f docker-compose.yml up -d

# Wait for health checks
echo "Waiting for services to be healthy..."
sleep 20

# Verify deployment
if curl -f http://localhost/health; then
    echo "✅ Deployment successful!"
    echo "🌐 Access at: http://localhost"
else
    echo "❌ Deployment failed - health check failed"
    exit 1
fi

echo "📊 View logs: docker-compose logs -f"
"""
    
    # Write configuration files
    print("📝 Creating deployment configurations...")
    
    with open(deploy_dir / "docker-compose.yml", "w") as f:
        f.write(docker_compose)
    print("✅ Created docker-compose.yml")
    
    with open(deploy_dir / "nginx.conf", "w") as f:
        f.write(nginx_conf)
    print("✅ Created nginx.conf")
    
    with open(deploy_dir / "Dockerfile", "w") as f:
        f.write(dockerfile)
    print("✅ Created Dockerfile")
    
    deploy_sh = deploy_dir / "deploy.sh"
    with open(deploy_sh, "w") as f:
        f.write(deploy_script)
    deploy_sh.chmod(0o755)
    print("✅ Created deploy.sh")
    
    # Create deployment summary
    summary = {
        "deployment_id": f"karaoke-deploy-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
        "created_at": datetime.now().isoformat(),
        "configuration": {
            "service": "vietnamese-karaoke",
            "ports": {
                "web": 3000,
                "api": 8000,
                "nginx": 80
            },
            "features": [
                "Vietnamese lyrics database",
                "YouTube integration",
                "Tu Agent monitoring",
                "Health checks",
                "Auto-restart"
            ]
        },
        "files_created": [
            "docker-compose.yml",
            "nginx.conf", 
            "Dockerfile",
            "deploy.sh"
        ],
        "deployment_steps": [
            "cd deployment/karaoke-production",
            "./deploy.sh",
            "Access at http://localhost"
        ]
    }
    
    with open(deploy_dir / "deployment_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    
    print("\n✅ Deployment configuration complete!")
    print(f"📁 Location: {deploy_dir}")
    print("\n📋 To deploy:")
    for step in summary["deployment_steps"]:
        print(f"   {step}")
    
    return deploy_dir


if __name__ == "__main__":
    deploy_dir = create_deployment_config()
    
    print("\n🎉 Vietnamese Karaoke production deployment ready!")
    print("🚀 Run deployment with: cd deployment/karaoke-production && ./deploy.sh")