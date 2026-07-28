# CHANGELOG.md — Project Change History
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03  
> **⚠️ This log is APPEND-ONLY. Never remove history.**

---

## Format

```
## [YYYY-MM-DD] Phase [N] — [Feature/Change Title]
**Files**: list of changed files
**Description**: what changed and why
**Related**: links to brain docs updated
```

---

## [1.4.0] - 2026-07-03 (Phase 6 Photorealistic Compositing)
### Added
- Created `CompositeLayer` and `CompositeConfiguration` definitions with Material Profiles.
- Implemented `LightingEngine` to dynamically extract Lighting, Shadow, and Reflection maps using classical CV.
- Implemented `MaterialEngine` to map original room colors/exposure over the rendered tiles via LAB color space.
- Implemented `Compositor` to handle multi-layer blending (Shadow multiplication, Reflection screening, Alpha-based furniture restoration).
- Added `validate_compositing.py` for pipeline automated testing.
- Registered `/api/v1/scenes/{scene_id}/composite` endpoint suite.

---

## [1.3.0] - 2026-07-03 (Phase 5 Texture Mapping Engine)
### Added
- Created `RenderLayer` and `RenderConfiguration` metadata definitions.
- Implemented `PatternEngine` generating BEV patterns for Grid and Running Bond formats.
- Implemented `TextureProcessor` to handle scaling based on physical tile specifications.
- Implemented `Renderer` transforming BEV textures with geometry homography matrices.
- Mapped rendering logic onto REST APIs (`/api/v1/scenes/{scene_id}/render`).
- Automated tests and verification against mock `validate_rendering.py` script.

---

