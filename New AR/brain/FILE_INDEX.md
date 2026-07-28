# FILE_INDEX.md — Complete File Inventory
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03  
> **Auto-update required**: Add every new file; mark deleted files with [DELETED]

---

## Project Root (`d:/Projects/Codes/SR Marble/AR Tiles/`)

| File | Purpose | Module | Notes |
|------|---------|--------|-------|
| `package.json` | npm dependencies and scripts | Build System | Dev: next+worker; prod: start |
| `package-lock.json` | Exact dependency lockfile | Build System | Commit to git |
| `tsconfig.json` | TypeScript compiler config | Build System | Strict mode |
| `next.config.mjs` | Next.js configuration | Framework | Module aliases, image domains |
| `tailwind.config.ts` | Tailwind CSS + design tokens | Styling | Brand colors, shadows, fonts |
| `postcss.config.mjs` | PostCSS pipeline (for Tailwind) | Styling | Required by Tailwind |
| `.eslintrc.json` | ESLint rules | Code Quality | Next.js rules |
| `netlify.toml` | Netlify deployment config | Deployment | — |
| `.env.example` | Template for env vars | Configuration | Safe to commit |
| `.env.local` | Actual secrets | Configuration | **NEVER commit** |
| `.gitignore` | Git exclusion rules | VCS | node_modules, .next, .env.local |
| `.gitattributes` | Git attributes | VCS | Line ending settings |
| `next-env.d.ts` | Next.js type declarations | TypeScript | Auto-generated |
| `swagger.json` | API specification (Swagger) | Documentation | OpenAPI format |
| `LICENSE` | Project license | Legal | — |
| `README.md` | Project readme | Documentation | Public-facing |

---

## Source (`src/`)

### Application Layer (`src/app/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `app/layout.tsx` | Root layout (Header, Footer, fonts, metadata) | Header, Footer, next/font | Layout |
| `app/page.tsx` | Home page (hero, info cards, contact form) | ContactForm, framer-motion | Home |
| `app/globals.css` | Global CSS reset + CSS variables | — | Styling |
| `app/robots.ts` | Dynamic robots.txt generator | — | SEO |
| `app/sitemap.ts` | Dynamic sitemap.xml generator | tileUtils | SEO |
| `app/favicon.ico` | Site favicon | — | Assets |
| `app/icon.png` | Site icon (PWA) | — | Assets |

### API Routes (`src/app/api/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `app/api/enquiry/route.ts` | Product enquiry → WhatsApp | QueueService, Config | Notification |
| `app/api/contact/route.ts` | General contact → WhatsApp | Config (direct OpenWA) | Notification |

### Pages (`src/app/[page]/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `app/catalog/page.tsx` | Tile catalog listing page | tileUtils, EnquireButton | Catalog |
| `app/catalog/[slug]/page.tsx` | Individual tile product page | tileUtils, EnquireButton | Catalog |
| `app/visualizer/page.tsx` | AR/2D visualizer page | ManualEditor (dynamic), Controls | Visualizer |

---

### Components (`src/components/`)

#### Layout Components (`src/components/layout/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `components/layout/Header.tsx` | Site navigation header | next/link, lucide-react | Layout |
| `components/layout/Footer.tsx` | Site footer | next/link | Layout |

#### Shared Components (`src/components/shared/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `components/shared/ContactForm.tsx` | General contact form with validation | — | Contact |
| `components/shared/ProductDetailPanel.tsx` | Product info slide-over panel | useProductStore | Catalog |

#### Catalog Components (`src/components/catalog/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `components/catalog/EnquireButton.tsx` | Enquiry button + modal form | — | Catalog |

#### Visualizer Components (`src/components/visualizer/2d/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `components/visualizer/2d/ManualEditor.tsx` | Main canvas: upload, draw, zoom, pan | react-konva, useVisualizerStore | Visualizer |
| `components/visualizer/2d/PolygonDrawer.tsx` | Polygon vertex drawing and editing | react-konva, useVisualizerStore | Visualizer |
| `components/visualizer/2d/TileClipper.tsx` | Tile texture mapping into polygon | react-konva, use-image | Visualizer |

#### Shared Visualizer Components (`src/components/visualizer/shared/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `components/visualizer/shared/Controls.tsx` | Tile selector, filters, adjustments | useVisualizerStore, tileUtils | Visualizer |

---

### Library (`src/lib/`)

#### Type Definitions (`src/lib/types/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `lib/types/tile.ts` | `Tile` interface definition | — | Core Types |

#### Zustand Stores (`src/lib/store/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `lib/store/useVisualizerStore.ts` | Canvas state (image, polygon, tile, grout) | zustand, tile.ts | State |
| `lib/store/useProductStore.ts` | Product catalog state (unused in Phase 1) | zustand | State |
| `lib/store/useAnalyticsStore.ts` | Client analytics (persisted to localStorage) | zustand/middleware | State |
| `lib/store/useProjectStore.ts` | Project-level state (placeholder) | zustand | State |

