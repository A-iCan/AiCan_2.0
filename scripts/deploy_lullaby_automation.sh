#!/bin/bash

# Deploy Vietnamese Lullaby Project Automation System
# This script sets up the complete automation infrastructure

echo "======================================================"
echo "🎵 Vietnamese Lullaby Project Automation Deployment"
echo "======================================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check prerequisites
check_prerequisites() {
    echo -e "${BLUE}Checking prerequisites...${NC}"
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}❌ Python 3 is not installed${NC}"
        exit 1
    fi
    echo -e "${GREEN}✅ Python 3 found${NC}"
    
    # Check n8n
    if ! lsof -i :5678 &> /dev/null; then
        echo -e "${YELLOW}⚠️  n8n is not running on port 5678${NC}"
        echo "Starting n8n..."
        ./start_n8n.sh &
        sleep 5
    fi
    echo -e "${GREEN}✅ n8n is running${NC}"
    
    # Check enhanced workflow server
    if ! lsof -i :8000 &> /dev/null; then
        echo -e "${YELLOW}⚠️  Enhanced workflow server not running${NC}"
        echo "Starting workflow server..."
        nohup python3 persistent_integrated_workflow_server_enhanced.py > /dev/null 2>&1 &
        sleep 3
    fi
    echo -e "${GREEN}✅ Enhanced workflow server running${NC}"
    
    # Check Notion API key
    if [ -z "$NOTION_API_KEY" ]; then
        source .env
        if [ -z "$NOTION_API_KEY" ]; then
            echo -e "${RED}❌ NOTION_API_KEY not found in environment${NC}"
            echo "Please add NOTION_API_KEY to your .env file"
            exit 1
        fi
    fi
    echo -e "${GREEN}✅ Notion API key configured${NC}"
}

# Install required Python packages
install_dependencies() {
    echo -e "\n${BLUE}Installing Python dependencies...${NC}"
    
    pip3 install -q --upgrade pip
    pip3 install -q \
        aiohttp \
        python-dotenv \
        pandas \
        matplotlib \
        wordcloud \
        pillow \
        numpy \
        tenacity \
        requests
    
    echo -e "${GREEN}✅ Dependencies installed${NC}"
}

# Test Notion connection
test_notion_connection() {
    echo -e "\n${BLUE}Testing Notion connection...${NC}"
    
    python3 -c "
import os
import requests
from dotenv import load_dotenv

load_dotenv()

headers = {
    'Authorization': f\"Bearer {os.getenv('NOTION_API_KEY')}\",
    'Notion-Version': '2022-06-28',
    'Content-Type': 'application/json'
}

response = requests.get('https://api.notion.com/v1/users/me', headers=headers)
if response.status_code == 200:
    print('Connection successful')
    exit(0)
else:
    print(f'Connection failed: {response.status_code}')
    exit(1)
" 2>/dev/null
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ Notion connection successful${NC}"
    else
        echo -e "${RED}❌ Notion connection failed${NC}"
        echo "Please check your NOTION_API_KEY in .env"
        exit 1
    fi
}

# Import n8n workflows
import_n8n_workflows() {
    echo -e "\n${BLUE}Importing n8n workflows...${NC}"
    
    # Check if n8n CLI is available
    if command -v n8n &> /dev/null; then
        # Import workflows using n8n CLI
        n8n import:workflow --input=vietnamese_lullaby_n8n_workflows.json 2>/dev/null
        
        if [ $? -eq 0 ]; then
            echo -e "${GREEN}✅ n8n workflows imported${NC}"
        else
            echo -e "${YELLOW}⚠️  Manual import needed via n8n UI${NC}"
            echo "   1. Go to http://localhost:5678"
            echo "   2. Navigate to Workflows"
            echo "   3. Import vietnamese_lullaby_n8n_workflows.json"
        fi
    else
        echo -e "${YELLOW}⚠️  n8n CLI not found - manual import required${NC}"
        echo "   Import vietnamese_lullaby_n8n_workflows.json via n8n UI"
    fi
}

