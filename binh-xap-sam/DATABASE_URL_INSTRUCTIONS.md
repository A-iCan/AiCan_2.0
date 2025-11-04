## 📋 DATABASE_URL Setup Instructions (Render.com)

**Purpose:** Unblock behavioral validation tests (currently 2/6 passing)  
**Impact:** Enables full license lifecycle testing  
**Timeline:** 5 minutes (existing DB) or 10 minutes (new DB)

---

### Option 1: Use Existing Database (5 minutes)

**Steps:**
1. Visit: https://render.com/dashboard
2. Click on your PostgreSQL database
3. Navigate to "Connections" section
4. Copy the connection string

**Format:**
```
postgresql://user:password@host:5432/database
```

**Example:**
```
postgresql://aican_user:abc123xyz@dpg-abc123.oregon-postgres.render.com:5432/aican_read
```

**Add to environment:**
```bash
# In /Users/nguythe/DevAge/apps/read/.env.local
echo 'DATABASE_URL="postgresql://user:pass@host:5432/db"' >> .env.local

# Or export in terminal:
export DATABASE_URL="postgresql://user:pass@host:5432/db"
```

---

### Option 2: Create New Database (10 minutes)

**Steps:**
1. Visit: https://render.com/dashboard
2. Click "+ New" button
3. Select "PostgreSQL"
4. Fill in form:
   - **Name:** `aican-read-db`
   - **Database:** `aican_read`
   - **User:** `aican_user`
   - **Region:** Oregon (US West) or closest
   - **Plan:** Free (for testing) or Starter ($7/mo)
5. Click "Create Database"
6. Wait ~5 minutes for provisioning
7. Copy connection string from "Connections" section

**After creation:**
```bash
export DATABASE_URL="<connection-string-from-render>"
bash /Users/nguythe/DevAge/projects/AiCan_Read/scripts/behavioral-validation.sh
```

---

### Expected Results After Adding DATABASE_URL

**Before (Current):**
- Tests Passed: 2/6 (33.3%)
- Blockers: DATABASE_URL, test suite

**After (Expected):**
- Tests Passed: 4-5/6 (67-83%)
- Unblocked: PostgreSQL connectivity, migrations
- Remaining: Minor test assertion fixes

---

### Quick Test

**After setting DATABASE_URL:**
```bash
# Test connection:
psql "$DATABASE_URL" -c "SELECT 1"

# Should output: "1" (confirming connection)
```

---

**Status:** Instructions documented  
**Action:** Get DATABASE_URL when ready to test full validation
