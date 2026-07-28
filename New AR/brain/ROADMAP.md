# ROADMAP.md — Development Roadmap
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

Phase 0: Project Brain              ████████████ 100% ✅ COMPLETE
Phase 0.5: Dev Workflow             ████████████ 100% ✅ COMPLETE
Phase 0.75: AI Architecture         ████████████ 100% ✅ COMPLETE
Phase 0.9: Backend Blueprint        ████████████ 100% ✅ COMPLETE
Phase 1: 2D Vis & Backend Core      ████████████ 100% ✅ COMPLETE
Phase 2: Quality & Stability        █░░░░░░░░░░░  10% 🔄 ACTIVE
Phase 3: Dynamic Catalog & CRM      ░░░░░░░░░░░░   0% ⬜ PLANNED
Phase 4: AI Enhancement Layer       ░░░░░░░░░░░░   0% ⬜ PLANNED
Phase 5: Export, Share & Scale      ░░░░░░░░░░░░   0% ⬜ PLANNED
```

---

## Phase 0 — Project Brain (Chief Architect Mode)

**Status**: ✅ COMPLETE  
**Completion**: 100%  
**Date**: 2026-07-03

### Deliverables
- [x] `/brain` directory created
- [x] All 21 brain documents initialized
- [x] Full codebase analyzed and documented
- [x] Architecture documented
- [x] Rendering pipeline documented
- [x] All existing decisions captured in DECISIONS.md
- [x] Technical debt documented in BACKLOG.md
- [x] Risk register created
- [x] Testing plan created
- [x] STATE.json initialized

---

## Phase 0.5 & 0.75 — Autonomous Dev & AI Research

**Status**: ✅ COMPLETE  
**Completion**: 100%  
**Date**: 2026-07-03

### Deliverables
- [x] Autonomous Dev Workflow setup in `/brain/work/`
- [x] Scene Segmentation Research (SAM 2)
- [x] Depth Estimation Research (Depth Anything V2)
- [x] Perspective Rendering Research (Depth+RANSAC)
- [x] Lighting & Shadow Research (Guided Filter)
- [x] Python PoC scripts for AI components

---

## Phase 0.9 — Backend Blueprint & Contracts

**Status**: ✅ COMPLETE  
**Completion**: 100%  
**Date**: 2026-07-03

### Deliverables
- [x] `API_CONTRACTS.md`
- [x] `DATABASE_CONTRACTS.md`
- [x] `MODULE_CONTRACTS.md`
- [x] `CACHE_CONTRACTS.md`
- [x] `JOB_CONTRACTS.md`
- [x] `STORAGE_CONTRACTS.md`
- [x] `SECURITY_CONTRACTS.md`
- [x] `PERFORMANCE_CONTRACTS.md`
- [x] `ERROR_HANDLING_CONTRACTS.md`
- [x] `IMPLEMENTATION_SEQUENCE.md`

---

- [x] Grout size and color state (not yet rendered)
- [x] Tile catalog loading from `catalog.json`
- [x] Tile search by name
- [x] Tile filters: category, color, size, application
- [x] Tile pagination (9 per page)
- [x] Mobile responsive layout
- [x] `/catalog` listing page
- [x] `/catalog/[slug]` product detail pages
- [x] Product enquiry form → WhatsApp
- [x] Contact form → WhatsApp
- [x] WhatsApp queue system (Supabase)
- [x] Queue worker background process
- [x] SEO: metadata, robots.txt, sitemap.xml, JSON-LD
- [x] Python tile extraction pipeline

### Remaining ⬜
- [ ] **Grout rendering on canvas** (DEBT-001)
- [ ] **Canvas export / download** (FEAT-001)
- [ ] Fix: `any` type in `tileUtils.ts` (DEBT-004)
- [ ] Fix: Zoom min/max limits (DEBT-005)

---

## Phase 2 — Quality & Stability

**Status**: ⬜ PLANNED  
**Dependencies**: Phase 1 complete  
**Goal**: Production-hardened, tested, secure codebase

### Tasks
- [ ] Add Zod input validation to all API routes (FEAT-003)
- [ ] Add rate limiting to `/api/enquiry` and `/api/contact` (FEAT-004)
- [ ] Add CAPTCHA to all public forms (DEBT-006)
- [ ] Set up Vitest for unit tests
- [ ] Write unit tests for all utilities and stores
- [ ] Write integration tests for API routes
- [ ] Set up Playwright for E2E tests
- [ ] Write E2E tests for critical user flows
- [ ] Set up CI pipeline (GitHub Actions)
- [ ] Add email fallback for WhatsApp failures (RISK-001 mitigation)
- [ ] Implement canvas pattern API for grout (performance)
- [ ] Add Sentry or similar error monitoring
- [ ] Performance audit (Lighthouse > 85)
- [ ] Clarify `useProductStore` vs `useVisualizerStore` tile types (DEBT-007)

---

## Phase 3 — Dynamic Catalog & CRM

**Status**: ⬜ PLANNED  
**Dependencies**: Phase 2 complete  
**Goal**: Database-driven catalog, enquiry tracking, admin visibility

### Tasks
- [ ] Create Supabase `tiles` table migration
- [ ] Migrate `catalog.json` → `tiles` table (seed script)
- [ ] Create `/api/tiles` GET endpoint with filters
- [ ] Update `getAllTiles()` to fetch from API
- [ ] Create Supabase `enquiries` table
- [ ] Log all enquiries to `enquiries` table
- [ ] Create `analytics_events` table
- [ ] Server-side analytics tracking
- [ ] Basic admin dashboard (view enquiries, analytics)
- [ ] WhatsApp delivery status tracking (FEAT-009)
- [ ] Migrate tile images to Supabase Storage (RISK-006)
- [ ] CDN-served tile textures
- [ ] Enable RLS on all tables (SECURITY.md)

---

## Phase 4 — AI Enhancement Layer

**Status**: ⬜ PLANNED  
**Dependencies**: Phase 2 complete, Phase 0.75 complete  
**Goal**: Automated floor/wall detection, perspective-correct tile rendering

### Tasks
- [ ] Set up Python FastAPI microservice
- [ ] Deploy AI backend on Modal.com
- [ ] Integrate SAM 2 for auto-segmentation (FEAT-011)
- [ ] Integrate Depth Anything V2 for depth estimation (FEAT-012)
- [ ] Implement homography-based perspective correction (RANSAC)
- [ ] Replace Konva Canvas 2D with WebGL Shader
- [ ] Implement lighting adaptation (FEAT-013)
- [ ] Shadow reconstruction using Guided Filter
- [ ] Optimize: client-side image downsampling to 1024px
- [ ] Cache AI results in Supabase using content hashing
- [ ] Fallback to manual polygon when AI fails
- [ ] Performance testing: < 500ms server response

---

## Phase 5 — Export, Share & Scale

**Status**: ⬜ PLANNED  
**Dependencies**: Phase 3 complete  
**Goal**: Shareable visualizations, PDF quotes, social features

### Tasks
- [ ] Canvas export to PNG/JPEG (FEAT-001, from Phase 1)
- [ ] Shareable visualization URL (FEAT-005)
- [ ] WhatsApp share with branded frame
- [ ] PDF quote generator (FEAT-014)
- [ ] Tile comparison mode (FEAT-010)
- [ ] Room template library
- [ ] Multiple polygon regions (FEAT-006)
- [ ] User accounts with saved visualizations (Supabase Auth)
- [ ] Instagram/social sharing integration

---

## Milestones

| Milestone | Target | Status |
|-----------|--------|--------|
| Project Brain Initialized | 2026-07-03 | ✅ DONE |
| Phase 1 MVP Live | 2026-07-15 | 🔄 IN PROGRESS |
| First 10 customer enquiries | — | ⬜ |
| Phase 2 Tests & Security | 2026-08-01 | ⬜ |
| Phase 3 Dynamic Catalog | 2026-09-01 | ⬜ |
| AI Segmentation Live (Phase 4) | 2026-11-01 | ⬜ |
| Export & Share Features | 2026-12-01 | ⬜ |

---

## Phase Dependencies

```
Phase 0/0.75 (Brain/AI Res) ──→ Phase 1 (2D Visualizer)
                               │
                               ▼
                         Phase 2 (Quality)
                               │
                    ┌──────────┴──────────┐
                    ▼                     ▼
               Phase 3 (Catalog)    Phase 4 (AI)
                    │                     │
                    └──────────┬──────────┘
                               ▼
                         Phase 5 (Export)
```
