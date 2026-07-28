# BACKLOG.md — Feature Backlog & Technical Debt
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## 1. High Priority Features

### [FEAT-001] Canvas Export / Download
- **Description**: Allow users to download the visualization as a PNG/JPEG image
- **Implementation**: `stage.toDataURL()` → `<a download>` element trigger
- **Effort**: Small (2–4 hours)
- **Phase**: 1 (immediate)
- **Status**: ⬜ Not started

### [FEAT-002] Grout Rendering in Canvas
- **Description**: Render actual grout lines between tiles on the canvas (currently state exists but rendering is missing)
- **Implementation**: Draw horizontal and vertical lines at tile boundaries in grout color, with grout size as line width
- **Effort**: Medium (4–8 hours)
- **Phase**: 1 (immediate)
- **Status**: ⬜ Not started
- **Note**: Grout state (`groutSize`, `groutColor`) already in `useVisualizerStore` — just needs canvas rendering

### [FEAT-003] Input Validation (Zod)
- **Description**: Add Zod schema validation to `/api/enquiry` and `/api/contact`
- **Implementation**: Install `zod`, create schemas, validate before processing
- **Effort**: Small (2–3 hours)
- **Phase**: 2
- **Status**: ⬜ Not started
- **Security**: Required — see [SECURITY.md](./SECURITY.md)

### [FEAT-004] Rate Limiting on API Routes
- **Description**: Prevent spam on enquiry and contact APIs
- **Implementation**: Use `@vercel/kv` or in-memory rate limiter, or Netlify Edge middleware
- **Effort**: Medium (4–6 hours)
- **Phase**: 2
- **Status**: ⬜ Not started

---

## 2. Medium Priority Features

### [FEAT-005] Shareable Visualization Link
- **Description**: Generate a public URL that shows the current visualization
- **Implementation**: 
  1. Upload canvas PNG to Supabase Storage
  2. Store configuration (tile ID, polygon points, scale, rotation)
  3. Return short link `/share/[id]`
  4. Share page reconstructs visualization
- **Effort**: Large (1–2 days)
- **Phase**: 5
- **Status**: ⬜ Not started

### [FEAT-006] Multiple Polygon Regions
- **Description**: Allow drawing multiple polygon regions on the same image (e.g., floor + accent wall)
- **Implementation**: Upgrade visualizer store to support array of polygon layers, each with own tile selection
- **Effort**: Large (2–3 days)
- **Phase**: 2
- **Status**: ⬜ Not started

### [FEAT-007] Supabase Dynamic Catalog
- **Description**: Migrate tile catalog from static `catalog.json` to Supabase database
- **Implementation**: Create `tiles` table, migration script, update `getAllTiles()` to fetch from API
- **Effort**: Medium (1 day)
- **Phase**: 3
- **Status**: ⬜ Not started

### [FEAT-008] Enquiry CRM Log
- **Description**: Log all enquiries to Supabase `enquiries` table for business tracking
- **Implementation**: Add `enquiries` table, insert record in `/api/enquiry` route
- **Effort**: Small (2–3 hours)
- **Phase**: 3
- **Status**: ⬜ Not started

### [FEAT-009] WhatsApp Delivery Status Tracking
- **Description**: Track whether WhatsApp messages were actually delivered/read
- **Implementation**: OpenWA webhooks for delivery receipts → update `enquiries` table
- **Effort**: Medium (4–8 hours)
- **Phase**: 3
- **Status**: ⬜ Not started

### [FEAT-010] Tile Comparison Mode
- **Description**: Side-by-side comparison of two tiles in the same room photo
- **Implementation**: Split-screen canvas or toggle between two tile selections
- **Effort**: Large (2–3 days)
- **Phase**: 3
- **Status**: ⬜ Not started

---

## 3. AI Enhancement Features (Phase 4)

### [FEAT-011] Auto-Segmentation (SAM)
- **Description**: Automatically detect floor/wall regions from room photo
- **Implementation**: SAM 2 model via FastAPI microservice
- **Effort**: X-Large (1–2 weeks)
- **Phase**: 4
- **Status**: ⬜ Not started