## [1.2.0] - 2026-07-03 (Phase 4 Depth & Geometry Engine)
### Added
- Created `GeometryPackage` definitions in `app/ai/geometry_models.py`.
- Integrated Depth Anything V2 via `DepthModule` for monocular depth estimation.
- Built `GeometryEngine` with RANSAC-based floor plane fitting, camera pose extraction, and Vanishing Point detection via Hough transforms.
- Calculated Homography (Bird's Eye View) matrices.
- Added API endpoints for geometry retrieval and generation (`/api/v1/geometry`).
- Tested with `validate_geometry.py` benchmark suite.

---

## [1.1.1] - 2026-07-03 (Phase 3.5 AI Calibration)
### Added
- Created Configuration Profiles (`app/core/ai_config.py`).
- Implemented `validate_ai.py` validation regression suite.
- Calibrated blur thresholds and object masking constraints.
- Generated AI Calibration ADR freezing Yolo11n-seg and Segformer weights.

---

## [1.1.0] - 2026-07-03 (Phase 1 Backend Core Foundation)
### Added
- Created `backend/` directory for FastAPI production server.
- Initialized FastAPI app with startup/shutdown lifecycle.
- Implemented `pydantic-settings` for environment configuration validation.
- Configured structured logging (console/file ready).
- Set up central exception handling mapped to API contracts.
- Added middleware for CORS, Request ID, and timing.
- Created `/api/v1/health` endpoint.
- Created `/api/v1/upload` endpoint for image validation and temp storage.
- Added abstract `StorageProvider` with local fallback.
- Added `SupabaseClientManager` for PostgreSQL connections.
- Set up background job framework via `BackgroundTasks`.
- Added Pytest configuration and initial test suite.
- Created `Dockerfile` and `docker-compose.yml` for local orchestration.

## [1.0.0-brain.3] - 2026-07-03 (Phase 0.9 Complete)
### Added
- Created `brain/contracts/` directory to hold immutable implementation contracts.
- Created `API_CONTRACTS.md` to define all backend API endpoints and schemas.
- Created `DATABASE_CONTRACTS.md` to freeze Supabase PostgreSQL schema.
- Created `MODULE_CONTRACTS.md` defining inputs, outputs, and limits for all backend modules.
- Created `CACHE_CONTRACTS.md` to standardize caching strategy.
- Created `JOB_CONTRACTS.md` to define background workers and cron jobs.
- Created `STORAGE_CONTRACTS.md` detailing bucket configurations and retention policies.
- Created `SECURITY_CONTRACTS.md` covering RLS, validation, rate limits, and secrets.
- Created `PERFORMANCE_CONTRACTS.md` establishing latency and resource limits.
- Created `ERROR_HANDLING_CONTRACTS.md` standardizing API error responses and recovery logic.
- Created `IMPLEMENTATION_SEQUENCE.md` to enforce the execution order of development.

## [2026-07-03] Phase 0 — Project Brain Initialized

**Files**:
- `brain/README.md` [NEW]
- `brain/PROJECT.md` [NEW]
- `brain/ARCHITECTURE.md` [NEW]
- `brain/PIPELINE.md` [NEW]
- `brain/DATABASE.md` [NEW]
- `brain/API.md` [NEW]
- `brain/AI_MODELS.md` [NEW]
- `brain/RENDER_ENGINE.md` [NEW]
- `brain/SECURITY.md` [NEW]
- `brain/DEPENDENCIES.md` [NEW]
- `brain/CODING_STANDARDS.md` [NEW]
- `brain/DECISIONS.md` [NEW]
- `brain/CHANGELOG.md` [NEW]
- `brain/BACKLOG.md` [NEW]
- `brain/RISKS.md` [NEW]
- `brain/TESTING.md` [NEW]
- `brain/ROADMAP.md` [NEW]
- `brain/CONTEXT.md` [NEW]
- `brain/PROGRESS.md` [NEW]
- `brain/FILE_INDEX.md` [NEW]
- `brain/MODULES.md` [NEW]
- `brain/STATE.json` [NEW]

**Description**: Complete Project Brain initialized. Entire codebase analyzed and documented. All architectural decisions captured from Phase 1 implementation. System is now ready to guide all future development phases with full architectural context and standards.

**Related**: All brain documents created in this session.

---

## [2026-06-XX] Phase 1 — 2D Tile Visualizer (Estimated)

> Note: Exact dates not available. Reconstructed from codebase analysis.

### Initial Project Setup

**Files**: `package.json`, `next.config.mjs`, `tsconfig.json`, `tailwind.config.ts`, `.env.example`

**Description**: Next.js 14 project initialized with App Router. Tailwind CSS configured with custom brand design tokens (brand-red, brand-yellow, brand-gold, brand-brown). Google Fonts integrated (Poppins, Cormorant Garamond, Playfair Display).

---

### Core Type Definitions

**Files**: `src/lib/types/tile.ts`

**Description**: `Tile` interface defined with: `id`, `name`, `slug`, `texturePath`, `finish`, `size`, `catalog`, optional `color` and `application` fields.

---

### State Management

**Files**: `src/lib/store/useVisualizerStore.ts`, `src/lib/store/useProductStore.ts`, `src/lib/store/useAnalyticsStore.ts`, `src/lib/store/useProjectStore.ts`

**Description**: Four Zustand stores created:
- `useVisualizerStore`: Canvas state (image, polygon, tile, scale, rotation, grout)
- `useProductStore`: Product catalog state
- `useAnalyticsStore`: Client-side analytics (persisted to localStorage)
- `useProjectStore`: Project-level state (placeholder)

---

### Layout & Navigation

**Files**: `src/app/layout.tsx`, `src/components/layout/Header.tsx`, `src/components/layout/Footer.tsx`

**Description**: Root layout with Header and Footer. SEO metadata configured with title template and Open Graph tags.

---

### Home Page

**Files**: `src/app/page.tsx`, `src/lib/seoKeywords.ts`

**Description**: Home page with animated hero section (Framer Motion), info cards (location, products, hours), and contact form. JSON-LD schema for LocalBusiness SEO. Comprehensive SEO keyword list for Bhusawal tile market.

---

### 2D Visualizer — Core Canvas

**Files**: `src/components/visualizer/2d/ManualEditor.tsx`, `src/components/visualizer/2d/PolygonDrawer.tsx`, `src/components/visualizer/2d/TileClipper.tsx`

**Description**: 
- `ManualEditor`: Main canvas controller. Image upload, zoom/pan, drawing mode toggle.
- `PolygonDrawer`: Click-to-add-point polygon drawing. Draggable vertex handles.
- `TileClipper`: Clips tile texture into drawn polygon. Handles tile scale and rotation.

---

### Visualizer Controls Panel

**Files**: `src/components/visualizer/shared/Controls.tsx`

**Description**: Right-side control panel. Tile selector with search, multi-filter (category, color, size, application), pagination (9 per page). Tile scale, rotation, grout size/color sliders. Download and reset actions.

---

### Tile Utility Functions

**Files**: `src/lib/utils/tileUtils.ts`

**Description**: `mapCatalogTile()` normalizes raw JSON tile to `Tile` interface. `getAllTiles()` reads from `catalog.json`. `getTileBySlug()` finds tile by URL slug.

---

### Tile Catalog & Product Pages

**Files**: `src/app/catalog/page.tsx`, `src/app/catalog/[slug]/page.tsx` (directory), `src/components/catalog/EnquireButton.tsx`, `src/components/shared/ProductDetailPanel.tsx`

**Description**: Catalog listing page and individual product detail pages with dynamic slug routing. Enquiry button opens modal form for customer details.

---

### WhatsApp Notification APIs

**Files**: `src/app/api/enquiry/route.ts`, `src/app/api/contact/route.ts`

**Description**: POST endpoints for product enquiries and contact messages. Attempts Supabase queue first, falls back to direct OpenWA API. Handles comma-separated multi-number delivery.

---

### Queue System

**Files**: `src/services/QueueService.ts`, `src/lib/queueProcessor.ts`, `src/workers/queueWorker.ts`

**Description**: Full message queue system. `QueueService` enqueues messages to Supabase. `queueProcessor` polls and processes pending messages. `queueWorker` runs as background process via `tsx`.

---

### Configuration System

**Files**: `src/config.ts`

**Description**: Centralized `Config` object. Reads all env vars. Validates required config. Gracefully disables queue if Supabase config missing. Feature flags for queue, WhatsApp, realtime.

---

### Python Tile Extraction Pipeline

**Files**: `extractor/*.py`, `extractor/requirements.txt`

**Description**: 13 Python scripts for extracting tile data from PDF catalogs. OCR, page classification, metadata extraction, preview generation, audit UI.

---

### SEO

**Files**: `src/app/robots.ts`, `src/app/sitemap.ts`

**Description**: Dynamic `robots.txt` and `sitemap.xml` generation. Sitemap includes all catalog product pages.

---

### Deployment

**Files**: `netlify.toml`, `netlify/`

**Description**: Netlify deployment configuration for Next.js with API routes.

---

## Future Entries

All future changes must be logged here with:
- Date (YYYY-MM-DD)
- Phase number
- Feature/fix title
- Files changed (NEW / MODIFIED / DELETED)
- Description of what changed and why
