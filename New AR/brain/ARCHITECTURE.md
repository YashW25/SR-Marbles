# ARCHITECTURE.md — System Architecture
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

> **Implementation Contracts**: The final, immutable specifications for the architecture detailed below are stored in [`brain/contracts/`](./contracts/). All future implementation must strictly adhere to those contracts.

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                              │
│   Next.js 14 App Router  │  React 18  │  Tailwind CSS           │
│   Framer Motion          │  WebGL     │  Zustand State          │
└─────────────────────────────┬───────────────────────────────────┘
                              │ HTTP / API Routes
┌─────────────────────────────▼───────────────────────────────────┐
│                       SERVER LAYER                               │
│   Next.js API Routes     │  TypeScript  │  Node.js               │
│   /api/enquiry           │  /api/contact                         │
└──────────────┬────────────────────────────┬──────────┬──────────┘
               │                            │          │
┌──────────────▼──────────┐   ┌─────────────▼──────────▼─────────┐
│    MESSAGING LAYER       │   │       STORAGE LAYER              │
│  OpenWA Self-Hosted API  │   │  Supabase (PostgreSQL)           │
│  WhatsApp Business       │   │  message_queue table             │
│  Queue Worker (tsx)      │   │  ai_cache, user_uploads buckets  │
└─────────────────────────┘   └─────────────▲────────────────────┘
                                            │
                              ┌─────────────▼────────────────────┐
                              │    AI INFERENCE ENGINE (Python)  │
                              │  FastAPI │ PyTorch │ OpenCV      │
                              │  SAM 2 (Segmentation)            │
                              │  Depth Anything V2 (Perspective) │
                              └──────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────────────────┐
│                    CONTENT PIPELINE (Python)                     │
│  PDF Catalog → OCR/Classification → Extraction → JSON + Images  │
│  extractor/ (pdf_reader, page_classifier, extract_raw, audit)   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. Frontend Architecture

### Framework
- **Next.js 14** with App Router
- **React 18** with Server/Client component model
- TypeScript throughout

### Rendering
- **Canvas**: WebGL custom shaders (Phase 4) and Konva.js (fallback)
- **Animations**: Framer Motion for UI transitions
- **Styling**: Tailwind CSS v3 with custom design tokens

### State Management (Zustand Stores)
```
useVisualizerStore     ← Canvas state: image, polygon, selected tile, scale, rotation, grout
useProductStore        ← Product catalog state: products, categories, active product
useAnalyticsStore      ← Client-side analytics: views, visualizations, shares (persisted)
useProjectStore        ← (Placeholder for future project-level state)
```

### Routing (Next.js App Router)
```
/                          → Home page (landing, contact form)
/catalog                   → Tile catalog listing
/catalog/[slug]            → Individual tile product page
/visualizer                → 2D tile visualizer
```

### Component Architecture
```
src/components/
├── layout/
│   ├── Header.tsx           ← Site navigation header
│   └── Footer.tsx           ← Site footer with links
├── catalog/
│   └── EnquireButton.tsx    ← Product enquiry button + modal form
├── shared/
│   ├── ContactForm.tsx      ← General contact form (home page)
│   └── ProductDetailPanel.tsx ← Product info slide-over panel
└── visualizer/
    ├── 2d/
    │   ├── ManualEditor.tsx  ← Main canvas editor (upload, draw, zoom, pan)
    │   ├── PolygonDrawer.tsx ← Polygon point placement and drag
    │   └── TileClipper.tsx  ← Tile texture mapping into polygon region
    └── shared/
        └── Controls.tsx      ← Right panel: tile selector, filters, adjustments
```

---

## 3. Backend Architecture

### API Routes (Next.js Route Handlers)
| Route | Method | Purpose |
|-------|--------|---------|
| `/api/enquiry` | POST | Send product enquiry via WhatsApp |
| `/api/contact` | POST | Send general contact message via WhatsApp |

### Queue Architecture
```
Browser → POST /api/enquiry
              ↓
         QueueService.enqueue()   ← Try Supabase queue first
              ↓ (if queue disabled or fails)
         Direct OpenWA API call
              ↓
         OpenWA → WhatsApp
```

