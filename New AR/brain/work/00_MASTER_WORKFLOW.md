# 00_MASTER_WORKFLOW.md — Autonomous Development Workflow
> **Brain / Work System** | AI Tile Visualization Platform  
> Version: 1.0.0 | Created: 2026-07-03 | Status: ACTIVE PROTOCOL

---

## Purpose

This file defines the **complete, mandatory autonomous development loop** that governs every feature implementation from inception to production quality. No feature is considered "done" after the first working commit. The loop runs until all acceptance criteria pass or a genuine blocker requires human input.

Every agent, developer, or AI system working on this project **must follow this workflow exactly**.

---

## Pre-Flight Checklist (Before Any Work Begins)

Before starting any feature or fix, verify:

- [ ] Read `brain/CONTEXT.md` — full project understanding
- [ ] Read `brain/STATE.json` — current phase, completed modules, open issues
- [ ] Read `brain/DECISIONS.md` — no decision already made must be re-litigated
- [ ] Read the relevant `brain/work/0N_*.md` file — acceptance criteria defined
- [ ] Read `brain/BACKLOG.md` — check if feature is already tracked
- [ ] Read `brain/RISKS.md` — check for relevant active risks
- [ ] Check `brain/FILE_INDEX.md` — understand which files are involved
- [ ] Check `brain/MODULES.md` — understand module ownership and dependencies

If any of the above are missing or outdated, update them before proceeding.

---

## THE 10-STEP AUTONOMOUS DEVELOPMENT LOOP

---

### STEP 1 — READ & UNDERSTAND

**Goal**: Build complete context before writing a single line of code.

Actions:
1. Read the full Project Brain (all files in `brain/`)
2. Read the relevant `brain/work/0N_*.md` for this feature
3. Read all source files related to the feature
4. Trace all dependencies of the feature
5. Identify all modules this feature will touch
6. Identify all APIs this feature will affect
7. Identify all database tables this feature will change
8. Identify all existing tests that may be affected
9. Identify all brain documents that will need updating after

Output: **Complete mental model of the system** — no surprises during implementation.

> ⛔ Do NOT begin implementation if understanding is incomplete. Ask for clarification first.

---

### STEP 2 — CREATE IMPLEMENTATION PLAN

**Goal**: Produce a written plan that a human can review before any code is written.

The plan must contain:

```markdown
## Implementation Plan: [Feature Name]
**Date**: YYYY-MM-DD
**Phase**: Phase N
**Work File**: brain/work/0N_FILENAME.md

### Files to Modify
- path/to/file.ts — reason for modification

### Files to Create  
- path/to/newfile.ts — purpose

### Files to Delete
- (if any)

### API Changes
- New endpoint: METHOD /api/route
- Modified endpoint: METHOD /api/route — what changes

### Database Changes
- New table: table_name
- New column: table.column
- New index: idx_name

### AI Model Changes
- (if applicable)

### State Changes
- Store: useXxxStore — new state fields or actions

### Component Changes
- Component name — what changes

### Risk Assessment
- Risk: description → Mitigation: approach

### Test Plan
- Unit: test description
- Integration: test description
- E2E: test description

### Brain Documents to Update After
- brain/API.md
- brain/DATABASE.md
- brain/CHANGELOG.md
- brain/FILE_INDEX.md
- brain/STATE.json
```

> ⛔ If the plan conflicts with any existing architectural decision in `brain/DECISIONS.md`, STOP. Log the conflict and resolve it before proceeding. Never silently override a previous decision.

---

### STEP 3 — IMPLEMENT

**Goal**: Write production-quality code following all standards.

Rules:
- Follow every rule in `brain/CODING_STANDARDS.md` — no exceptions
- Every new function must have a JSDoc comment
- Every new file must follow the folder and naming conventions
- Every TypeScript type must be explicitly declared — no `any`
- Every API route must have try/catch and typed responses
- Every store action must be typed
- Every component must have typed props interface
- Client secrets must NEVER appear in client-side code
- Log every meaningful action with `[ModuleName]` prefix

During implementation:
- Implement the smallest complete slice first
- Test each slice before moving to the next
- Keep commits focused and atomic
- Update `brain/PROGRESS.md` as tasks complete

