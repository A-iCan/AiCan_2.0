#!/usr/bin/env python3
"""
MAX JULES DISPATCH - BSX APP (Binh Xap Sam AI Guide)
Agent: Cursor 2 supporting Claude Code 2
Target: Fix all issues, enhance features, validate app
Capacity: 300 sessions/day available
Authority: SOP v24.1 with AUTO_CREATE_PR mode
"""

import json
import requests
import time
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
SOURCE_REPO = "sources/github/A-iCan/AiCan_2.0"

print("=" * 80)
print("MAX JULES DISPATCH - BSX APP IMPROVEMENTS")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print(f"Target: Binh Xap Sam AI Guide")
print(f"Supporting: Claude Code 2")
print(f"Capacity: 300 sessions/day")
print()

# BSX App Improvement Tasks
bsx_tasks = [
    # PHASE 1: CLEANUP (P0 - Critical)
    {
        "id": "BSX-001",
        "priority": "P0",
        "title": "Remove Stale Files - Fix 10 TypeScript Errors",
        "prompt": """BSX APP CLEANUP - Remove Stale Files

Location: blackjack-multiplayer-ais/binh-xap-sam/

Task: Remove stale files causing 10 TypeScript errors

Files to DELETE (not part of BSX app):
1. debug_hard18.ts (blackjack import, wrong location)
2. revised-import-route.ts (Next.js server, wrong project)
3. track-b-dashboard-component.tsx (recharts, wrong project)
4. track-b-revenue-api.ts (Next.js + pg, wrong project)
5. track-c-license-service.ts (pg database, wrong project)
6. track-c-refund-webhook.ts (Next.js + pg, wrong project)
7. verify_monetization_kpis.ts (wrong project)

Verification:
1. Remove all files listed above
2. Run: npx tsc --noEmit
3. Verify: 0 TypeScript errors
4. Create PR with cleanup results

Expected: 10 → 0 TypeScript errors
"""
    },
    
    # PHASE 2: FUNCTIONAL TESTING (P0 - Critical)
    {
        "id": "BSX-002",
        "priority": "P0",
        "title": "Add Automated Tests - Verify AI Functionality",
        "prompt": """BSX APP TESTING - Automated Test Suite

Location: blackjack-multiplayer-ais/binh-xap-sam/

Task: Create comprehensive test suite for BSX app

Tests to Implement:
1. Unit tests for geminiService.ts
2. Component tests for App.tsx
3. Integration test for camera capture flow
4. Mock Gemini API response test
5. Error handling tests (bad image, API failure)

Framework: Vitest + React Testing Library

Test Coverage Required:
- geminiService.ts: 100%
- App.tsx: 80%+
- Components: 80%+

Create:
1. tests/geminiService.test.ts
2. tests/App.test.tsx
3. tests/components/*.test.tsx
4. vitest.config.ts
5. package.json: Add test scripts

Verification:
- Run: npm test
- All tests pass
- Coverage report generated

Expected: Comprehensive test suite with >80% coverage
"""
    },
    
    # PHASE 3: ERROR HANDLING (P1 - High)
    {
        "id": "BSX-003",
        "priority": "P1",
        "title": "Add Robust Error Handling - Gemini API Failures",
        "prompt": """BSX APP ERROR HANDLING - Production Robustness

Location: blackjack-multiplayer-ais/binh-xap-sam/services/geminiService.ts

Task: Add comprehensive error handling for production

Error Scenarios to Handle:
1. API key invalid/expired (401/403)
2. Quota exceeded (429)
3. Network timeout (timeout after 30s)
4. Invalid image format
5. Gemini API internal error (500)
6. Rate limiting
7. Malformed response

Implementation:
1. Add retry logic (exponential backoff, max 3 retries)
2. User-friendly error messages
3. Fallback behavior (show helpful guidance)
4. Error logging for debugging
5. TypeScript error types

Create:
1. services/errorHandler.ts
2. types/errors.ts
3. Update geminiService.ts with error handling
4. Add error UI components

Verification:
- Test each error scenario
- Verify user-friendly messages
- Check retry logic works

Expected: Production-grade error handling with retry and logging
"""
    },
    
    # PHASE 4: PERFORMANCE (P1 - High)
    {
        "id": "BSX-004",
        "priority": "P1",
        "title": "Add Loading States and Performance Optimization",
        "prompt": """BSX APP PERFORMANCE - UX Optimization

Location: blackjack-multiplayer-ais/binh-xap-sam/

Task: Optimize performance and loading states

Optimizations:
1. Add progress indicators (0% → 100% during AI analysis)
2. Optimize image compression before sending to Gemini
3. Add request caching (same image = cached result)
4. Lazy load components
5. Code splitting for faster initial load
6. Service worker for offline capability

Implementation:
1. Add loading progress component with percentage
2. Image compression utility (reduce size before API call)
3. LocalStorage cache for analysis results
4. React.lazy for component splitting
5. vite-plugin-pwa for service worker

Verification:
- Measure: Initial load time
- Measure: AI analysis time
- Test: Offline functionality
- Test: Cache hit rate

Expected: <2s initial load, <5s AI analysis, offline support
"""
    },
    
    # PHASE 5: FEATURES (P2 - Medium)
    {
        "id": "BSX-005",
        "priority": "P2",
        "title": "Add Analysis History - Save Past Results",
        "prompt": """BSX APP FEATURE - Analysis History

Location: blackjack-multiplayer-ais/binh-xap-sam/

Task: Add history feature to save and review past analyses

Features:
1. Save each analysis to IndexedDB
2. View history list (last 50 analyses)
3. Review past hand arrangements
4. Compare different strategies
5. Export history to JSON
6. Clear history button

Implementation:
1. Create services/historyService.ts (IndexedDB wrapper)
2. Create components/HistoryView.tsx
3. Add history button to main UI
4. Add timestamp and metadata to each save
5. Implement search/filter in history

Storage:
- Use IndexedDB (browser-native, no backend needed)
- Store: image, analysis result, timestamp, metadata
- Limit: 50 most recent (auto-delete older)

Expected: Full history feature with 50-item capacity
"""
    },
    
    # PHASE 6: DEPLOYMENT (P2 - Medium)
    {
        "id": "BSX-006",
        "priority": "P2",
        "title": "Production Deployment Configuration - Vercel Ready",
        "prompt": """BSX APP DEPLOYMENT - Vercel Configuration

Location: blackjack-multiplayer-ais/binh-xap-sam/

Task: Configure for Vercel deployment

Create:
1. vercel.json - Deployment configuration
2. .env.example - Template for environment variables
3. README_DEPLOYMENT.md - Deployment guide
4. Environment variable validation
5. Production build optimization

vercel.json Requirements:
- Build command: npm run build
- Output directory: dist
- Environment variables: GEMINI_API_KEY
- Rewrites for SPA routing
- Headers for security (CSP, CORS)

Deployment Guide:
1. Fork repository
2. Connect to Vercel
3. Add GEMINI_API_KEY secret
4. Deploy from main branch
5. Configure custom domain (optional)

Security:
- Add Content Security Policy
- Environment variable validation
- API key obfuscation in client
- Rate limiting recommendations

Expected: One-click Vercel deployment ready
"""
    },
    
    # PHASE 7: MOBILE OPTIMIZATION (P2 - Medium)
    {
        "id": "BSX-007",
        "priority": "P2",
        "title": "Mobile Responsiveness - Touch Optimization",
        "prompt": """BSX APP MOBILE - Touch and Responsive Design

Location: blackjack-multiplayer-ais/binh-xap-sam/

Task: Optimize for mobile devices

Mobile Enhancements:
1. Touch-friendly buttons (min 44x44px)
2. Responsive layout (sm/md/lg breakpoints)
3. Camera permission handling (iOS/Android)
4. Landscape mode optimization (card viewing)
5. Pull-to-refresh for re-analysis
6. Haptic feedback (vibration on capture)
7. Install as PWA (Add to Home Screen)

Implementation:
1. Update App.tsx with responsive classes
2. Add touch event handlers
3. Implement PWA manifest.json
4. Add iOS meta tags (viewport, apple-touch-icon)
5. Service worker for offline mode
6. Test on iOS Safari and Android Chrome

Testing Checklist:
- iPhone: Camera access, capture, analysis
- Android: Camera access, capture, analysis
- Tablet: Landscape mode works
- PWA: Install and launch works

Expected: Full mobile-optimized experience with PWA support
"""
    },
    
    # PHASE 8: ANALYTICS (P2 - Medium)
    {
        "id": "BSX-008",
        "priority": "P2",
        "title": "Add Analytics - Track Usage and Success Rate",
        "prompt": """BSX APP ANALYTICS - Usage Tracking

Location: blackjack-multiplayer-ais/binh-xap-sam/

Task: Add privacy-friendly analytics

Metrics to Track:
1. Page views
2. Camera vs Screen capture usage
3. Analysis requests (success/failure rate)
4. Average response time
5. Error types and frequency
6. User retention (return visits)

Implementation:
1. Create services/analyticsService.ts
2. Use Google Analytics 4 OR Plausible (privacy-friendly)
3. Track events: capture, analyze, error
4. Measure: response_time, success_rate
5. Dashboard: View metrics in admin panel

Privacy:
- No PII collection
- Anonymized user IDs
- GDPR compliant
- Cookie consent banner
- Opt-out option

Events:
- 'card_capture': {method: 'camera'|'screen'}
- 'analysis_start': {timestamp}
- 'analysis_success': {response_time_ms}
- 'analysis_error': {error_type}

Expected: Privacy-friendly analytics with key metrics
"""
    },
    
    # PHASE 9: MULTI-LANGUAGE (P2 - Medium)
    {
        "id": "BSX-009",
        "priority": "P2",
        "title": "Add Vietnamese Language Support - i18n",
        "prompt": """BSX APP INTERNATIONALIZATION - Vietnamese + English

Location: blackjack-multiplayer-ais/binh-xap-sam/

Task: Add multi-language support (Vietnamese + English)

Languages:
1. English (default)
2. Vietnamese (Tiếng Việt)

Implementation:
1. Install react-i18next
2. Create locales/en.json (English translations)
3. Create locales/vi.json (Vietnamese translations)
4. Add language toggle button (flag icons)
5. Persist language preference (localStorage)
6. Update all UI strings to use i18n

Translations Required:
- App title: "Binh Xap Sam AI Guide" / "Hướng Dẫn Bình Xập Xám AI"
- Buttons: "Use Camera" / "Dùng Camera", etc.
- Analysis results headers
- Error messages
- Strategy reasoning (Gemini prompt in Vietnamese)

Gemini Bilingual:
- Detect language preference
- Send Vietnamese prompt if vi selected
- Parse Vietnamese card names (Át, Già, Đàm, etc.)

Expected: Full bilingual support with language toggle
"""
    },
    
    # PHASE 10: ADVANCED FEATURES (P2 - Medium)
    {
        "id": "BSX-010",
        "priority": "P2",
        "title": "Add Manual Card Input - Text Entry Alternative",
        "prompt": """BSX APP FEATURE - Manual Card Entry

Location: blackjack-multiplayer-ais/binh-xap-sam/

Task: Add manual card input as alternative to camera

Feature: Text-based card entry for users who prefer typing

Implementation:
1. Create ManualCardInput component (already exists, enhance it)
2. Card input format: "AS KH QD..." (13 cards space-separated)
3. Validation: Exactly 13 cards, valid ranks/suits
4. Visual card preview (show cards as entered)
5. Submit button (sends to AI analysis)
6. Example cards button (pre-fill test hand)

UI Design:
- Large text input field
- Real-time validation (red for errors, green for valid)
- Card counter: "X/13 cards"
- Visual card grid preview
- Format helper: "Enter cards like: AS KH QD 10C..."

Validation Rules:
- Ranks: 2-9, T, J, Q, K, A
- Suits: S, H, C, D
- No duplicates (deck check)
- Exactly 13 cards

Expected: Full manual input mode as camera alternative
"""
    },
]