### Background Worker
- `src/workers/queueWorker.ts` runs as a separate process (`npm run worker`)
- Polls `message_queue` table every `QUEUE_INTERVAL_MS` ms
- Processes `PENDING` and `RETRYING` messages in batches
- Retries failed messages up to `QUEUE_MAX_RETRIES` times
- Started with `concurrently` alongside Next.js dev server

---

## 4. AI Inference Architecture (Python / Phase 4)

**Stack**: FastAPI + PyTorch + OpenCV (Deployed on Modal.com)

**Pipeline**:
```
POST /analyze
    ↓
YOLOv11s (Surface detection)
    ↓
SAM 2 ViT-B (Instance Segmentation)
    ↓
Depth Anything V2 Small (Depth Map)
    ↓
OpenCV RANSAC (Homography Computation)
    ↓
Guided Filter (Shadow Mask)
    ↓
Return JSON (Masks + H_matrix) → Supabase Cache
```

---

## 5. Content Pipeline Architecture (Python)

Located in `extractor/`:
```
PDF Catalog
    ↓
pdf_reader.py       → Extract pages as images
    ↓
page_classifier.py  → Classify pages (tile page vs. decorative/index)
    ↓
ocr_engine.py       → Extract text from tile pages (Tesseract/EasyOCR)
    ↓
extract_raw.py      → Parse tile attributes (name, size, finish, ID)
    ↓
metadata_extractor.py → Combine image + text metadata
    ↓
preview_generator.py  → Generate tile texture thumbnails
    ↓
auto_audit.py       → Automated quality audit
    ↓
manual_audit_ui.py  → Tkinter UI for human review
    ↓
json_builder.py     → Output catalog.json + organized images
    ↓
audited_output/     → Final catalog.json + /extracted/ images
```

---

## 6. Storage Architecture

### Local File Storage (Current)
- **Tile textures**: `/public/extracted/[texture].jpg`
- **Catalog data**: `/public/extracted/catalog.json`
- **Static assets**: `/public/` (favicon, icons)

### Supabase Storage (Planned)
- Tile images bucket (CDN-served)
- User-uploaded room images (temporary, auto-expire)
- Visualization exports

---

## 7. Deployment Architecture

| Environment | Platform | Notes |
|-------------|----------|-------|
| Production | Netlify | Next.js via `@netlify/functions` |
| Development | Local | `npm run dev` (Next.js + queue worker) |
| Python Pipeline | Local | Virtual env in `.venv/` |

### Netlify Configuration
- `netlify.toml` — deployment configuration
- `netlify/` — Netlify function overrides (if any)

---

## 8. Authentication Architecture

**Current State**: No authentication (Phase 1)

**Planned (Phase 4+)**:
- Supabase Auth for optional user accounts
- Social login (Google) for save/share features
- Admin dashboard auth for catalog management

---

## 9. Scaling Strategy

| Concern | Current Approach | Future Approach |
|---------|-----------------|-----------------|
| Tile Images | Local `/public/` | Supabase Storage + CDN |
| Catalog Data | Static JSON file | Supabase PostgreSQL |
| WhatsApp Messages | Queue worker | Serverless function + cron |
| AI Models | Not yet deployed | AWS Lambda / Modal.com |
| Canvas Rendering | Client-side Konva | WebGL / Three.js (Phase 4) |

---

## 10. Design System

### Color Tokens (Tailwind custom)
| Token | Value | Usage |
|-------|-------|-------|
| `brand-red` | `#EF4444` | Primary CTA, accents |
| `brand-yellow` | `#FBBF24` | Secondary accents |
| `brand-gold` | `#F5B215` | Highlight color |
| `brand-brown` | `#B58A60` | Warm text accents |
| `text-primary` | `#7F1D1D` | Body text |
| `text-secondary` | `#B45309` | Secondary text |

### Typography
- **Sans**: Poppins (body, UI)
- **Serif**: Cormorant Garamond, Playfair Display (headings, luxury feel)

### Shadows & Effects
- `shadow-premium`: `0 10px 30px -10px rgba(239, 68, 68, 0.1)`
- `gradient-primary`: Red → Yellow horizontal gradient
- Card radius: `20px`