---

### STEP 4 — BUILD VALIDATION

**Goal**: Confirm the application compiles cleanly with zero errors.

**Backend / Server checks**:
```bash
# TypeScript compilation
npx tsc --noEmit

# ESLint check
npm run lint

# Verify no import errors
# Check all env vars are referenced via Config object, not process.env directly
```

**Frontend checks**:
```bash
# Next.js build
npm run build

# Check build output for:
# - Zero TypeScript errors
# - Zero ESLint errors  
# - No missing module imports
# - No undefined references
# - No client/server boundary violations ("use client" where needed)
```

**Acceptance**: Build must complete with **zero errors and zero warnings**.

If errors exist:
1. Fix all TypeScript errors first
2. Fix all ESLint errors second
3. Rebuild and verify
4. Do not proceed to Step 5 with a broken build

---

### STEP 5 — AUTOMATED TESTS

**Goal**: All automated tests pass.

Execute in this order:
```bash
# 1. Unit tests
npm run test

# 2. Integration tests (API routes)
npm run test:integration

# 3. E2E tests (browser flows)
npm run test:e2e

# 4. AI model tests (Phase 4+)
pytest extractor/test.py -v
pytest ai/tests/ -v

# 5. Performance benchmarks
npm run test:perf
```

**Coverage Requirements** (Phase 2+):
| Module | Minimum Coverage |
|--------|----------------|
| `src/lib/utils/` | 95% |
| `src/app/api/` | 85% |
| `src/services/` | 85% |
| `src/lib/store/` | 80% |
| `src/components/` | 70% |

**On Test Failure**:
1. Identify failing test
2. Determine: implementation bug OR test needs update?
3. If implementation bug: fix code, rerun
4. If test update needed: update test, document why in PR description
5. Never delete tests to make them pass
6. Never skip tests with `test.skip()` unless logging the reason in `brain/TESTING.md`

> ⚠️ Note: Phase 1 has zero test infrastructure. Tests must be written before Phase 2 features proceed.

---

### STEP 6 — LAUNCH APPLICATION

**Goal**: Run the full application stack locally.

```bash
# Start Next.js dev server + queue worker
npm run dev

# Verify:
# - Server starts without errors
# - No port conflicts
# - Environment variables loaded correctly
# - Queue worker connects (if Supabase configured)
# - No crashes within first 30 seconds
```

**Expected startup output**:
```
▶ Ready on http://localhost:3000
▶ Queue worker started (if enabled)
```

If startup fails:
1. Check console for errors
2. Verify `.env.local` has all required variables
3. Check port 3000 is available
4. Fix and restart before proceeding

---

### STEP 7 — SCREEN INSPECTION (Visual QA)

**Goal**: Use a browser agent to perform thorough visual and functional verification.

The Screen Agent must navigate to and verify:

#### Homepage (`/`)
- [ ] Page loads without errors
- [ ] Hero section visible and animated
- [ ] Navigation links work
- [ ] Info cards render correctly
- [ ] Contact form submits successfully
- [ ] No console errors
- [ ] No layout overflow on desktop (1280px)
- [ ] No layout overflow on mobile (375px)
- [ ] Framer Motion animations play correctly

#### Visualizer (`/visualizer`)
- [ ] Page loads without errors
- [ ] Upload prompt displays correctly
- [ ] Image upload works (test image from `dummy images/`)
- [ ] Polygon drawing mode activates
- [ ] Points can be added by clicking
- [ ] Polygon closes correctly
- [ ] Tile selector panel visible
- [ ] Tile search works
- [ ] Tile filters work
- [ ] Tile selection previews in polygon
- [ ] Scale slider affects tile size
- [ ] Rotation slider affects tile orientation
- [ ] Grout controls visible (rendering verified separately)
- [ ] Canvas zoom works (mouse wheel)
- [ ] Canvas pan works (drag when not drawing)
- [ ] Mobile layout tested at 375px width
- [ ] No console errors

#### Catalog (`/catalog`)
- [ ] Tile listing loads
- [ ] Search filters work
- [ ] Product cards display correctly
- [ ] Clicking a tile navigates to product page
- [ ] No broken images
- [ ] No console errors

