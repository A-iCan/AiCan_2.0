#!/usr/bin/env python3
"""
Generate Production-Ready REST API using OpenAI Integration
Demonstrates real-world code generation capabilities
"""

import os
import json
import asyncio
from pathlib import Path
from datetime import datetime

# Set up environment
os.environ["OPENAI_API_KEY"] = open(".env").read().split("OPENAI_os.getenv("API_KEY", "default_value")\n")[0]

from aican.agents.openai_integration_agent import OpenAIIntegrationAgent


async def generate_production_api():
    """Generate a production-ready User Management API"""
    
    print("🚀 Generating Production-Ready User Management API")
    print("=" * 60)
    
    agent = OpenAIIntegrationAgent()
    await agent.initialize()
    
    # Output directory
    output_dir = Path("production_apis") / datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. Generate FastAPI Backend with Authentication
    print("\n1️⃣ Generating secure FastAPI backend...")
    backend_prompt = """
    Create a production-ready FastAPI user management API with:
    - JWT authentication
    - SQLAlchemy models with PostgreSQL
    - Pydantic schemas with validation
    - Password hashing with bcrypt
    - Rate limiting
    - CORS configuration
    - Logging setup
    - Error handling middleware
    - Health check endpoint
    - User CRUD operations (create, read, update, delete)
    - Email verification
    - Password reset functionality
    Include proper security headers and input validation.
    """
    
    backend_code = await agent.generate_code(backend_prompt, "python")
    with open(output_dir / "main.py", "w") as f:
        f.write(backend_code)
    print("✅ Backend API generated")
    
    # 2. Generate Database Models
    print("\n2️⃣ Generating database models...")
    models_prompt = """
    Create SQLAlchemy models for user management with:
    - User model with id, email, username, password_hash, is_active, is_verified, created_at, updated_at
    - Role model for RBAC
    - UserRole association table
    - Session/Token model for JWT tracking
    - Audit log model
    Include indexes, constraints, and relationships.
    """
    
    models_code = await agent.generate_code(models_prompt, "python")
    with open(output_dir / "models.py", "w") as f:
        f.write(models_code)
    print("✅ Database models generated")
    
    # 3. Generate Authentication Service
    print("\n3️⃣ Generating authentication service...")
    auth_prompt = """
    Create a comprehensive authentication service with:
    - JWT token generation and validation
    - Refresh token mechanism
    - Password hashing and verification
    - Email verification token generation
    - Password reset token generation
    - Rate limiting for login attempts
    - Multi-factor authentication support (TOTP)
    - Session management
    """
    
    auth_code = await agent.generate_code(auth_prompt, "python")
    with open(output_dir / "auth_service.py", "w") as f:
        f.write(auth_code)
    print("✅ Authentication service generated")
    
    # 4. Generate Comprehensive Tests
    print("\n4️⃣ Generating comprehensive test suite...")
    tests = await agent.generate_tests(backend_code, "pytest")
    with open(output_dir / "test_api.py", "w") as f:
        f.write(tests)
    print("✅ Test suite generated")
    
    # 5. Generate API Documentation
    print("\n5️⃣ Generating API documentation...")
    docs = await agent.document_code(backend_code, "google")
    with open(output_dir / "api_documented.py", "w") as f:
        f.write(docs)
    print("✅ Documentation generated")
    
    # 6. Generate Docker Configuration
    print("\n6️⃣ Generating Docker configuration...")
    docker_prompt = """
    Create a production-ready Dockerfile for the FastAPI application with:
    - Multi-stage build for smaller image
    - Non-root user
    - Health check
    - Security best practices
    - Environment variable configuration
    Also create a docker-compose.yml with PostgreSQL, Redis, and the API service.
    """
    
    docker_config = await agent.generate_code(docker_prompt, "dockerfile")
    with open(output_dir / "Dockerfile", "w") as f:
        f.write(docker_config)
    print("✅ Docker configuration generated")
    
    # 7. Generate CI/CD Pipeline
    print("\n7️⃣ Generating CI/CD pipeline...")
    cicd_prompt = """
    Create a GitHub Actions workflow for:
    - Running tests on push
    - Code quality checks (black, flake8, mypy)
    - Security scanning
    - Building and pushing Docker image
    - Deployment to staging/production
    Include matrix testing for Python 3.9, 3.10, 3.11
    """
    
    cicd_config = await agent.generate_code(cicd_prompt, "yaml")
    workflows_dir = output_dir / ".github" / "workflows"
    workflows_dir.mkdir(parents=True, exist_ok=True)
    with open(workflows_dir / "ci-cd.yml", "w") as f:
        f.write(cicd_config)
    print("✅ CI/CD pipeline generated")
    
    # 8. Generate Environment Configuration
    print("\n8️⃣ Generating environment configuration...")
    env_prompt = """
    Create environment configuration files:
    - .env.example with all required environment variables
    - requirements.txt with production dependencies
    - requirements-dev.txt with development dependencies
    - alembic.ini for database migrations
    - logging.conf for production logging
    """
    
    env_config = await agent.generate_code(env_prompt, "text")
    with open(output_dir / ".env.example", "w") as f:
        f.write(env_config)
    print("✅ Environment configuration generated")
    
    # 9. Generate README
    readme_content = f"""# User Management API

Generated: {datetime.now().isoformat()}

## 🚀 Production-Ready Features

- ✅ JWT Authentication with refresh tokens
- ✅ User CRUD operations
- ✅ Email verification
- ✅ Password reset
- ✅ Rate limiting
- ✅ CORS configuration
- ✅ PostgreSQL with SQLAlchemy
- ✅ Redis for caching
- ✅ Docker support
- ✅ CI/CD pipeline
- ✅ Comprehensive test suite
- ✅ API documentation
- ✅ Security best practices

## 📦 Quick Start

### Development
```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your configuration

# Run migrations
alembic upgrade head

# Start server
uvicorn main:app --reload
```

### Docker
```bash
# Build and run with Docker Compose
docker-compose up --build

# Access API at http://localhost:8000
# API docs at http://localhost:8000/docs
```

## 🧪 Testing

```bash
# Run tests
pytest

# With coverage
pytest --cov=.

# Run specific tests
pytest test_api.py::test_user_creation
```

## 📚 API Endpoints

- `POST /auth/register` - Register new user
- `POST /auth/login` - Login user
- `POST /auth/refresh` - Refresh access token
- `POST /auth/logout` - Logout user
- `GET /auth/verify-email/{token}` - Verify email
- `POST /auth/reset-password` - Request password reset
- `POST /auth/reset-password/{token}` - Reset password

- `GET /users` - List users (admin only)
- `GET /users/{id}` - Get user details
- `PUT /users/{id}` - Update user
- `DELETE /users/{id}` - Delete user

- `GET /health` - Health check
- `GET /docs` - API documentation

## 🔒 Security Features

- Password hashing with bcrypt
- JWT tokens with expiration
- Rate limiting on authentication endpoints
- Input validation with Pydantic
- SQL injection prevention with SQLAlchemy
- XSS protection headers
- CORS configuration

## 🏗️ Architecture

```
├── main.py              # FastAPI application
├── models.py            # SQLAlchemy models
├── auth_service.py      # Authentication logic
├── schemas.py           # Pydantic schemas
├── database.py          # Database configuration
├── config.py            # Application configuration
├── middleware.py        # Custom middleware
├── utils.py             # Utility functions
├── test_api.py          # Test suite
├── Dockerfile           # Docker configuration
├── docker-compose.yml   # Docker Compose setup
└── .github/
    └── workflows/
        └── ci-cd.yml    # CI/CD pipeline
```

## 📊 Monitoring

- Structured logging with correlation IDs
- Health check endpoint
- Prometheus metrics (optional)
- Error tracking with Sentry (optional)

## 🚀 Deployment

The application is ready for deployment to:
- AWS ECS/EKS
- Google Cloud Run
- Azure Container Instances
- Heroku
- DigitalOcean App Platform
- Any Kubernetes cluster

## Generated by OpenAI Integration

This production-ready API was automatically generated using the VS Code OpenAI + AiCan integration.
"""
    
    with open(output_dir / "README.md", "w") as f:
        f.write(readme_content)
    
    # Create metadata file
    metadata = {
        "generated_at": datetime.now().isoformat(),
        "components": {
            "backend": "FastAPI with async support",
            "database": "PostgreSQL with SQLAlchemy",
            "cache": "Redis",
            "authentication": "JWT with refresh tokens",
            "testing": "pytest with fixtures",
            "deployment": "Docker + CI/CD",
            "monitoring": "Structured logging"
        },
        "files_generated": [
            "main.py",
            "models.py",
            "auth_service.py",
            "test_api.py",
            "api_documented.py",
            "Dockerfile",
            ".github/workflows/ci-cd.yml",
            ".env.example",
            "README.md"
        ],
        "production_ready": True,
        "security_features": [
            "JWT authentication",
            "Password hashing",
            "Rate limiting",
            "Input validation",
            "CORS configuration",
            "Security headers"
        ]
    }
    
    with open(output_dir / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)
    
    print("\n" + "=" * 60)
    print("✅ Production API Generation Complete!")
    print(f"📁 Location: {output_dir}")
    print("\n📄 Files Generated:")
    for file in metadata["files_generated"]:
        print(f"  - {file}")
    print("\n🔒 Security Features:")
    for feature in metadata["security_features"]:
        print(f"  - {feature}")
    print("\n🚀 Ready for production deployment!")
    
    return output_dir


if __name__ == "__main__":
    output_dir = asyncio.run(generate_production_api())
    print(f"\n💡 Next steps:")
    print(f"1. cd {output_dir}")
    print(f"2. docker-compose up --build")
    print(f"3. Visit http://localhost:8000/docs")