#!/usr/bin/env python3
"""
AiCan Demo Package Builder
Creates a complete demo package with app, runs, screenshots, and documentation
"""

import os
import sys
import json
import shutil
import hashlib
import zipfile
from pathlib import Path
from datetime import datetime
from typing import List, Optional

def calculate_sha256(filepath: Path) -> str:
    """Calculate SHA256 checksum of a file"""
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def create_requirements_txt(output_dir: Path) -> Path:
    """Create requirements.txt file for the demo"""
    requirements = [
        "streamlit>=1.48.0",
        "pydantic>=2.7",
        "pydantic-settings>=2.3", 
        "httpx>=0.27",
        "tenacity>=8.2",
        "structlog>=24.1",
        "opentelemetry-sdk>=1.26",
        "opentelemetry-exporter-otlp>=1.26",
        "prometheus-client>=0.20",
        "pytest>=8.2",
        "pytest-cov>=5.0",
        "pytest-asyncio>=0.23"
    ]
    
    req_file = output_dir / "requirements.txt"
    with open(req_file, 'w') as f:
        f.write("# AiCan 2.0 Demo Requirements\n")
        f.write("# Install with: pip install -r requirements.txt\n\n")
        for req in requirements:
            f.write(f"{req}\n")
    
    return req_file

def create_env_example(output_dir: Path) -> Path:
    """Create .env.example file"""
    env_content = """# AiCan 2.0 Demo Environment Configuration
# Copy this file to .env and set your values

# OpenAI Configuration (optional - demo works without)
OPENAI_API_KEY=sk-your-openai-api-key-here
OPENAI_MODEL=gpt-4o

# AiCan Configuration
AICAN_LOG_LEVEL=INFO
AICAN_ENVIRONMENT=demo

# Streamlit Configuration
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_ADDRESS=localhost
"""
    
    env_file = output_dir / ".env.example"
    with open(env_file, 'w') as f:
        f.write(env_content)
    
    return env_file

def create_demo_readme(output_dir: Path) -> Path:
    """Create README.md for the demo package"""
    readme_content = """# AiCan 2.0 Demo Package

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
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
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
"""
    
    readme_file = output_dir / "README.md"
    with open(readme_file, 'w') as f:
        f.write(readme_content)
    
    return readme_file

def create_dummy_screenshots(screenshots_dir: Path) -> List[Path]:
    """Create placeholder screenshot files (would be replaced with actual screenshots)"""
    screenshots = []
    screenshot_info = [
        ("demo_flow_1.png", "Main workflow interface"),
        ("demo_flow_2.png", "Agent execution in progress"),
        ("demo_flow_3.png", "Completed workflow results"),
        ("workflow_diagram.png", "10-80-10 workflow visualization")
    ]
    
    for filename, description in screenshot_info:
        screenshot_path = screenshots_dir / filename
        # Create a simple text file as placeholder (in real demo, these would be actual PNG files)
        with open(screenshot_path, 'w') as f:
            f.write(f"# Screenshot Placeholder: {filename}\n")
            f.write(f"Description: {description}\n")
            f.write(f"Generated: {datetime.now().isoformat()}\n")
            f.write("\n# This would be an actual screenshot in the real demo package\n")
        screenshots.append(screenshot_path)
    
    return screenshots

def package_demo(source_dir: Path, output_dir: Path, version: str = "v3") -> Path:
    """Create complete demo package"""
    print(f"📦 Creating AiCan Demo Package {version}")
    
    # Create package directory
    package_name = f"AiCan_Demo_Package_{version}"
    package_dir = output_dir / package_name
    
    if package_dir.exists():
        shutil.rmtree(package_dir)
    package_dir.mkdir(parents=True)
    
    print(f"📁 Package directory: {package_dir}")
    
    # Copy app directory
    if (source_dir / "app").exists():
        shutil.copytree(source_dir / "app", package_dir / "app")
        print("✅ Copied app/")
    
    # Copy runs directory
    runs_src = source_dir / "runs"
    runs_dst = package_dir / "runs"
    if runs_src.exists():
        shutil.copytree(runs_src, runs_dst)
    else:
        runs_dst.mkdir()
    print("✅ Copied runs/")
    
    # Create or copy screenshots
    screenshots_src = source_dir / "screenshots"
    screenshots_dst = package_dir / "screenshots"
    if screenshots_src.exists():
        shutil.copytree(screenshots_src, screenshots_dst)
    else:
        screenshots_dst.mkdir()
        create_dummy_screenshots(screenshots_dst)
    print("✅ Created screenshots/")
    
    # Create scripts directory and copy this script
    scripts_dir = package_dir / "scripts"
    scripts_dir.mkdir()
    shutil.copy(__file__, scripts_dir / "package_demo.py")
    print("✅ Copied scripts/")
    
    # Create configuration files
    create_requirements_txt(package_dir)
    create_env_example(package_dir) 
    create_demo_readme(package_dir)
    print("✅ Created configuration files")
    
    # Create ZIP file
    zip_path = output_dir / f"{package_name}.zip"
    if zip_path.exists():
        zip_path.unlink()
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in package_dir.rglob('*'):
            if file_path.is_file():
                arc_path = file_path.relative_to(package_dir.parent)
                zipf.write(file_path, arc_path)
    
    # Calculate checksum
    checksum = calculate_sha256(zip_path)
    
    print(f"✅ Created ZIP: {zip_path}")
    print(f"📋 SHA256: {checksum}")
    print(f"📊 Size: {zip_path.stat().st_size / 1024 / 1024:.1f} MB")
    
    # Create checksum file
    checksum_file = output_dir / f"{package_name}.sha256"
    with open(checksum_file, 'w') as f:
        f.write(f"{checksum}  {zip_path.name}\n")
    
    print(f"✅ Package complete: {zip_path}")
    return zip_path

def main():
    """Main packaging function"""
    # Get script directory and repository root
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent
    
    # Output to repository root by default
    output_dir = repo_root
    
    if len(sys.argv) > 1:
        output_dir = Path(sys.argv[1])
    
    if len(sys.argv) > 2:
        version = sys.argv[2]
    else:
        version = "v3"
    
    print(f"🚀 AiCan Demo Package Builder")
    print(f"📂 Source: {repo_root}")
    print(f"📦 Output: {output_dir}")
    print(f"🏷️  Version: {version}")
    print("-" * 50)
    
    try:
        zip_path = package_demo(repo_root, output_dir, version)
        
        print("-" * 50)
        print("🎉 Package created successfully!")
        print(f"📥 Download: {zip_path}")
        print(f"💡 Run with: cd {zip_path.stem} && pip install -r requirements.txt && streamlit run app/app.py")
        
    except Exception as e:
        print(f"❌ Error creating package: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()