# Enhanced Schema Integration Guide

## Overview
This guide explains how to integrate the enhanced AI Studio schema with Terminal/router flows and Notion automation. The enhanced schema preserves all existing flight search functionality while adding `ops` and `notion` blocks for automation.

## Key Improvements
✅ **Terminal Integration**: Router fallback detection and test result tracking
✅ **Notion Automation**: Changelog entries, queue normalization, and Mermaid diagrams
✅ **Parse-Safe Mermaid**: Proper diagram syntax with embed URL generation
✅ **88/88 Compliance**: Test result integration with compliance tracking

## Files Added/Modified

### 1. Enhanced Schema
- **File**: `schemas/google_ai_studio_enhanced_schema.json`
- **Purpose**: Complete JSON schema for AI Studio with ops/notion blocks
- **Usage**: Copy-paste into Google AI Studio `responseSchema`

### 2. Enhanced Model Router
- **File**: `scripts/model_router.mjs` (modified)
- **Enhancement**: Added `ops.router` output with fallback detection
- **Output**: Route plan now includes structured ops data

### 3. Notion Integration
- **Files**:
  - `scripts/notion_enhanced_integration.mjs` (full version with @notionhq/client)
  - `scripts/notion_enhanced_integration_simple.mjs` (no dependencies)
- **Purpose**: Process AI Studio responses and execute Notion actions

### 4. Enhanced Prompts
- **File**: `prompts/ai_studio_enhanced_prompt.md`
- **Purpose**: Instructions for AI Studio to populate ops/notion blocks

## Implementation Steps

### Step 1: Update Google AI Studio

1. **Replace your schema** with the enhanced version:
```bash
cat schemas/google_ai_studio_enhanced_schema.json
```

2. **Add this line to your prompt**:
```text
Also fill ops (router/tests/latency) and notion (actions + mermaid). For notion.mermaid.diagram, output a parse-safe Mermaid flowchart TD (no newline inside node labels; use <br/> for line breaks). Provide a working embedUrl for mermaid.ink.
```

3. **Keep existing configuration**:
```javascript
responseMimeType: "application/json"
responseSchema: [enhanced_schema_here]
```

### Step 2: Test Router Integration

```bash
# Test unknown task type fallback
node scripts/model_router.mjs '{"type":"unknown_task_type","query":"test"}'

# Expected output:
Route Plan: gpt5 → gemini_pro (fallback to general_research)

# Check route_plan.json for ops block:
{
  "ops": {
    "router": {
      "usedRoute": "gpt5 → gemini_pro",
      "fallbackUsed": true,
      "stdoutNote": " (fallback to general_research)"
    }
  }
}
```

### Step 3: Test Notion Integration

```bash
# Process enhanced AI Studio response
node scripts/notion_enhanced_integration_simple.mjs examples/enhanced_ai_studio_response.json

# Expected output:
🚀 Processing Enhanced AI Studio Response...
🔀 Router Operations: Route Used: perplexity → gemini_pro → gpt5
🧪 Test Results: Results: 88/88 (100.0%) Status: ✅ Compliant
📝 Notion Actions: 3 actions executed
🎨 Mermaid Diagram: ✅ Validated
✅ Enhanced Integration Complete
```

## Schema Structure

### Original Flight Search Fields (Preserved)
- `searchPlan`: Trip planning with arrival/departure windows
- `flights`: Flight results with pricing and routing
- `healthAdvisory`: CDC/Timatic references
- `consultantNotes`: Expert insights

### New Enhancement Blocks

#### `ops` Block - Terminal/SRE Integration
```json
{
  "ops": {
    "router": {
      "usedRoute": "gpt5 → gemini_pro",
      "fallbackUsed": false,
      "stdoutNote": ""
    },
    "tests": {
      "suite": "88/88_edge_case_compliance",
      "passed": 88,
      "total": 88,
      "timestamp": "2025-09-04T06:58:29.437Z"
    },
    "latencyMs": 1250,
    "warnings": ["SFO construction may cause delays"]
  }
}
```

#### `notion` Block - Automation Actions
```json
{
  "notion": {
    "actions": [
      "normalizeQueue",
      "createChangelogEntry",
      "standupSummary"
    ],
    "db": {
      "builtAppsPageId": "abc123",
      "changelogDbId": "xyz789"
    },
    "mermaid": {
      "diagram": "flowchart TD ...",
      "embedUrl": "https://mermaid.ink/svg/...",
      "lint": {
        "status": "ok",
        "message": "Diagram syntax validated"
      }
    }
  }
}
```

