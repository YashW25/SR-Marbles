# 10_RELEASE.md — Release Checklist & Deployment Guide
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: Production Release, Deployment, Rollback, Monitoring  
> Last Updated: 2026-07-03

---

## Objective

Define the complete release process: pre-release validation, deployment procedure, post-deployment monitoring, rollback procedures, and acceptance criteria for every production release. Nothing goes to production without passing this checklist.

---

## Release Types

| Type | When | Branch | Process |
|------|------|--------|---------|
| **Hotfix** | Critical bug affecting prod | `fix/issue` → `main` | Express checklist |
| **Patch** | Minor bug fix, no feature | `fix/issue` → `main` | Standard checklist |
| **Minor** | New feature, backwards compatible | `feature/name` → `main` | Full checklist |
| **Major** | Breaking change or Phase upgrade | `phase-N/feature` → `main` | Extended checklist |

---

## Pre-Release Validation Checklist

### 1. Code Quality

- [ ] `npx tsc --noEmit` — Zero TypeScript errors
- [ ] `npm run lint` — Zero ESLint errors and zero warnings
- [ ] No `console.log` debugging statements left in production code
- [ ] No `TODO:` comments left without a BACKLOG.md entry
- [ ] No `any` types added (run: `grep -r ": any" src/`)
- [ ] No direct `process.env` in route handlers (use Config object)
- [ ] No secrets hardcoded in any file
- [ ] All new functions have JSDoc comments

### 2. Test Suite

- [ ] `npm run test:run` — All unit tests pass
- [ ] `npm run test:coverage` — Coverage thresholds met
- [ ] `npm run test:integration` — All API tests pass
- [ ] `npm run test:e2e` — All E2E tests pass (on Chromium + Firefox)
- [ ] AI regression tests pass (Phase 4+): `python validate_all_images.py`
- [ ] No tests skipped without documented reason

### 3. Build Validation

- [ ] `npm run build` — Production build succeeds with zero errors
- [ ] Build output: zero TypeScript errors
- [ ] Build output: zero ESLint errors
- [ ] Bundle size within limits: `< 250KB` gzipped JS
- [ ] No missing environment variable warnings in build output
- [ ] All tile texture image paths resolve correctly

### 4. Environment Variables

Verify all required env vars are set in production Netlify dashboard:

**Required** (app will fail without these):
- [ ] `WHATSAPP_NUMBER` — business WhatsApp number(s)
- [ ] `OPENWA_API_URL` — OpenWA server URL
- [ ] `OPENWA_API_KEY` — OpenWA API key
- [ ] `OPENWA_SESSION_ID` — OpenWA session ID

**Optional** (queue disabled if missing):
- [ ] `NEXT_PUBLIC_SUPABASE_URL` — Supabase project URL
- [ ] `NEXT_PUBLIC_SUPABASE_ANON_KEY` — Supabase anon key
- [ ] `SUPABASE_SERVICE_ROLE_KEY` — Supabase service role key (**NEVER in client code**)

**Verify**: `Config` object logs no "missing required variable" warnings on startup.

### 5. Static Assets

- [ ] `public/extracted/catalog.json` is present and valid JSON
- [ ] All tile texture images in `public/extracted/` are present
- [ ] No image 404s in catalog page (verify via screen agent)
- [ ] `public/favicon.ico` present
- [ ] `public/icon.png` present
- [ ] `robots.txt` accessible at `/robots.txt`
- [ ] `sitemap.xml` accessible at `/sitemap.xml`

### 6. SEO Validation

- [ ] Home page title tag present and describes the business
- [ ] Home page meta description is compelling (< 160 chars)
- [ ] Open Graph tags present (`og:title`, `og:description`, `og:image`)
- [ ] JSON-LD `LocalBusiness` schema present on home page
- [ ] All catalog product pages have unique titles and descriptions
- [ ] `sitemap.xml` includes all `/catalog/[slug]` URLs
- [ ] `robots.txt` allows crawling of all public pages

### 7. Performance Audit

- [ ] Run Lighthouse on home page: score > 85 mobile
- [ ] Run Lighthouse on `/catalog`: score > 85 mobile
- [ ] Run Lighthouse on `/visualizer`: score > 75 mobile (canvas apps score lower)
- [ ] LCP < 2.5s on home page
- [ ] CLS < 0.1 on home page
- [ ] No render-blocking resources

### 8. Functional Testing (Screen Agent Verification)

Run the Screen Agent across all pages:

**Home page (`/`)**:
- [ ] Page loads without errors
- [ ] Hero section renders correctly
- [ ] Navigation links work
- [ ] Info cards visible
- [ ] Contact form submits successfully
- [ ] No console errors

