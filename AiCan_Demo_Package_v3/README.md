# AiCan 2.0 Demo Package

A complete demonstration of the AiCan 2.0 agent workflow system with Streamlit interface.

## Features

- **10→80→10 Workflow**: Efficient project execution pattern
- **Intelligent Agents**: Specialized AI agents for each workflow phase
- **Autopilot Mode**: Automatic workflow execution
- **Run Management**: Save, view, and download workflow results
- **Interactive UI**: Modern Streamlit interface

## Quick Start

### 1. Setup Environment (Optional)
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Demo
```bash
streamlit run app/app.py
```

The demo will open in your browser at `http://localhost:8501`

## Optional Configuration

For live LLM integration, copy `.env.example` to `.env` and set your OpenAI API key:

```bash
cp .env.example .env
# Edit .env with your API key
export OPENAI_API_KEY=sk-...
export OPENAI_MODEL=gpt-4o
```

**Note**: The demo works perfectly without OpenAI - it includes intelligent offline agents.

## Workflow Phases

### 10% Ideation
- Quick brainstorming and concept generation
- Problem space analysis
- Objective identification

### 80% Execution (40% Planning + 40% Implementation)
- **Planning**: Detailed technical architecture and strategies
- **Implementation**: Core development and feature building

### 10% Review
- Quality assurance and validation
- Final testing and approval
- Production readiness assessment

## Demo Features

### Agents
- **Ideation Agent**: Creative concept generation
- **Planning Agent**: Strategic planning and architecture
- **Execution Agent**: Implementation and development
- **Review Agent**: Quality assurance and validation

### Modes
- **Manual Mode**: Step-by-step execution with user control
- **Autopilot Mode**: Automatic workflow execution

### Outputs
- Real-time progress tracking
- Detailed step results
- JSON export for analysis
- Run history and management

## Files Structure

```
demo_package/
├── app/
│   └── app.py              # Main Streamlit application
├── runs/
│   └── run_seed_example.json  # Example workflow run
├── screenshots/
│   ├── demo_flow_1.png     # Workflow demonstration
│   ├── demo_flow_2.png     # Agent execution
│   └── demo_flow_3.png     # Results view
├── scripts/
│   └── package_demo.py     # Demo packaging script
├── requirements.txt        # Python dependencies
├── .env.example           # Environment configuration template
└── README.md              # This file
```

## Technical Details

- **Framework**: Streamlit 1.48+ for web interface
- **Backend**: AiCan 2.0 agent system with async processing
- **Storage**: Local JSON files for workflow persistence
- **Architecture**: Modular agent design with standardized protocols

## Troubleshooting

### Port Already in Use
```bash
streamlit run app/app.py --server.port 8502
```

### Dependencies Issues
```bash
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

### Permission Issues
```bash
chmod +x app/app.py scripts/package_demo.py
```

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the workflow logs in the Streamlit interface  
3. Examine saved runs in the `runs/` directory
4. Verify all dependencies are installed correctly

## License

This demo is part of the AiCan 2.0 project. See LICENSE file for details.
