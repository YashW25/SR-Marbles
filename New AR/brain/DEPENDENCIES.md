# DEPENDENCIES.md — Dependency Registry
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## 1. Frontend / Full-Stack (npm — package.json)

### Runtime Dependencies

| Package | Version | Purpose | Used In |
|---------|---------|---------|---------|
| `next` | 14.2.35 | Full-stack React framework | Entire app |
| `react` | ^18 | UI component library | Entire frontend |
| `react-dom` | ^18 | React DOM renderer | Entire frontend |
| `konva` | ^10.3.0 | 2D canvas drawing library (core) | Visualizer canvas |
| `react-konva` | ^18.2.16 | React bindings for Konva | ManualEditor, PolygonDrawer, TileClipper |
| `use-image` | ^1.1.4 | React hook for loading images | ManualEditor, TileClipper |
| `zustand` | ^5.0.14 | Lightweight state management | All stores |
| `framer-motion` | ^12.41.0 | Animation library | Home page, transitions |
| `@supabase/supabase-js` | ^2.108.2 | Supabase client (DB + Auth + Storage) | QueueService, queueProcessor |
| `@netlify/functions` | ^5.3.0 | Netlify serverless function adapter | Deployment |
| `lucide-react` | ^1.21.0 | Icon library | Controls, ManualEditor, layout |
| `clsx` | ^2.1.1 | Conditional className utility | Components |
| `tailwind-merge` | ^3.6.0 | Merge Tailwind classes safely | Utility usage |
| `dotenv` | ^17.4.2 | Load `.env.local` in Node processes | config.ts, queue worker |

### DevDependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `typescript` | ^5 | TypeScript compiler |
| `@types/node` | ^20 | Node.js type definitions |
| `@types/react` | ^18 | React type definitions |
| `@types/react-dom` | ^18 | React DOM type definitions |
| `tailwindcss` | ^3.4.1 | CSS utility framework |
| `postcss` | ^8 | CSS processing pipeline (required by Tailwind) |
| `eslint` | ^8 | JavaScript/TypeScript linter |
| `eslint-config-next` | 14.2.35 | Next.js ESLint configuration |
| `concurrently` | ^10.0.3 | Run multiple npm scripts in parallel (dev server + worker) |
| `tsx` | ^4.22.4 | Run TypeScript files directly (queue worker) |

---

## 2. Python Dependencies (extractor/requirements.txt)

Used in the **content pipeline only** (offline tile extraction from PDF catalogs).

> Note: Exact versions should be confirmed from `extractor/requirements.txt`

| Package | Purpose |
|---------|---------|
| `pdf2image` | Convert PDF pages to PNG images |
| `Pillow` | Image processing (crop, resize, save) |
| `pytesseract` or `easyocr` | OCR text extraction from images |
| `opencv-python` | Computer vision (layout detection, grid analysis) |
| `numpy` | Numerical operations |
| `tkinter` | Manual audit UI (usually built into Python) |

**Runtime**: Python 3.10+ in `.venv/` virtual environment  
**Not used at application runtime** — offline pipeline only.

---

## 3. External Service Dependencies

| Service | Purpose | Protocol | Auth |
|---------|---------|----------|------|
| Supabase | PostgreSQL database + future storage | HTTPS REST + WebSocket | URL + API Keys |
| OpenWA | WhatsApp Business messaging API | HTTP REST | `X-API-Key` header |
| Netlify | Frontend deployment + CDN | HTTPS | GitHub integration |
| Google Fonts | Typography (Poppins, Cormorant Garamond, Playfair Display) | HTTPS | None |

---

## 4. Font Dependencies (Google Fonts via next/font)

| Font | Weights | Usage |
|------|---------|-------|
| Poppins | 300, 400, 500, 600, 700 | Body text, UI, sans-serif |
| Cormorant Garamond | 300, 400, 500, 600, 700 | Headings, luxury serif |
| Playfair Display | Default | Accent headings |

Loaded via `next/font/google` — self-hosted by Next.js (no external font request at runtime).

---

## 5. Version Constraints & Compatibility

| Constraint | Detail |
|-----------|--------|
| Next.js 14.x | Using App Router (not Pages Router). Do NOT upgrade to Next.js 15 without testing. |
| React 18.x | Concurrent mode features used. React 19 migration requires testing. |
| Konva 10.x | react-konva 18.x is pinned to Konva 10.x. Must upgrade together. |
| Zustand 5.x | Breaking API changes from v4. `create` API changed — do not downgrade. |
| Tailwind 3.x | Tailwind 4 has breaking changes. Do not upgrade without updating config. |

---

## 6. Dependency Audit

### Security Vulnerabilities
Run `npm audit` before each release. Known current state: no critical vulnerabilities.

### Outdated Packages
Run `npm outdated` to check for updates. Always test in development before updating production.

---

## 7. Adding New Dependencies

Before adding any new npm package:
1. Check if functionality already exists in installed packages
2. Verify the package is actively maintained (last commit < 6 months)
3. Check bundle size impact using `bundlephobia.com`
4. Prefer packages with TypeScript support
5. Update this document after installing

**Prohibited packages**:
- Any package that phones home with user data
- Any package with known security vulnerabilities
- Duplicate utilities (e.g., don't add `lodash` if `clsx` or native JS handles it)