**Catalog (`/catalog`)**:
- [ ] Tile grid loads completely
- [ ] All tile images load (no 404s)
- [ ] Search works
- [ ] Filters work
- [ ] Pagination works
- [ ] Clicking a tile opens product page

**Product page (`/catalog/[slug]`)**:
- [ ] Tile details display correctly
- [ ] Enquiry button opens modal
- [ ] Enquiry form submission works (test with real mobile)
- [ ] Success message displays

**Visualizer (`/visualizer`)**:
- [ ] Upload prompt displays
- [ ] Image upload works (use image from `dummy images/`)
- [ ] Polygon drawing works
- [ ] Tile selection renders in polygon
- [ ] Scale slider works
- [ ] Rotation slider works
- [ ] Canvas zoom works
- [ ] Download button works
- [ ] No console errors

**Mobile (375px)**:
- [ ] All pages usable on mobile
- [ ] Visualizer canvas fills screen width
- [ ] Navigation accessible (hamburger menu if applicable)
- [ ] Forms submittable on mobile keyboard

### 9. API Verification

Test each endpoint with a real HTTP request:

```bash
# Test enquiry endpoint (replace with real values)
curl -X POST https://www.srmarbles.in/api/enquiry \
  -H "Content-Type: application/json" \
  -d '{
    "tile": {"id": "TEST-001", "name": "Test", "size": "600x600mm", "finish": "Polished", "catalog": "Test"},
    "contact": {"name": "Test User", "mobile": "9999999999", "address": "Test, Bhusawal"},
    "productLink": "https://www.srmarbles.in/catalog/test"
  }'
# Expected: {"success": true, "method": "queue" or "direct"}

# Test contact endpoint
curl -X POST https://www.srmarbles.in/api/contact \
  -H "Content-Type: application/json" \
  -d '{"name": "Test", "mobile": "9999999999", "message": "Test message from deployment check"}'
# Expected: {"success": true}
```

- [ ] `/api/enquiry` returns 200
- [ ] WhatsApp message received on business phone (manual verification)
- [ ] `/api/contact` returns 200
- [ ] WhatsApp contact notification received (manual verification)

### 10. Security Checks

- [ ] No API keys in client-side JavaScript bundle (check: `grep -r "OPENWA_API_KEY" .next/static/`)
- [ ] HTTPS enabled (Netlify enforces this by default)
- [ ] No `X-Powered-By: Next.js` header (obscures tech stack)
- [ ] Content-Security-Policy header set (if applicable)
- [ ] Input validation working: POST `/api/enquiry` with empty name → 400 response

### 11. Monitoring Readiness

- [ ] Supabase dashboard accessible and queue table visible
- [ ] Error monitoring service active (Sentry — Phase 2+)
- [ ] OpenWA session status: connected and active
- [ ] Business phone WhatsApp: messages from OpenWA visible

### 12. Brain Documentation

- [ ] `brain/CHANGELOG.md` entry added with all changes
- [ ] `brain/PROGRESS.md` updated (tasks marked complete)
- [ ] `brain/FILE_INDEX.md` updated with new/changed files
- [ ] `brain/STATE.json` updated (`lastUpdated`, module statuses)
- [ ] `brain/API.md` updated if any endpoints changed
- [ ] `brain/DATABASE.md` updated if schema changed
- [ ] Relevant `brain/work/0N_*.md` files updated

---

## Deployment Procedure

### Step 1: Prepare Release Branch
```bash
git checkout main
git pull origin main
git merge feature/your-feature --no-ff -m "feat: [feature name] for Phase N"
```

### Step 2: Tag the Release
```bash
git tag -a v1.X.X -m "Release v1.X.X — [brief description]"
git push origin main --tags
```

### Step 3: Deploy to Netlify
```bash
# Option A: Auto-deploy (if Netlify GitHub integration configured)
# Push to main triggers auto-deploy

# Option B: Manual deploy
netlify deploy --prod --dir=.next
```

### Step 4: Monitor Deployment
1. Watch Netlify build log for errors
2. Verify build completes successfully
3. Wait for deployment to propagate (< 2 minutes)

### Step 5: Post-Deploy Verification
1. Open production URL: https://www.srmarbles.in
2. Clear browser cache (`Ctrl+Shift+Del`)
3. Run through critical user flows:
   - Browse catalog
   - Visualize a tile
   - Submit an enquiry
4. Verify WhatsApp message received on business phone

---

## Rollback Procedure

### Immediate Rollback (< 5 minutes after deploy)
```bash
# Via Netlify dashboard
# Go to: Deploys → Previous successful deploy → "Publish deploy"
```

### Code Rollback
```bash
git revert HEAD  # Or specific commit
git push origin main
# Netlify will auto-deploy the reverted code
```

