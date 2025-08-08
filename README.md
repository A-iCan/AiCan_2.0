# 🎵 Vietnamese Lullaby Notion Subpage System

Intelligent content organization system that automatically creates Notion subpages for long research content and toggle summaries with AI-powered Vietnamese cultural expertise.

## 🚀 Quick Start in VSCode

### 1. Open in VSCode
```bash
code vietnamese-lullaby.code-workspace
```

### 2. Install Dependencies
- Press `Ctrl+Shift+P` → "Tasks: Run Task" → "🎵 Setup Vietnamese Lullaby Environment"
- Or run: `python3 -m pip install -r requirements.txt`

### 3. Configure Environment
- Copy `.env.template` to `.env`
- Add your Notion API token and database ID
- Optional: Add OpenAI API key for AI summaries

### 4. Debug and Test
- Press **F5** to debug the main system
- Use debug configurations in Run panel

## 📋 Features

### 🤖 Smart Content Analysis
- **Word count analysis** (>1500 words → subpage, <1500 → toggle)
- **Content type detection** (cultural, technical, research, general)
- **Complexity scoring** based on vocabulary and structure
- **Key topic extraction** from titles and headings

### 📖 Intelligent Organization
- **Long content (>1500 words)**: Creates detailed subpage + toggle summary on main page
- **Short content (<1500 words)**: Creates toggle block directly on main page
- **AI-powered summaries** with Vietnamese cultural expertise
- **Beautiful formatting** with callouts, dividers, and metadata

### 🎯 Vietnamese Cultural Expertise
- **Specialized AI prompts** for ethnomusicology and Vietnamese cultural analysis
- **Cultural keyword detection** (lullaby, traditional, vietnamese, ru, hát, etc.)
- **Regional analysis** support (Northern, Southern, Central Vietnam)
- **Academic tone** suitable for research and cultural documentation

## 💻 VSCode Integration

### Debug Configurations (F5)
- **🎵 Debug Notion Integration**: Main system debugging
- **🧪 Run Tests**: Execute test suite
- **🚀 Deploy System**: Deploy to production
- **📊 Generate Templates**: Create API templates

### Available Tasks (Ctrl+Shift+P → Tasks)
- **🎵 Setup Vietnamese Lullaby Environment**: Install dependencies
- **🧪 Run All Tests**: Execute comprehensive test suite  
- **🚀 Deploy Notion System**: Deploy system components
- **📝 Generate API Templates**: Create Notion API templates
- **🔍 Lint Code**: Check code quality
- **📊 Health Check**: Verify system status

## 📊 Usage Examples

### Processing Long Research Content
```python
from notion_subpage_organizer import NotionSubpageOrganizer

organizer = NotionSubpageOrganizer()

# Long cultural analysis (>1500 words)
result = await organizer.process_long_content_integration(
    content=long_research_content,
    title="Vietnamese Lullaby Regional Analysis", 
    main_page_id="your_notion_page_id"
)
# → Creates subpage + toggle summary with AI analysis
```

### Processing Short Content
```python
# Short content (<1500 words)  
result = await organizer.process_long_content_integration(
    content=short_analysis,
    title="Quick Cultural Notes",
    main_page_id="your_notion_page_id"
)
# → Creates toggle block directly on page
```

## 🔧 System Components

- **`notion_subpage_organizer.py`**: Main orchestrator with smart content analysis
- **`ContentAnalyzer`**: Analyzes content type, complexity, and organization strategy
- **`AISummarizer`**: Generates AI summaries with Vietnamese cultural expertise
- **`NotionSubpageOrganizer`**: Manages Notion API integration and page creation

## 📈 Content Analysis Features

### Automatic Detection
- **Cultural content**: Vietnamese lullabies, traditional music, folklore
- **Technical content**: Methodology, analysis, implementation guides
- **Research content**: Academic analysis, systematic reviews
- **General content**: Mixed or unspecified content types

### Smart Organization Rules
- **>1500 words OR high-complexity cultural**: Subpage + toggle
- **<1500 words**: Toggle block only
- **Cultural complexity scoring**: Based on cultural keywords and depth
- **Reading time estimation**: ~200 words per minute

## 🎨 Notion Formatting Features

### Subpage Structure
- **📊 Metadata callout**: Word count, reading time, content type
- **Structured content blocks**: Headings, paragraphs, proper formatting
- **🏷️ Key topics callout**: Extracted topics and themes
- **Rich text formatting**: Bold, italic, proper Notion styling

### Toggle Summaries
- **📝 AI-generated summaries**: 250-300 words with cultural expertise
- **📖 Action callouts**: Links to full subpages with reading metrics
- **Visual hierarchy**: Emojis, colors, structured layout
- **Collapsible organization**: Clean main page appearance

## 🧪 Testing and Validation

Run comprehensive tests:
```bash
python3 test_notion_subpage_system.py
```

Or use VSCode tasks for integrated testing experience.

## 📚 Documentation

- **API Templates**: See `notion_api_payloads.json` for exact Notion API structures
- **Integration Guide**: Step-by-step implementation in `notion_integration_guide.md`  
- **Examples**: Sample implementations in `claude_integration_example.py`

## 🎯 Perfect for Vietnamese Lullaby Research

This system is specifically designed for Vietnamese cultural research with:
- **Ethnomusicology expertise** in AI summarization
- **Cultural keyword recognition** for proper content categorization
- **Academic formatting** suitable for research documentation
- **Bilingual support** for Vietnamese cultural content
- **Regional analysis** capabilities for different Vietnamese regions

Ready to organize your Vietnamese lullaby research with intelligent automation! 🎵