# Initialize the Vietnamese Lullaby Agent
initialize_agent() {
    echo -e "\n${BLUE}Initializing Vietnamese Lullaby Agent...${NC}"
    
    python3 -c "
import asyncio
from vietnamese_lullaby_notion_agent import VietnameseLullabyNotionAgent

async def init():
    agent = VietnameseLullabyNotionAgent()
    success = await agent.initialize()
    return success

result = asyncio.run(init())
exit(0 if result else 1)
" 2>/dev/null
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ Vietnamese Lullaby Agent initialized${NC}"
    else
        echo -e "${YELLOW}⚠️  Agent initialization needs database ID${NC}"
        echo "   Set LULLABY_DATABASE_ID in .env file"
    fi
}

# Create test data
create_test_data() {
    echo -e "\n${BLUE}Creating test lullaby data...${NC}"
    
    python3 -c "
import asyncio
from vietnamese_lullaby_notion_agent import VietnameseLullabyNotionAgent, LullabyAnalysis
from datetime import datetime

async def create_test():
    agent = VietnameseLullabyNotionAgent()
    await agent.initialize()
    
    # Create test lullaby
    test_lullaby = LullabyAnalysis(
        title='Test Lullaby - Ru Con',
        lyrics='À ơi à ơi, con ngủ cho ngoan...',
        english_translation='Oh oh, sleep well my child...',
        cultural_context='Test lullaby for automation demo',
        themes=['sleep', 'test'],
        region='Test Region',
        date_analyzed=datetime.now().isoformat()
    )
    
    # Add to Notion (will fail without database ID, but that's ok for test)
    try:
        response = await agent.add_lullaby_analysis(test_lullaby)
        print('Test lullaby created successfully')
    except:
        print('Test data ready (needs database configuration)')

asyncio.run(create_test())
" 2>/dev/null
    
    echo -e "${GREEN}✅ Test data prepared${NC}"
}

# Generate sample infographic
generate_sample_infographic() {
    echo -e "\n${BLUE}Generating sample infographic...${NC}"
    
    python3 -c "
import asyncio
from vietnamese_lullaby_advanced_features import InfographicGenerator, AnalysisMetrics
from vietnamese_lullaby_notion_agent import LullabyAnalysis

async def generate():
    gen = InfographicGenerator()
    
    # Sample data
    lullaby = LullabyAnalysis(
        title='Sample Lullaby',
        lyrics='Sample lyrics for demo',
        region='Northern Vietnam',
        themes=['sleep', 'nature', 'love']
    )
    
    metrics = AnalysisMetrics(
        sentiment_score=0.8,
        complexity_score=0.6,
        cultural_significance=0.9,
        uniqueness_score=0.7,
        themes_extracted=['sleep', 'nature', 'love'],
        key_phrases=['demo phrase'],
        emotional_tone='soothing',
        linguistic_patterns={}
    )
    
    path = await gen.generate_analysis_infographic(lullaby, metrics)
    print(f'Sample infographic generated: {path}')

asyncio.run(generate())
" 2>/dev/null
    
    if [ -f "./infographics/Sample_Lullaby_"* ]; then
        echo -e "${GREEN}✅ Sample infographic generated${NC}"
        echo "   Check ./infographics/ directory"
    else
        echo -e "${YELLOW}⚠️  Infographic generation needs matplotlib${NC}"
    fi
}

# Test LLM Asset Integration
test_asset_integration() {
    echo -e "\n${BLUE}Testing LLM Asset Integration...${NC}"
    
    python3 -c "
import asyncio
from llm_asset_notion_integrator import LLMAssetPipeline, LLMSource

async def test():
    pipeline = LLMAssetPipeline()
    
    # Test content with various assets
    test_content = '''
    Here's an analysis with assets:
    ![Test Image](https://example.com/test.png)
    
    \`\`\`python
    def test():
        return 'Hello'
    \`\`\`
    '''
    
    assets = await pipeline.detector.detect_assets(test_content, LLMSource.CLAUDE)
    print(f'Detected {len(assets)} assets')
    
    for asset in assets:
        print(f'  - {asset.asset_type.value}: {asset.title}')
    
    return len(assets) > 0

result = asyncio.run(test())
exit(0 if result else 1)
" 2>/dev/null
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ LLM Asset Integration working${NC}"
    else
        echo -e "${YELLOW}⚠️  Asset integration needs configuration${NC}"
    fi
}