#### Product Page (`/catalog/[slug]`)
- [ ] Product details display correctly
- [ ] Enquiry form opens
- [ ] Enquiry form submits
- [ ] Success/error message shown
- [ ] No console errors

**For image-processing features (Phase 4+)**:
- Use every image in `dummy images/` folder
- Process each image through the AI pipeline
- Save output images to `dummy images/outputs/[timestamp]/`
- Generate validation report for each image
- Flag any quality regressions between runs

**Screen Inspection Report Format**:
```markdown
## Screen Inspection Report
**Date**: YYYY-MM-DD HH:MM
**Feature**: Feature name
**Build**: vX.X.X

### Results
| Page | Check | Status | Notes |
|------|-------|--------|-------|
| /visualizer | Image upload | ✅ PASS | — |
| /visualizer | Polygon drawing | ✅ PASS | — |
| /catalog | Tile listing | ❌ FAIL | Images 404 |

### Console Errors Found
- None / list errors

### Visual Issues Found  
- None / list issues

### Performance Observations
- LCP: Xms
- FCP: Xms

### Decision: PASS / FAIL / NEEDS WORK
```

---

### STEP 8 — COMPARE AGAINST ACCEPTANCE CRITERIA

**Goal**: Verify every acceptance criterion in the relevant `brain/work/0N_*.md` file.

Process:
1. Open the WORK file for this feature
2. Read every item in the "Success Criteria" section
3. Mark each criterion: ✅ PASS | ❌ FAIL | ⚠️ PARTIAL
4. Read every item in "Failure Conditions"
5. Confirm none of the failure conditions are true
6. Check all "Performance Targets" against actual measurements

**If any criterion fails**:
1. Log the failure with precise description
2. Identify root cause (code, data, configuration, or design)
3. Formulate fix
4. Return to Step 3 (implement fix)
5. Repeat Steps 4–8 for the fix
6. Do not proceed to Step 9 until all criteria pass

**Iteration Log Format**:
```markdown
## Iteration Log: [Feature Name]
| Iteration | Issue | Root Cause | Fix Applied | Result |
|-----------|-------|-----------|-------------|--------|
| 1 | Grout not visible | TileClipper missing grout draw call | Added canvas lines | PASS |
| 2 | Scale slider NaN | Missing parseFloat | Added parseFloat | PASS |
```

---

### STEP 9 — CONTINUOUS IMPROVEMENT

**Goal**: Don't stop at "it works" — reach "it's excellent".

After initial acceptance criteria pass, perform one additional improvement pass:

**Code Quality Review**:
- [ ] Are there any remaining `any` types?
- [ ] Are there any magic numbers that should be constants?
- [ ] Are there any duplicated code blocks that can be extracted?
- [ ] Are error messages user-friendly and actionable?
- [ ] Are loading states implemented for all async operations?
- [ ] Are empty states implemented (no tiles found, no image uploaded)?
- [ ] Are edge cases handled (empty polygon, no catalog data)?

**Performance Review**:
- [ ] Are expensive computations memoized?
- [ ] Are images loading at appropriate sizes?
- [ ] Are there unnecessary re-renders?
- [ ] Is the bundle size acceptable?

**UX Review**:
- [ ] Is the user always informed of the system state?
- [ ] Are error messages visible and actionable?
- [ ] Are interactions responsive (< 100ms feedback)?
- [ ] Does it work on a slow 3G connection?

**Stop condition**: Stop improving when:
1. All acceptance criteria pass AND
2. No code quality issues remain AND  
3. No UX issues remain AND
4. Performance targets met

OR:
- A blocker is encountered that requires human input
- Further improvement would require architectural change (log in DECISIONS.md)

---

### STEP 10 — COMPLETION & DOCUMENTATION

**Goal**: Leave the project in a better state than before the feature started.

Mandatory updates after every completed feature:

