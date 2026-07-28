# MODULES.md — Module Documentation
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

> **Implementation Contracts**: The final, immutable specifications for all modules (inputs, outputs, performance targets) are stored in [`brain/contracts/MODULE_CONTRACTS.md`](./contracts/MODULE_CONTRACTS.md).

## Module Registry

| ID | Module | Status | Phase |
|----|--------|--------|-------|
| MOD-01 | Authentication | ⬜ Not started | Phase 4 |
| MOD-02 | Tile Catalog | ✅ Active (static) | Phase 1 |
| MOD-03 | Tile Extraction Pipeline | ✅ Active | Phase 2 |
| MOD-04 | Scene Analyzer | ⬜ Not started | Phase 4 |
| MOD-05 | Layer Generator | ⬜ Not started | Phase 4 |
| MOD-06 | Perspective Engine | ⬜ Not started | Phase 4 |
| MOD-07 | Depth Engine | ⬜ Not started | Phase 4 |
| MOD-08 | Lighting Engine | ⬜ Not started | Phase 4 |
| MOD-09 | Shadow Engine | ⬜ Not started | Phase 4 |
| MOD-10 | 2D Canvas Renderer | ✅ Active | Phase 1 |
| MOD-11 | Realtime Engine | ⬜ Not started | Phase 4 |
| MOD-12 | Export Engine | ⬜ Not started | Phase 5 |
| MOD-13 | Notification (WhatsApp) | ✅ Active | Phase 1 |
| MOD-14 | Queue System | ✅ Active | Phase 1 |
| MOD-15 | SEO | ✅ Active | Phase 1 |
| MOD-16 | Analytics | 🔄 Partial | Phase 1 |
| MOD-17 | Configuration | ✅ Active | Phase 1 |
| MOD-18 | State Management | ✅ Active | Phase 1 |
| MOD-19 | Layout | ✅ Active | Phase 1 |

---

## MOD-02: Tile Catalog

**Status**: ✅ Active (Phase 1 — static JSON)  
**Owner Files**:
- `src/lib/types/tile.ts` — Tile interface
- `src/lib/utils/tileUtils.ts` — Data access functions
- `src/lib/data/tiles.json` — ⚠️ Dummy data (not used in production)
- `public/extracted/catalog.json` — Real catalog data
- `src/app/catalog/page.tsx` — Catalog listing page
- `src/app/catalog/[slug]/page.tsx` — Product detail page
- `src/components/catalog/EnquireButton.tsx` — Product enquiry
- `src/components/shared/ProductDetailPanel.tsx` — Product panel

**Responsibilities**:
- Define `Tile` interface (id, name, slug, texturePath, finish, size, catalog, color, application)
- Serve tile data from `catalog.json` via `getAllTiles()`
- Map raw JSON → `Tile` objects via `mapCatalogTile()`
- Provide slug-based lookup via `getTileBySlug()`
- Display tile catalog with search and filters
- Display individual product pages

**APIs (Internal)**:
```typescript
getAllTiles(): Tile[]          // Returns all tiles from catalog.json
getTileBySlug(slug): Tile?    // Returns tile by URL slug
mapCatalogTile(raw): Tile     // Normalizes raw JSON to Tile interface
```

**Dependencies**: `catalog.json`, `Tile` interface

**Current Status**: Fully functional. Data is static JSON. Phase 3 will migrate to Supabase.

---

## MOD-03: Tile Extraction Pipeline

**Status**: ✅ Active  
**Owner Files**: All files in `extractor/`  
**Language**: Python 3.10+

**Responsibilities**:
- Convert physical PDF tile catalogs to digital format
- OCR text extraction (tile name, code, size, finish)
- Page classification (tile vs. decorative vs. index)
- Image extraction and thumbnail generation
- Manual audit UI for quality review
- Generate `catalog.json` and organized image files

