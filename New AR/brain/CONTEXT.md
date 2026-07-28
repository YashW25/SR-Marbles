# CONTEXT.md — 5-Minute Project Onboarding Guide
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03  
> *A new AI agent or developer should understand the entire project within 5 minutes by reading only this file.*

---

## What Is This?

A **web-based tile visualization platform** for **S.R. Marbles & Tiles**, a premium flooring showroom in Bhusawal, Maharashtra, India.

Customers can:
1. Upload a photo of their room
2. Draw a polygon over the floor or wall area
3. Select a tile from the catalog
4. See the tile previewed in their room in real-time
5. Enquire about the product → business owner gets WhatsApp notification

---

## Tech Stack (5 seconds)

| Layer | Technology |
|-------|-----------|
| Framework | Next.js 14 App Router + React 18 + TypeScript |
| Canvas | Konva.js + react-konva (2D tile rendering) |
| State | Zustand (4 stores) |
| Styling | Tailwind CSS + Framer Motion |
| Database | Supabase (PostgreSQL) — message queue only |
| Messaging | OpenWA (WhatsApp automation) |
| Deployment | Netlify |
| Content Pipeline | Python (OCR + PDF → catalog JSON) |

---

## Folder Map (10 seconds)

```
src/
├── app/
│   ├── page.tsx              ← Home page
│   ├── visualizer/page.tsx   ← Tile visualizer
│   ├── catalog/page.tsx      ← Tile catalog listing
│   ├── catalog/[slug]/       ← Individual product pages
│   └── api/
│       ├── enquiry/route.ts  ← Product enquiry → WhatsApp
│       └── contact/route.ts  ← Contact form → WhatsApp
├── components/
│   ├── visualizer/2d/
│   │   ├── ManualEditor.tsx  ← MAIN CANVAS: image + polygon
│   │   ├── PolygonDrawer.tsx ← Click-to-draw polygon tool
│   │   └── TileClipper.tsx  ← Tile texture → polygon fill
│   └── visualizer/shared/
│       └── Controls.tsx      ← Tile selector + adjustment panel
├── lib/
│   ├── store/
│   │   ├── useVisualizerStore.ts  ← Canvas state (image, polygon, tile)
│   │   ├── useProductStore.ts     ← Product catalog state
│   │   └── useAnalyticsStore.ts   ← Client analytics (localStorage)
│   ├── types/tile.ts         ← Tile interface definition
│   └── utils/tileUtils.ts    ← mapCatalogTile(), getAllTiles()
├── services/QueueService.ts  ← Supabase queue insert
├── workers/queueWorker.ts    ← Background WhatsApp queue processor
└── config.ts                 ← All env var configuration

extractor/                    ← Python PDF → tile catalog pipeline
public/extracted/             ← Tile images + catalog.json
brain/                        ← THIS DIRECTORY: project knowledge base
```

---

## Data Flow (30 seconds)

### Visualizer Flow
```
User uploads room photo → ManualEditor stores as blob URL
User clicks → PolygonDrawer adds points to store
User selects tile in Controls → selectedTile updated in store
TileClipper reads polygon + selectedTile → renders texture on canvas
```

### Enquiry Flow
```
User submits enquiry form → POST /api/enquiry
→ Tries to enqueue in Supabase message_queue
→ Fallback: direct POST to OpenWA API
→ OpenWA sends WhatsApp message to business number
```

### Catalog Data Flow
```
PDF Catalogs → extractor/ Python pipeline → catalog.json
catalog.json in /public/extracted/ → getAllTiles() reads it
Tiles displayed in Controls.tsx → user selects
TileClipper loads /extracted/[texture].jpg → renders on canvas
```

---

## Key Files to Know

| File | Why It Matters |
|------|---------------|
| `src/components/visualizer/2d/ManualEditor.tsx` | Main canvas — where all visualization happens |
| `src/components/visualizer/2d/TileClipper.tsx` | Core rendering algorithm |
| `src/components/visualizer/shared/Controls.tsx` | Tile selection + all user controls |
| `src/lib/store/useVisualizerStore.ts` | All canvas state |
| `src/lib/utils/tileUtils.ts` | How JSON → Tile interface mapping works |
| `src/app/api/enquiry/route.ts` | WhatsApp notification system |
| `src/config.ts` | ALL configuration via env vars |
| `public/extracted/catalog.json` | The actual tile catalog data |

---

## Environment Variables Required

```bash
# WhatsApp (required for notifications)
WHATSAPP_NUMBER=9XXXXXXXXX          # Business WhatsApp number(s)
OPENWA_API_URL=http://localhost:2785 # OpenWA server URL
OPENWA_API_KEY=your-api-key
OPENWA_SESSION_ID=default

# Supabase (optional — enables message queue)
NEXT_PUBLIC_SUPABASE_URL=https://xxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...    # SERVER-SIDE ONLY
```

---

## Current State (Phase 1, ~80% complete)

**Working**: Photo upload, polygon drawing, tile selection, texture rendering, scale/rotation, catalog with search/filter, product pages, WhatsApp enquiry/contact, mobile layout, SEO.

**Not yet working**: Grout rendering on canvas, canvas export/download, rate limiting, input validation, tests.

**Next up (Phase 2)**: Tests, security (rate limiting + CAPTCHA + Zod), grout rendering, canvas export.

**Future (Phase 4)**: Auto-segmentation (SAM), depth estimation (Depth Anything), perspective-correct rendering.

---

## How to Run Locally

```bash
cd "d:/Projects/Codes/SR Marble/AR Tiles"
npm install
# Copy .env.example to .env.local and fill in values
npm run dev       # Starts Next.js (port 3000) + queue worker
```

---

## Rules to Follow

1. **Check this brain** before implementing anything
2. **No AI, no server**: Phase 1 is entirely client-side canvas
3. **Never put secrets in client components** (no `OPENWA_API_KEY` in browser)
4. **Update brain docs** after every significant change
5. **Tile data comes from** `catalog.json` — not the dummy `tiles.json` in `src/lib/data/`
6. **Read [DECISIONS.md](./DECISIONS.md)** before changing any architectural choice

---

## Critical Knowledge

1. **Grout state exists but doesn't render** — `groutSize`/`groutColor` in store but `TileClipper` doesn't draw grout lines yet
2. **`useProductStore` is largely unused** in Phase 1 — the visualizer uses `Tile` type, not `Product` type
3. **Tile data source**: `/public/extracted/catalog.json` (from Python pipeline), NOT `src/lib/data/tiles.json` (dummy data)
4. **Mobile canvas**: height is dynamically computed to maintain aspect ratio; not `100vh`
5. **Queue is optional**: App works without Supabase — falls back to direct WhatsApp API