print(f"Total BSX tasks prepared: {len(bsx_tasks)}")
print()
print("Task Breakdown by Priority:")
print(f"  P0 (Critical): {len([t for t in bsx_tasks if t['priority'] == 'P0'])}")
print(f"  P1 (High):     {len([t for t in bsx_tasks if t['priority'] == 'P1'])}")
print(f"  P2 (Medium):   {len([t for t in bsx_tasks if t['priority'] == 'P2'])}")
print()

# Dispatch to Jules
print("=" * 80)
print("DISPATCHING TO JULES BOT")
print("=" * 80)
print()

session_ids = []
failed = 0
success = 0

for task in bsx_tasks:
    task_id = task['id']
    priority = task['priority']
    title = task['title']
    prompt = task['prompt']
    
    print(f"[{task_id}] {priority} - {title[:60]}")
    print(f"  Dispatching...", end=" ", flush=True)
    
    payload = {
        "prompt": prompt,
        "title": f"[BSX] {task_id}: {title}",
        "sourceContext": {
            "source": SOURCE_REPO,
            "githubRepoContext": {
                "startingBranch": "main"
            }
        },
        "automationMode": "AUTO_CREATE_PR"  # Critical for capturing results
    }
    
    try:
        response = requests.post(
            "https://jules.googleapis.com/v1alpha/sessions",
            headers={
                "Content-Type": "application/json",
                "X-Goog-Api-Key": API_KEY
            },
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            session_name = data.get('name', '')
            if session_name:
                session_id = session_name.replace('sessions/', '')
                session_ids.append({
                    "task_id": task_id,
                    "session_id": session_id,
                    "title": title,
                    "priority": priority
                })
                success += 1
                print(f"✅ {session_id}")
            else:
                print(f"❌ No session ID")
                failed += 1
        else:
            print(f"❌ HTTP {response.status_code}")
            if response.status_code == 429:
                print(f"     Rate limited - waiting 60s...")
                time.sleep(60)
            failed += 1
            
    except Exception as e:
        print(f"❌ {str(e)[:50]}")
        failed += 1
    
    # Rate limit: 0.5s between requests
    time.sleep(0.5)
    print()

print("=" * 80)
print("DISPATCH COMPLETE")
print("=" * 80)
print()
print(f"✅ Successful: {success}/{len(bsx_tasks)}")
print(f"❌ Failed:     {failed}/{len(bsx_tasks)}")
print()

if session_ids:
    print("Jules Sessions Created:")
    for session in session_ids:
        print(f"  [{session['task_id']}] {session['priority']} - {session['session_id']}")
    print()
    
    # Save manifest
    manifest = {
        "dispatch_timestamp": datetime.now(timezone.utc).isoformat(),
        "app": "Binh Xap Sam AI Guide",
        "agent": "Cursor 2",
        "supporting": "Claude Code 2",
        "total_tasks": len(bsx_tasks),
        "successful": success,
        "failed": failed,
        "sessions": session_ids
    }
    
    with open('jules_bsx_dispatch_manifest.json', 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print(f"📋 Manifest saved: jules_bsx_dispatch_manifest.json")
    print()

print("Next Steps:")
print("  1. Monitor GitHub for Pull Requests (Jules will create them)")
print("  2. Each PR contains implementation for one task")
print("  3. Review and merge PRs as they arrive")
print("  4. PRs will arrive in 5-15 minutes")
print()
print(f"Expected PRs: {success} (one per successful dispatch)")
print()
print("Monitor command:")
print("  gh pr list -R A-iCan/AiCan_2.0 --author app/google-labs-jules")
print()