**Pipeline Sequence**:
```
pdf_reader.py → page_classifier.py → extract_raw.py → 
ocr_engine.py → metadata_extractor.py → preview_generator.py → 
auto_audit.py → manual_audit_ui.py → json_builder.py
```

**Output**: `audited_output/catalog.json` + `audited_output/images/`  
These are then manually copied to `public/extracted/`

**Not called at runtime** — offline data pipeline only.

---

## MOD-10: 2D Canvas Renderer

**Status**: ✅ Active (core feature of Phase 1)  
**Owner Files**:
- `src/components/visualizer/2d/ManualEditor.tsx` — Main canvas controller
- `src/components/visualizer/2d/PolygonDrawer.tsx` — Polygon tool
- `src/components/visualizer/2d/TileClipper.tsx` — Texture mapping
- `src/components/visualizer/shared/Controls.tsx` — Control panel

**Responsibilities**:
- Accept room photo upload (client-side blob URL)
- Display photo on Konva canvas
- Manage canvas zoom (mouse wheel) and pan (drag)
- Support polygon drawing mode (click-to-add points)
- Support polygon edit mode (drag vertices)
- Clip tile texture to polygon region
- Apply tile scale and rotation
- Provide tile catalog browsing and selection
- Provide adjustment controls (scale, rotation, grout)

**State Dependencies**: `useVisualizerStore`

**APIs (Internal)**:
```
Stage.toDataURL() → PNG export (planned)
useVisualizerStore → all state reads/writes
```

**Known Issues**:
- Grout rendering not yet implemented (state exists, canvas rendering missing)
- No zoom min/max limits
- No canvas export yet

**Technology**: Konva.js + react-konva

---

## MOD-13: Notification (WhatsApp)

**Status**: ✅ Active  
**Owner Files**:
- `src/app/api/enquiry/route.ts` — Product enquiry handler
- `src/app/api/contact/route.ts` — General contact handler
- `src/components/catalog/EnquireButton.tsx` — Enquiry form UI
- `src/components/shared/ContactForm.tsx` — Contact form UI

**Responsibilities**:
- Receive form submissions from browser
- Validate input data
- Format WhatsApp message text
- Attempt queue delivery first
- Fallback to direct OpenWA API call
- Handle multi-recipient delivery (comma-separated numbers)

**APIs (External)**:
- `POST /api/enquiry` — product enquiry
- `POST /api/contact` — general contact

**External Dependencies**: OpenWA API, QueueService (MOD-14)

**Security Concerns**: No rate limiting (see SECURITY.md RISK-002)

---

## MOD-14: Queue System

**Status**: ✅ Active  
**Owner Files**:
- `src/services/QueueService.ts` — Queue insert service
- `src/lib/queueProcessor.ts` — Queue poll and process
- `src/workers/queueWorker.ts` — Worker process entry point

**Responsibilities**:
- Persist outgoing WhatsApp messages to Supabase
- Process messages in batches (configurable size)
- Retry failed messages up to max retry limit
- Clean up old completed messages
- Handle concurrent workers safely (optimistic status locking)

**Database Table**: `message_queue` in Supabase

**Configuration** (via Config object):
- `QUEUE_ENABLED` — master on/off switch
- `QUEUE_BATCH_SIZE` — messages per batch (default: 10)
- `QUEUE_INTERVAL_MS` — polling interval (default: 1000ms)
- `QUEUE_MAX_RETRIES` — max retry attempts (default: 3)
- `QUEUE_RETENTION_MINUTES` — cleanup after N minutes (default: 1440)

**Status Flow**: PENDING → PROCESSING → SENT | RETRYING → FAILED

---

## MOD-15: SEO

**Status**: ✅ Active  
**Owner Files**:
- `src/app/layout.tsx` — Global metadata, Open Graph
- `src/app/page.tsx` — JSON-LD LocalBusiness schema
- `src/app/robots.ts` — robots.txt
- `src/app/sitemap.ts` — Dynamic sitemap
- `src/lib/seoKeywords.ts` — SEO keyword arrays

