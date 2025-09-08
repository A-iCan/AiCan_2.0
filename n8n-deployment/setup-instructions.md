# n8n Setup Instructions for AiCan

## Overview
This deployment package contains everything needed to run n8n for AiCan workflow automation.

## Prerequisites
- Docker and Docker Compose (recommended)
- OR: Node.js 18+ for local installation
- PostgreSQL database
- Redis (optional but recommended)

## Quick Start with Docker

1. Install Docker Desktop from https://www.docker.com/products/docker-desktop/

2. Navigate to the deployment directory:
   ```bash
   cd n8n-deployment
   ```

3. Run the deployment script:
   ```bash
   ./deploy.sh
   ```

4. Access n8n at http://localhost:5678
   - Username: admin
   - Password: aican-n8n-2024!

## Alternative: Local Installation

If Docker is not available, you can install n8n locally:

```bash
# Install n8n globally
npm install -g n8n

# Set environment variables
export N8N_ENCRYPTION_KEY=$(cat .encryption_key)
export DB_TYPE=sqlite
export N8N_USER_FOLDER=./n8n-data

# Start n8n
n8n start
```

## Configuration

### Environment Variables
Edit `.env` file to configure:
- API keys for integrations
- Database credentials
- AiCan API endpoints

### Initial Workflows

Two starter workflows are included:

1. **AiCan Core Integration** (`workflows/aican-core-integration.json`)
   - Webhook endpoint for AiCan agents
   - Routes requests to appropriate handlers
   - Integrates with Tu Agent for approvals

2. **Data Synchronization** (`workflows/data-sync-workflow.json`)
   - Scheduled sync between Notion and AiCan
   - Transforms and validates data
   - Error handling and notifications

## Importing Workflows

1. Access n8n UI at http://localhost:5678
2. Go to Workflows → Import from File
3. Select workflow JSON files from `workflows/` directory
4. Configure credentials for each integration

## Setting Up Integrations

### Claude AI Integration
1. Add Claude API credentials in n8n
2. Create custom node (if needed) from `custom-nodes/`

### Notion Integration
1. Create Notion integration at https://www.notion.so/my-integrations
2. Add API key to n8n credentials
3. Share databases with your integration

### AiCan/Tu Agent Integration
1. Update `.env` with API endpoints
2. Configure webhook URLs in AiCan system

## Monitoring

### Health Check
```bash
docker-compose ps
```

### View Logs
```bash
docker-compose logs -f n8n
```

### Backup
```bash
docker exec aican_n8n_postgres pg_dump -U n8n n8n > backup/n8n_backup.sql
```

## Troubleshooting

### Port Already in Use
Change the port in `docker-compose.yml`:
```yaml
ports:
  - "5679:5678"  # Change to different port
```

### Database Connection Issues
Ensure PostgreSQL is running:
```bash
docker-compose logs postgres
```

### Memory Issues
Increase Docker memory allocation in Docker Desktop settings.

## Next Steps

1. Import and activate workflows
2. Configure credentials for all integrations
3. Test webhook endpoints
4. Set up monitoring dashboards
5. Configure backup automation

## Support

For issues specific to:
- n8n: https://community.n8n.io/
- AiCan integration: Contact Tu Agent
- Docker setup: Check docker-compose logs