### Database Rollback (Schema Changes)
```bash
# Run the ROLLBACK SQL from the migration file
# Example:
# DROP TABLE IF EXISTS tiles;

# Update STATE.json schema version
# Update brain/DATABASE.md
```

---

## Post-Release Monitoring (First 24 Hours)

Actively monitor after every release:

| Time | Check |
|------|-------|
| 0-5 min | Netlify deploy success, site loads |
| 5-15 min | Browse site, test enquiry form manually |
| 15-60 min | Check Supabase message_queue for processing errors |
| 1-4 hours | Check for unusual traffic patterns |
| 24 hours | Verify normal WhatsApp delivery rate |
| 48 hours | Check Netlify Function logs for errors |

### Error Investigation
```bash
# Check Netlify Function logs
netlify functions:log

# Check Supabase failed messages
# In Supabase SQL editor:
SELECT * FROM message_queue WHERE status = 'FAILED' ORDER BY created_at DESC LIMIT 20;

# Check message retry stats
SELECT status, COUNT(*) FROM message_queue 
WHERE created_at > NOW() - INTERVAL '24 hours'
GROUP BY status;
```

---

## Release Notes Template

```markdown
## Release v1.X.X — [Feature Name]
**Date**: YYYY-MM-DD
**Phase**: Phase N
**Type**: Major | Minor | Patch | Hotfix

### What's New
- Feature 1: description
- Feature 2: description

### Bug Fixes
- Fix 1: description (closes DEBT-XXX)

### Technical Changes
- file.ts: what changed
- newfile.ts: what was added

### Configuration Changes
- New env var required: VARIABLE_NAME (see .env.example)

### Breaking Changes
- None | List breaking changes if any

### Upgrade Notes
- Steps needed by operator if any (e.g., run migration, copy new images)

### Validation
- All tests: ✅ PASS
- Lighthouse Mobile: 89 ✅
- Lighthouse Desktop: 96 ✅
- E2E tests: 8/8 PASS ✅
```

---

## Environment Promotion Flow

```
Developer machine (localhost:3000)
    │
    │  [Unit + Integration tests pass]
    │
    ▼
Feature branch preview (Netlify preview URL)
    │
    │  [Screen Agent verifies UI]
    │  [E2E tests against preview URL]
    │
    ▼
Production (www.srmarbles.in)
    │
    │  [Post-deploy manual verification]
    │  [API smoke tests]
    │  [WhatsApp delivery verification]
```

---

## Success Criteria

- [ ] All 12 pre-release checklist sections fully checked
- [ ] Zero errors in Netlify build log
- [ ] Zero console errors on any page in production
- [ ] WhatsApp notifications delivered within 60 seconds
- [ ] Lighthouse Mobile score > 85 on home page
- [ ] E2E tests pass on production URL
- [ ] Release notes written and stored in `brain/CHANGELOG.md`
- [ ] `brain/STATE.json` updated with release version

---

## Failure Conditions

- ❌ Release deployed without completing pre-release checklist
- ❌ TypeScript errors in production build (build should have failed)
- ❌ API keys visible in browser network tab or JavaScript bundle
- ❌ WhatsApp notifications not delivered after 5 minutes
- ❌ Any page shows blank/error in production
- ❌ `brain/CHANGELOG.md` not updated after release

---

## Performance Targets (Release Gate)

| Metric | Minimum (Gate) | Target |
|--------|---------------|--------|
| Lighthouse Mobile Score | 75 | 85 |
| Lighthouse Desktop Score | 85 | 95 |
| Build size (JS, gzipped) | < 300KB | < 250KB |
| API response (P95) | < 1000ms | < 500ms |
| E2E test pass rate | 100% | 100% |

> **Gate**: If any metric is below the Minimum, the release MUST be held until fixed.

---

## On-Call Contact (Business Operations)

| Contact | Role | For |
|---------|------|-----|
| Business owner | Operations | WhatsApp delivery issues |
| Developer | Technical | Code/deployment issues |
| Supabase support | Infrastructure | Database issues |
| Netlify support | Infrastructure | Deployment issues |
| OpenWA server host | Messaging | WhatsApp session issues |

---

## Hotfix Process

For critical production bugs (site down, WhatsApp not sending, data loss):

```bash
# 1. Create hotfix branch
git checkout -b fix/critical-bug-description main

# 2. Fix the bug
# 3. Run abbreviated checklist (prioritize):
#    - TypeScript compiles
#    - Affected test passes
#    - Build succeeds
#    - API test passes

# 4. Deploy immediately
git push origin fix/critical-bug-description
# Create PR, merge to main, Netlify auto-deploys

# 5. Verify fix in production within 15 minutes

# 6. Backfill full documentation after crisis resolved
```