## Notion Actions Available

| Action | Purpose | Output |
|--------|---------|--------|
| `normalizeQueue` | Process flight results into standard format | `artifacts/normalized_flight_queue.json` |
| `createChangelogEntry` | Log system updates and improvements | `artifacts/changelog_entries.json` |
| `standupSummary` | Generate team status summary | `artifacts/standup_summary.json` |
| `linkSourceApp` | Reference Built Apps database | Notion page relationship |
| `enrichBuildTask` | Add context to development tasks | Enhanced task properties |
| `appendAcceptanceCriteria` | Add requirements to features | Updated acceptance criteria |

## Mermaid Diagram Guidelines

### ✅ Parse-Safe Format
```mermaid
flowchart TD subgraph AiCan["AiCan Fly"] FS[Flight Search] end
```

### ❌ Avoid (Causes Parse Errors)
```mermaid
flowchart TD
subgraph AiCan["AiCan
Fly"]
FS[Flight
Search]
end
```

**Rules**:
- Keep `flowchart TD` on one line
- No raw `\n` inside `[labels]`
- Use `<br/>` for line breaks if needed
- Test with the validation in integration script

## Generated Files

The enhanced integration creates these artifact files:

```
artifacts/
├── router_ops_log.json          # Router operation history
├── compliance_tracking.json     # 88/88 test compliance
├── normalized_flight_queue.json # Processed flight results
├── changelog_entries.json       # System change log
├── standup_summary.json         # Team status summaries
├── mermaid_diagram.md           # Latest Mermaid diagram
└── processing_summary.json      # Integration status
```

## Error Handling

### Common Issues
1. **Missing ops/notion blocks**: Integration handles gracefully
2. **Invalid Mermaid syntax**: Validation reports specific errors
3. **Unknown Notion actions**: Logged as warnings, don't break flow
4. **Missing environment variables**: Falls back to demo values

### Debug Commands
```bash
# Check router output
node scripts/model_router.mjs '{"type":"flight_search_analysis","query":"debug"}'

# Validate Mermaid diagram
node -e "
const fs = require('fs');
const response = JSON.parse(fs.readFileSync('examples/enhanced_ai_studio_response.json'));
console.log('Diagram valid:', !response.notion.mermaid.diagram.includes('[') ||
  !response.notion.mermaid.diagram.split('[').some(p => p.includes(']') && p.split(']')[0].includes('\n')));
"

# Test individual Notion actions
node scripts/notion_enhanced_integration_simple.mjs examples/enhanced_ai_studio_response.json
```

## Integration Benefits

### For Terminal/SRE Teams
- **Router fallback detection**: Know when unknown tasks use general_research
- **Test compliance tracking**: Monitor 88/88 status over time
- **Latency monitoring**: Track response time performance
- **Warning aggregation**: Collect system warnings centrally

### For Notion Teams
- **Automated documentation**: Changelog entries from AI responses
- **Visual workflows**: Parse-safe Mermaid diagrams with embed URLs
- **Queue management**: Normalized flight data for processing
- **Status reporting**: Standup summaries with metrics

### For Development Teams
- **Consistent data format**: Structured ops output for monitoring
- **Validation built-in**: Mermaid diagram syntax checking
- **Error recovery**: Graceful handling of missing data
- **Artifact generation**: Persistent logs and summaries

## Production Deployment

### Environment Variables
```bash
export NOTION_TOKEN="secret_..."                    # For real Notion integration
export NOTION_BUILT_APPS_DB_ID="database_id_here"   # Built Apps database
export NOTION_CHANGELOG_DB_ID="database_id_here"    # Changelog database
```

### Integration Flow
```
AI Studio Response → Enhanced Integration → Multiple Outputs:
├── Terminal: Router logs + test compliance
├── Notion: Changelog + diagrams + actions
└── Artifacts: JSON logs + summaries
```

The enhanced schema maintains full backward compatibility while adding powerful automation capabilities for Terminal operations and Notion workflow management.

## Testing

Run the complete test suite to verify integration:

```bash
# Test Model Router enhancement
node scripts/model_router.mjs '{"type":"unknown_test","query":"integration test"}'

# Test enhanced integration
node scripts/notion_enhanced_integration_simple.mjs examples/enhanced_ai_studio_response.json

# Verify 88/88 compliance still works
python3 test_comprehensive_88_edge_cases.py
```

Expected result: All tests pass with enhanced ops output captured in artifacts.
