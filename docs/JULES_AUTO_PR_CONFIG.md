# Jules Auto-PR Configuration - Example Tasks

**Purpose:** Example tasks file for `dispatch_jules_auto_pr.py`  
**Format:** JSON array of task objects  
**SOP:** v24.1

---

## Example Tasks File (`jules_tasks_example.json`)

```json
[
  {
    "title": "Fix API endpoint routing - add fallback routes",
    "prompt": "The API endpoint /api/v1/arrangement/suggest returns HTTP 404. Health endpoint /api/health works. Add fallback routes without /api prefix (/v1/arrangement/suggest) to support both Vercel routing patterns. File: blackjack-multiplayer-ais/binh-xap-sam/api/server.ts"
  },
  {
    "title": "Add comprehensive error handling to load test script",
    "prompt": "Enhance blackjack-multiplayer-ais/binh-xap-sam/scripts/automated-load-test.js with better error handling for API failures, timeout handling, and retry logic. Document error patterns in results."
  },
  {
    "title": "Optimize Docker image sizes",
    "prompt": "Review all Dockerfiles in the repository and optimize image sizes using multi-stage builds, .dockerignore files, and layer caching. Document size reductions."
  },
  {
    "title": "Add TypeScript type definitions",
    "prompt": "Add comprehensive TypeScript type definitions for all API endpoints in blackjack-multiplayer-ais/binh-xap-sam/api/server.ts. Export types for frontend use."
  },
  {
    "title": "Implement rate limiting middleware",
    "prompt": "Create rate limiting middleware for API endpoints using Redis. Limit: 100 requests/minute per IP. File: blackjack-multiplayer-ais/binh-xap-sam/api/middleware/rateLimit.js"
  }
]
```

---

## Usage

```bash
# Create tasks file
cat > jules_tasks.json << 'EOF'
[
  {
    "title": "Task title (max 80 chars)",
    "prompt": "Detailed task instructions..."
  }
]
EOF

# Dispatch tasks with AUTO_CREATE_PR
python3 scripts/dispatch_jules_auto_pr.py \
  --repo A-iCan/AiCan_2.0 \
  --branch main \
  --tasks jules_tasks.json \
  --rate-limit 1.0
```

---

## Payload Structure

Each task will be dispatched with:

```json
{
  "prompt": "...",
  "title": "...",
  "sourceContext": {
    "source": "sources/github/A-iCan/AiCan_2.0",
    "githubRepoContext": {
      "startingBranch": "main"
    },
    "automationMode": "AUTO_CREATE_PR"
  }
}
```

---

**Document Created:** 2025-11-07T13:20:00Z  
**Correlation ID:** `cursor-1-jules-auto-pr-config-20251107T132000Z`  
**SOP Version:** v24.1

