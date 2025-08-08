#!/bin/bash

# AiCan Autonomous Agent Deployment Script
# Deploys all agents to run autonomously with service discovery, monitoring, and auto-scaling

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
DEPLOYMENT_MODE=${1:-docker}  # docker, kubernetes, or local
ENVIRONMENT=${2:-development}  # development, staging, or production
MONITORING=${3:-enabled}       # enabled or disabled

echo -e "${BLUE}🚀 AiCan Autonomous Agent Deployment${NC}"
echo -e "${BLUE}=====================================${NC}"
echo -e "Mode: ${YELLOW}$DEPLOYMENT_MODE${NC}"
echo -e "Environment: ${YELLOW}$ENVIRONMENT${NC}"
echo -e "Monitoring: ${YELLOW}$MONITORING${NC}"
echo ""

# Function to check prerequisites
check_prerequisites() {
    echo -e "${BLUE}Checking prerequisites...${NC}"
    
    # Check Docker
    if [[ "$DEPLOYMENT_MODE" == "docker" ]] || [[ "$DEPLOYMENT_MODE" == "kubernetes" ]]; then
        if ! command -v docker &> /dev/null; then
            echo -e "${RED}❌ Docker is not installed${NC}"
            exit 1
        fi
        echo -e "${GREEN}✓ Docker found${NC}"
    fi
    
    # Check Docker Compose
    if [[ "$DEPLOYMENT_MODE" == "docker" ]]; then
        if ! command -v docker-compose &> /dev/null; then
            echo -e "${RED}❌ Docker Compose is not installed${NC}"
            exit 1
        fi
        echo -e "${GREEN}✓ Docker Compose found${NC}"
    fi
    
    # Check Python
    if [[ "$DEPLOYMENT_MODE" == "local" ]]; then
        if ! command -v python3 &> /dev/null; then
            echo -e "${RED}❌ Python 3 is not installed${NC}"
            exit 1
        fi
        echo -e "${GREEN}✓ Python 3 found${NC}"
    fi
}

# Function to build Docker images
build_docker_images() {
    echo -e "\n${BLUE}Building Docker images...${NC}"
    
    # Build agent image
    echo -e "${YELLOW}Building agent image...${NC}"
    docker build -t aican/agent:latest -f docker/Dockerfile.agent .
    
    # Build manager image
    echo -e "${YELLOW}Building manager image...${NC}"
    docker build -t aican/manager:latest -f docker/Dockerfile.manager .
    
    echo -e "${GREEN}✓ Docker images built successfully${NC}"
}

# Function to deploy with Docker Compose
deploy_docker() {
    echo -e "\n${BLUE}Deploying with Docker Compose...${NC}"
    
    # Build images
    build_docker_images
    
    # Set up environment
    export COMPOSE_PROJECT_NAME=aican-agents
    
    # Deploy based on profile
    if [[ "$MONITORING" == "enabled" ]]; then
        echo -e "${YELLOW}Starting agents with monitoring...${NC}"
        docker-compose -f docker-compose.autonomous.yml --profile monitoring up -d
    else
        echo -e "${YELLOW}Starting agents...${NC}"
        docker-compose -f docker-compose.autonomous.yml up -d
    fi
    
    # Wait for services to be ready
    echo -e "${YELLOW}Waiting for services to be ready...${NC}"
    sleep 15
    
    # Check health
    check_docker_health
    
    echo -e "${GREEN}✓ Docker deployment complete${NC}"
}

# Function to check Docker deployment health
check_docker_health() {
    echo -e "\n${BLUE}Checking service health...${NC}"
    
    # Check Redis
    if docker-compose -f docker-compose.autonomous.yml exec -T redis redis-cli ping &> /dev/null; then
        echo -e "${GREEN}✓ Redis is healthy${NC}"
    else
        echo -e "${YELLOW}⚠️  Redis not ready yet${NC}"
    fi
    
    # Check key services
    for port in 8000 8001 8002 8003; do
        if curl -s -f http://localhost:$port/health > /dev/null 2>&1; then
            echo -e "${GREEN}✓ Service on port $port is healthy${NC}"
        else
            echo -e "${YELLOW}⚠️  Service on port $port starting up...${NC}"
        fi
    done
}