### [FEAT-012] Depth-Aware Perspective Correction
- **Description**: Tile pattern follows proper perspective (tiles smaller near horizon)
- **Implementation**: Depth Anything v2 → homography matrix → perspective warp
- **Effort**: X-Large (1–2 weeks)
- **Phase**: 4
- **Status**: ⬜ Not started

### [FEAT-013] Lighting Adaptation
- **Description**: Tiles adopt the room's lighting conditions
- **Implementation**: Intrinsic image decomposition + multiply blend
- **Effort**: Large (4–7 days)
- **Phase**: 4
- **Status**: ⬜ Not started

### [FEAT-014] PDF Quote Generator
- **Description**: Generate a PDF with visualization image + product details + pricing
- **Implementation**: `jsPDF` or server-side PDF generation
- **Effort**: Medium (1 day)
- **Phase**: 5
- **Status**: ⬜ Not started

---

## 4. Technical Debt

### [DEBT-001] Grout State Without Rendering
- **Description**: `groutSize` and `groutColor` stored in Zustand but not rendered on canvas
- **Impact**: Controls exist but do nothing visible
- **Fix**: Implement grout rendering in `TileClipper.tsx`
- **Priority**: HIGH

### [DEBT-002] Mock Tiles Data in `tiles.json`
- **Description**: `src/lib/data/tiles.json` contains 4 dummy tiles not connected to real catalog
- **Impact**: Could confuse future developers
- **Fix**: Either delete this file (catalog comes from `catalog.json`) or document clearly
- **Priority**: MEDIUM

### [DEBT-003] No Tests
- **Description**: Zero unit, integration, or component tests in the codebase
- **Impact**: Regressions hard to catch; AI Phase 4 changes will be risky without tests
- **Fix**: Add tests in Phase 2 (see [TESTING.md](./TESTING.md))
- **Priority**: HIGH

### [DEBT-004] `any` Type Usage in tileUtils.ts
- **Description**: `mapCatalogTile(rawTile: any)` uses `any` type
- **Impact**: Type safety lost; potential runtime errors
- **Fix**: Define `RawCatalogTile` interface matching actual JSON structure
- **Priority**: MEDIUM

### [DEBT-005] No Zoom Limits in Canvas
- **Description**: Stage zoom has no min/max limits; user can zoom to 0 or infinity
- **Impact**: Poor UX if user accidentally zooms too much
- **Fix**: Clamp `newScale` to `[0.1, 10]` range in `handleWheel`
- **Priority**: LOW

### [DEBT-006] No CAPTCHA on Forms
- **Description**: Contact and enquiry forms can be submitted by bots
- **Impact**: Potential WhatsApp spam to business owner
- **Fix**: Add hCaptcha or Cloudflare Turnstile (Phase 2)
- **Priority**: HIGH

### [DEBT-007] useProductStore Unused
- **Description**: `useProductStore` with `Product` interface defined but appears unused in Phase 1 visualizer (visualizer uses `Tile` type, not `Product`)
- **Impact**: Dead code; confusing for future developers
- **Fix**: Either connect to catalog pages or document intended Phase 2+ use
- **Priority**: LOW

### [DEBT-008] Hardcoded Colors in TileClipper
- **Description**: Need to verify grout color rendering is actually wired through
- **Impact**: Grout color picker in UI may have no effect
- **Priority**: MEDIUM

---

## 5. Nice-to-Have Ideas

| ID | Idea | Notes |
|----|------|-------|
| IDEA-001 | AR camera view (WebXR) | Real-time floor replacement using device camera |
| IDEA-002 | Hindi UI language toggle | For less English-comfortable customers |
| IDEA-003 | Tile pattern presets | Herringbone, offset, diamond layouts |
| IDEA-004 | Room template library | Pre-loaded room photos for quick demo |
| IDEA-005 | Admin dashboard | Manage catalog, view enquiries, analytics |
| IDEA-006 | WhatsApp catalog bot | Customer queries via WhatsApp messages |
| IDEA-007 | 3D room builder | Full 3D room editor with Three.js |
| IDEA-008 | Social sharing | Instagram/WhatsApp share with branded frame |
| IDEA-009 | Tile history / favorites | Save preferred tiles between sessions |
| IDEA-010 | Pricing integration | Show price range per tile from catalog |