#### Brain Documents to Update
- [ ] `brain/CHANGELOG.md` — add entry with date, phase, files, description
- [ ] `brain/PROGRESS.md` — mark completed tasks, update sprint status
- [ ] `brain/FILE_INDEX.md` — add/update all new/modified/deleted files
- [ ] `brain/STATE.json` — update completedModules, API counts, table counts, lastUpdated
- [ ] `brain/API.md` — add/update any changed endpoints
- [ ] `brain/DATABASE.md` — add/update any schema changes
- [ ] `brain/MODULES.md` — update module status
- [ ] `brain/BACKLOG.md` — mark completed items, add new discovered items
- [ ] The relevant `brain/work/0N_*.md` — mark checklist items complete

#### Code Documentation
- [ ] All new functions have JSDoc comments
- [ ] All new interfaces/types are documented
- [ ] README updated if public-facing behavior changed

#### Completion Report Format
```markdown
## Feature Completion Report
**Feature**: Feature name
**Phase**: Phase N
**Date Completed**: YYYY-MM-DD
**Iterations Required**: N
**Total Time**: estimated

### What Was Built
Description of the feature

### Files Changed
- src/path/to/file.ts [MODIFIED] — reason
- src/path/to/new.ts [NEW] — purpose

### Tests Added
- unit: X tests
- integration: X tests
- e2e: X tests

### Brain Documents Updated
- [x] CHANGELOG.md
- [x] PROGRESS.md
- ... etc

### Known Limitations
- Any limitations discovered during implementation

### Follow-up Items Added to Backlog
- FEAT-XXX: description
```

---

## Image Regression Testing Protocol (Phase 4+)

For all image-processing features:

```
dummy images/
├── bathroom_01.jpg
├── kitchen_01.jpg
├── living_room_01.jpg
├── hallway_01.jpg
├── bedroom_01.jpg
└── outputs/
    └── [YYYY-MM-DD_HHMM]/
        ├── bathroom_01_segmented.png
        ├── bathroom_01_depth.png
        ├── bathroom_01_final.png
        └── validation_report.json
```

**Validation report per image**:
```json
{
  "image": "bathroom_01.jpg",
  "timestamp": "2026-07-03T12:00:00",
  "segmentation": {
    "mask_coverage_percent": 62.4,
    "confidence": 0.91,
    "pass": true
  },
  "depth": {
    "range_min": 0.12,
    "range_max": 0.98,
    "monotonic_gradient": true,
    "pass": true
  },
  "final_render": {
    "tile_visible": true,
    "perspective_correct": true,
    "lighting_adapted": true,
    "artifacts_detected": false,
    "pass": true
  },
  "overall": "PASS"
}
```

**Regression detection**: Compare outputs from current build to previous build. If any metric degrades by > 5%, flag as regression and block merge.

---

## Quality Standards Summary

| Standard | Requirement |
|----------|------------|
| TypeScript | Zero `any` types, zero compiler errors |
| Linting | Zero ESLint errors or warnings |
| Build | Clean build, zero errors |
| Tests | All tests pass, coverage targets met |
| Performance | Lighthouse score > 85, LCP < 2.5s |
| Accessibility | No critical a11y errors |
| Mobile | Works at 375px width minimum |
| Visual | No layout overflow, no broken images |
| Console | Zero errors in browser console |
| API | All endpoints return correct types |
| Security | No secrets in client bundle |
| Docs | All brain documents updated |

---

## How the Work Files Relate to This Workflow

```
brain/work/
├── 00_MASTER_WORKFLOW.md  ← This file (controls everything)
├── 01_BACKEND.md          ← Step 2 plan template for backend work
├── 02_DATABASE.md         ← Step 2 plan template + schema specs
├── 03_AI_PIPELINE.md      ← Step 2 plan template + AI model specs
├── 04_RENDER_ENGINE.md    ← Step 2 plan template + render specs
├── 05_TILE_EXTRACTION.md  ← Step 2 plan template + extraction specs
├── 06_ROOM_ANALYZER.md    ← Step 2 plan template + analysis specs
├── 07_API.md              ← API design standards and patterns
├── 08_TESTING.md          ← Testing playbook and test templates
├── 09_OPTIMIZATION.md     ← Performance optimization standards
└── 10_RELEASE.md          ← Release checklist and deployment guide
```

Each `0N_*.md` file contains the **definitive acceptance criteria** for that domain. When implementing a feature in that domain, its acceptance criteria become the target for Step 8.