# Function to deploy locally
deploy_local() {
    echo -e "\n${BLUE}Deploying locally...${NC}"
    
    # Install dependencies
    echo -e "${YELLOW}Installing dependencies...${NC}"
    pip install aioredis fastapi uvicorn psutil prometheus-client
    
    # Start Redis if available
    if command -v redis-server &> /dev/null; then
        if ! pgrep -x "redis-server" > /dev/null; then
            echo -e "${YELLOW}Starting Redis...${NC}"
            redis-server --daemonize yes
        fi
    else
        echo -e "${YELLOW}Redis not found, agents will use in-memory storage${NC}"
    fi
    
    # Start agent manager
    echo -e "${YELLOW}Starting agents locally...${NC}"
    python scripts/start-agents.py --agents research code data testing &
    
    echo -e "${GREEN}✓ Local deployment started${NC}"
    echo -e "${YELLOW}Agents are running in background${NC}"
}

# Function to show deployment info
show_deployment_info() {
    echo -e "\n${BLUE}Deployment Information${NC}"
    echo -e "${BLUE}=====================${NC}"
    
    if [[ "$DEPLOYMENT_MODE" == "docker" ]]; then
        echo -e "\n${GREEN}Services available at:${NC}"
        echo -e "  Agent Manager API: ${YELLOW}http://localhost:8000${NC}"
        echo -e "  Research Agent: ${YELLOW}http://localhost:8001${NC}"
        echo -e "  Code Agent: ${YELLOW}http://localhost:8002${NC}"
        echo -e "  Data Agent: ${YELLOW}http://localhost:8003${NC}"
        echo -e "  Testing Agent: ${YELLOW}http://localhost:8004${NC}"
        
        if [[ "$MONITORING" == "enabled" ]]; then
            echo -e "\n${GREEN}Monitoring:${NC}"
            echo -e "  Prometheus: ${YELLOW}http://localhost:9090${NC}"
            echo -e "  Grafana: ${YELLOW}http://localhost:3000${NC} (admin/admin)"
        fi
        
        echo -e "\n${GREEN}Useful commands:${NC}"
        echo -e "  View logs: ${YELLOW}docker-compose -f docker-compose.autonomous.yml logs -f${NC}"
        echo -e "  Stop all: ${YELLOW}docker-compose -f docker-compose.autonomous.yml down${NC}"
        echo -e "  Check status: ${YELLOW}python scripts/agent-cli.py status${NC}"
        
    elif [[ "$DEPLOYMENT_MODE" == "local" ]]; then
        echo -e "\n${GREEN}Local deployment:${NC}"
        echo -e "  Agents running in background"
        echo -e "  Check status: ${YELLOW}python scripts/agent-cli.py status${NC}"
        echo -e "  Stop agents: ${YELLOW}pkill -f start-agents${NC}"
    fi
    
    echo -e "\n${GREEN}Quick test:${NC}"
    echo -e "  ${YELLOW}python scripts/agent-cli.py status${NC}"
    echo -e "  ${YELLOW}python scripts/agent-cli.py task research 'Test task'${NC}"
}

# Main deployment flow
main() {
    echo -e "${BLUE}Starting AiCan Autonomous Agent Deployment...${NC}\n"
    
    # Check prerequisites
    check_prerequisites
    
    # Deploy based on mode
    case $DEPLOYMENT_MODE in
        docker)
            deploy_docker
            ;;
        local)
            deploy_local
            ;;
        *)
            echo -e "${RED}❌ Invalid deployment mode: $DEPLOYMENT_MODE${NC}"
            echo -e "Valid modes: docker, local"
            exit 1
            ;;
    esac
    
    # Show deployment information
    show_deployment_info
    
    echo -e "\n${GREEN}🎉 AiCan Autonomous Agents deployed successfully!${NC}"
}

# Run main function
main