#### Data Files (`src/lib/data/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `lib/data/tiles.json` | **Dummy** tile data (4 items, NOT real catalog) | — | ⚠️ Legacy/Unused |

#### Utility Functions (`src/lib/utils/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `lib/utils/tileUtils.ts` | mapCatalogTile(), getAllTiles(), getTileBySlug() | catalog.json, tile.ts | Catalog |

#### Queue (`src/lib/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `lib/queueProcessor.ts` | Poll and process Supabase message queue | supabase-js, config | Queue |
| `lib/seoKeywords.ts` | SEO keyword arrays and utility functions | — | SEO |

---

### Services (`src/services/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `services/QueueService.ts` | Enqueue messages into Supabase | supabase-js, config | Queue |

---

### Workers (`src/workers/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `workers/queueWorker.ts` | Background worker script (runs via tsx) | queueProcessor | Queue |

---

### Configuration (`src/`)

| File | Purpose | Dependencies | Module |
|------|---------|-------------|--------|
| `config.ts` | Centralized env var configuration + validation | dotenv | Configuration |

---

## Public Assets (`public/`)

| File/Dir | Purpose | Module |
|----------|---------|--------|
| `public/extracted/catalog.json` | **Real tile catalog** (from Python pipeline) | Catalog |
| `public/extracted/[texture].jpg` | Tile texture images | Visualizer |
| `public/favicon.ico` | Browser tab icon | Assets |

---

## Python Extractor (`extractor/`)

| File | Purpose | Module |
|------|---------|--------|
| `extractor/config.py` | Configuration for extractor | Pipeline |
| `extractor/pdf_reader.py` | Convert PDF pages to images | Pipeline |
| `extractor/page_classifier.py` | Classify page types | Pipeline |
| `extractor/ocr_engine.py` | OCR text from tile images | Pipeline |
| `extractor/├── extractor/            # Python Offline Tile Extractor Pipeline
│   ├── page_classifier.py
│   ├── extract_raw.py
│   ├── ocr_engine.py
│   ├── metadata_extractor.py
│   └── preview_generator.py
│
├── backend/              # Python FastAPI Production Server
│   ├── app/
│   │   ├── api/          # API routers and endpoints
│   │   ├── core/         # Config, logging, middleware, exceptions
│   │   ├── db/           # Supabase client foundation
│   │   ├── schemas/      # Pydantic validation models
│   │   ├── services/     # Business logic (upload, storage, jobs)
│   │   └── main.py       # FastAPI application entry
│   ├── tests/            # Pytest test suite
│   ├── Dockerfile
│   └── docker-compose.yml
│
└── public/               # Static Assetsile thumbnails | Pipeline |
| `extractor/auto_audit.py` | Automated quality audit | Pipeline |
| `extractor/manual_audit_ui.py` | Tkinter manual review UI | Pipeline |
| `extractor/json_builder.py` | Build final catalog.json | Pipeline |
| `extractor/utils.py` | Shared utilities | Pipeline |
| `extractor/test.py` | Pipeline tests | Pipeline |
| `extractor/requirements.txt` | Python dependencies | Pipeline |
| `extractor/audited_output/` | Final output (catalog.json + images) | Pipeline |

---

## Brain Directory (`brain/`)

| File | Purpose |
|------|---------|
| `brain/README.md` | Brain index and usage guide |
| `brain/PROJECT.md` | Vision, mission, personas, features |
| `brain/ARCHITECTURE.md` | System architecture diagrams |
| `brain/PIPELINE.md` | Rendering pipeline documentation |
| `brain/DATABASE.md` | Database schema and relationships |
| `brain/API.md` | All API endpoints |
| `brain/AI_MODELS.md` | AI model registry |
| `brain/RENDER_ENGINE.md` | Rendering engine internals |
| `brain/SECURITY.md` | Security architecture |
| `brain/DEPENDENCIES.md` | All dependencies |
| `brain/CODING_STANDARDS.md` | Development standards |
| `brain/DECISIONS.md` | Architecture decision log |
| `brain/CHANGELOG.md` | Project change history |
| `brain/BACKLOG.md` | Feature backlog |
| `brain/RISKS.md` | Risk register |
| `brain/TESTING.md` | Testing strategy |
| `brain/ROADMAP.md` | Development roadmap |
| `brain/CONTEXT.md` | 5-minute onboarding guide |
| `brain/PROGRESS.md` | Sprint progress tracker |
| `brain/FILE_INDEX.md` | This file |
| `brain/MODULES.md` | Module documentation |
| `brain/STATE.json` | Machine-readable project state |

---

## File Count Summary

| Category | Count |
|----------|-------|
| Source TypeScript (.ts/.tsx) | ~25 files |
| Configuration files | ~8 files |
| Python extractor files | 13 files |
| Brain documents | 21 files |
| Public assets | catalog.json + N tile images |
| **Total tracked** | **~67+ files** |