**Responsibilities**:
- Generate appropriate title tags for all pages
- Provide meta descriptions
- Generate Open Graph metadata
- Output JSON-LD structured data (LocalBusiness)
- Generate dynamic sitemap including all catalog URLs
- Configure crawler behavior via robots.txt

**SEO Keywords**: 150+ targeted keywords for Bhusawal/Jalgaon tile market

---

## MOD-16: Analytics

**Status**: 🔄 Partial (client-side only)  
**Owner Files**:
- `src/lib/store/useAnalyticsStore.ts` — Analytics state store

**Current Capabilities**:
- Track product views (per product ID)
- Track product visualizations (per product ID)
- Track total shares
- Track total quotation requests
- Persisted to `localStorage` (survives page refresh)

**Limitations**:
- Client-side only — no server-side analytics
- Data stays in browser — no aggregation or reporting
- No session tracking

**Phase 3 Plan**: Add Supabase `analytics_events` table for server-side tracking.

---

## MOD-17: Configuration

**Status**: ✅ Active  
**Owner Files**:
- `src/config.ts` — Centralized Config object

**Responsibilities**:
- Parse all environment variables
- Validate required configuration
- Provide type-safe configuration object
- Gracefully degrade when optional config is missing
- Prevent queue from running if Supabase config is absent

**Sub-configurations**:
- `Config.supabase` — Supabase connection
- `Config.features` — Feature flags
- `Config.queue` — Queue processing settings
- `Config.openwa` — WhatsApp API settings

---

## MOD-18: State Management

**Status**: ✅ Active  
**Owner Files**:
- `src/lib/store/useVisualizerStore.ts`
- `src/lib/store/useProductStore.ts`
- `src/lib/store/useAnalyticsStore.ts`
- `src/lib/store/useProjectStore.ts`

**Architecture**: Zustand stores, one per domain. See [ARCHITECTURE.md](./ARCHITECTURE.md) for details.

**Key Store**: `useVisualizerStore` — the central state for the entire visualizer experience.

---

## MOD-19: Layout

**Status**: ✅ Active  
**Owner Files**:
- `src/app/layout.tsx` — Root layout
- `src/components/layout/Header.tsx` — Navigation
- `src/components/layout/Footer.tsx` — Footer

**Design System**: Brand colors (red, yellow, gold, brown), Poppins + Cormorant fonts, Tailwind CSS.

---

## Planned Modules (Phase 4)

### MOD-04: Scene Analyzer
**Purpose**: Analyze room photos to detect room type and surfaces  
**Technology**: YOLOv8 object detection  
**Input**: Room photo  
**Output**: Surface classification (floor/wall/ceiling/furniture)

### MOD-06: Perspective Engine
**Purpose**: Compute perspective transform for tile mapping  
**Technology**: OpenCV homography estimation  
**Input**: Depth map + vanishing points  
**Output**: Homography matrix H

### MOD-07: Depth Engine
**Purpose**: Estimate depth map from single room photo  
**Technology**: Depth Anything V2  
**Input**: RGB image  
**Output**: Per-pixel depth values

### MOD-08: Lighting Engine
**Purpose**: Match tile appearance to room lighting  
**Technology**: Intrinsic image decomposition  
**Input**: Room photo  
**Output**: Light multiplier map

### MOD-09: Shadow Engine
**Purpose**: Reconstruct shadows for realistic tile appearance  
**Algorithm**: Shadow casting from detected light source  
**Output**: Shadow overlay map

### MOD-11: Realtime Engine
**Purpose**: Enable fast tile switching with cached AI results  
**Technology**: Depth + perspective caching per image  
**Target**: < 500ms tile switch time

### MOD-12: Export Engine
**Purpose**: Export and share visualizations  
**Technology**: Canvas toDataURL, Supabase Storage, share APIs  
**Output**: PNG download, shareable URL, WhatsApp share