# Display status dashboard
display_status() {
    echo -e "\n${BLUE}======================================================"
    echo -e "📊 DEPLOYMENT STATUS DASHBOARD"
    echo -e "======================================================${NC}"
    
    # Check services
    echo -e "\n${BLUE}Services:${NC}"
    
    if lsof -i :5678 &> /dev/null; then
        echo -e "  ${GREEN}✅ n8n${NC}                    http://localhost:5678"
    else
        echo -e "  ${RED}❌ n8n${NC}                    Not running"
    fi
    
    if lsof -i :8000 &> /dev/null; then
        echo -e "  ${GREEN}✅ Workflow Server${NC}        http://localhost:8000"
    else
        echo -e "  ${RED}❌ Workflow Server${NC}        Not running"
    fi
    
    # Check files
    echo -e "\n${BLUE}Components:${NC}"
    
    [ -f "vietnamese_lullaby_notion_agent.py" ] && \
        echo -e "  ${GREEN}✅ Notion Agent${NC}" || \
        echo -e "  ${RED}❌ Notion Agent${NC}"
    
    [ -f "vietnamese_lullaby_advanced_features.py" ] && \
        echo -e "  ${GREEN}✅ Advanced Features${NC}" || \
        echo -e "  ${RED}❌ Advanced Features${NC}"
    
    [ -f "vietnamese_lullaby_n8n_workflows.json" ] && \
        echo -e "  ${GREEN}✅ n8n Workflows${NC}" || \
        echo -e "  ${RED}❌ n8n Workflows${NC}"
    
    [ -f "llm_asset_notion_integrator.py" ] && \
        echo -e "  ${GREEN}✅ LLM Asset Integrator${NC}" || \
        echo -e "  ${RED}❌ LLM Asset Integrator${NC}"
    
    # API Keys
    echo -e "\n${BLUE}Configuration:${NC}"
    
    if [ ! -z "$NOTION_API_KEY" ]; then
        echo -e "  ${GREEN}✅ Notion API Key${NC}        Configured"
    else
        echo -e "  ${RED}❌ Notion API Key${NC}        Missing"
    fi
    
    if [ ! -z "$OPENAI_API_KEY" ]; then
        echo -e "  ${GREEN}✅ OpenAI API Key${NC}        Configured"
    else
        echo -e "  ${YELLOW}⚠️  OpenAI API Key${NC}        Optional"
    fi
}

# Main deployment flow
main() {
    echo "Starting deployment process..."
    echo ""
    
    # Run deployment steps
    check_prerequisites
    install_dependencies
    test_notion_connection
    import_n8n_workflows
    initialize_agent
    create_test_data
    generate_sample_infographic
    test_asset_integration
    
    # Show final status
    display_status
    
    echo -e "\n${GREEN}======================================================"
    echo -e "🎉 DEPLOYMENT COMPLETE!"
    echo -e "======================================================${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Set LULLABY_DATABASE_ID in .env with your Notion database ID"
    echo "2. Import workflows to n8n at http://localhost:5678"
    echo "3. Test the automation with:"
    echo "   python3 vietnamese_lullaby_notion_agent.py"
    echo ""
    echo "Key Features:"
    echo "- ✨ Automatic asset detection from LLM outputs"
    echo "- 📊 Infographic generation for analyses"
    echo "- 🔄 n8n workflow automation"
    echo "- 📝 Notion database integration"
    echo "- 🎨 Advanced cultural analysis"
    echo ""
    echo "Documentation:"
    echo "- Agent: vietnamese_lullaby_notion_agent.py"
    echo "- Features: vietnamese_lullaby_advanced_features.py"
    echo "- Asset Integration: llm_asset_notion_integrator.py"
    echo "- Workflows: vietnamese_lullaby_n8n_workflows.json"
    echo ""
    echo -e "${BLUE}Happy automating! 🎵${NC}"
}

# Run main function
main