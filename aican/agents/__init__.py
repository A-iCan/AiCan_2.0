# AiCan 2.0 Environment Configuration Template
# Copy this file to .env and set your actual values.
# Never commit your real .env to version control. 

# Core System Configuration
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO

# API Keys (Required for AI features)
OPENAI_API_KEY=sk-your-openai-api-key-here
ANTHROPIC_API_KEY=your-anthropic-api-key-here

# Notion Integration (Optional)
NOTION_API_TOKEN=your_notion_integration_token_here
NOTION_DATABASE_ID=your_notion_database_id_here

# Security Configuration
SESSION_SECRET=your-64-char-minimum-session-secret-here
ENCRYPTION_KEY=your-encryption-key-here

# Database Configuration (Optional - defaults to SQLite)
DATABASE_URL=sqlite:///aican_state.db
REDIS_URL=redis://localhost:6379/0

# Monitoring and Observability
ENABLE_METRICS=true
METRICS_PORT=9090
ENABLE_TRACING=false

# Rate Limiting
RATE_LIMIT_REQUESTS=1000
RATE_LIMIT_WINDOW_SECONDS=3600

# File Upload Configuration
MAX_FILE_SIZE_MB=100
ALLOWED_FILE_TYPES=.txt,.py,.json,.yaml,.yml,.md

# CORS Configuration
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000,http://localhost:8004

# Performance Tuning
MAX_CONCURRENT_WORKFLOWS=10
WORKFLOW_TIMEOUT_SECONDS=3600
AGENT_TIMEOUT_SECONDS=300

# Feature Flags
ENABLE_KARAOKE_FEATURES=true
ENABLE_EMAIL_AUTOMATION=false
ENABLE_VIETNAMESE_SUPPORT=true
ENABLE_AUTONOMOUS_IMPROVEMENTS=true

# Production Settings (Set to false/0 in production)
ENABLE_DEBUG_ENDPOINTS=true
ENABLE_TEST_ROUTES=true