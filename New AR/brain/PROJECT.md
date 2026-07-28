# PROJECT.md — Vision, Mission & Objectives
> **AI Tile Visualization Platform** | S.R. Marbles & Tiles  
> Document Owner: Project Brain | Last Updated: 2026-07-03

---

## 1. Vision

To become India's most immersive and intelligent tile visualization platform — enabling customers to experience premium marble, granite, and tile products in their own rooms before purchase, powered by AI-driven scene understanding and real-time rendering.

---

## 2. Mission

S.R. Marbles & Tiles is a premium showroom in Bhusawal, Maharashtra, India. Our mission is to bridge the physical showroom experience with the digital world, empowering every customer — whether they visit in person or browse online — to make confident, beautiful flooring and wall decisions through cutting-edge augmented reality and AI visualization tools.

---

## 3. Business Context

| Field | Detail |
|-------|--------|
| Business Name | S.R. Marbles & Tiles |
| Location | Near Nata College & Water Tank, Kutchery, Bhusawal - 425201, Maharashtra |
| Phone | +91 9595422689 |
| Email | srmarblesbhusawal@gmail.com |
| Website | https://www.srmarbles.in |
| Hours | Daily, 9:00 AM – 8:00 PM |
| Coordinates | 21.0288337°N, 75.7773162°E |

---

## 4. Product Categories

| Category | Description |
|----------|-------------|
| Rajasthan Marble | Premium natural marble from Rajasthan — Makrana, Morwad, etc. |
| Vitrified Tiles | High-gloss, durable tiles for floors and walls |
| Ceramic Tiles | Glazed tiles for walls and bathrooms |
| Granite | Natural stone for floors, countertops, and exterior |
| Designer Wall Tiles | Decorative tiles for accent walls and bathrooms |

---

## 5. User Personas

### Persona 1 — The Home Owner (Primary)
- **Name**: Priya, 32, Bhusawal
- **Goal**: Renovating kitchen/bathroom; wants to see how tiles will look in her space
- **Pain**: Visits 4+ showrooms without certainty; tiles look different on the wall vs. on the floor
- **Job-to-be-Done**: Upload a photo of her room and see tiles on her actual floor instantly
- **Device**: Mobile-first (Android)

### Persona 2 — The Interior Designer (Professional)
- **Name**: Rahul, 28, Jalgaon
- **Goal**: Needs to quickly visualize tile options for client presentations
- **Pain**: Takes hours to manually create mockups in Photoshop
- **Job-to-be-Done**: Fast tile selection + visualization + shareable output for clients
- **Device**: Desktop (Chrome)

### Persona 3 — The Contractor / Builder (Bulk Buyer)
- **Name**: Suresh, 45, Bhusawal
- **Goal**: Selects tiles for construction projects in large quantities
- **Pain**: Hard to compare finishes and sizes without samples
- **Job-to-be-Done**: Browse full catalog, filter by application/finish/size, get product details quickly
- **Device**: Mobile or tablet

---

## 6. Core Product Features

### Phase 0 (COMPLETE) — Project Brain
- [x] Architectural knowledge base
- [x] All brain documents initialized

### Phase 1 (IN PROGRESS) — 2D Tile Visualizer
- [x] Room photo upload
- [x] Manual polygon drawing on canvas (Konva.js)
- [x] Tile texture mapping into drawn region
- [x] Tile scale and rotation controls
- [x] Grout size and color customization
- [x] Tile catalog with search, filter by category/color/size/application
- [x] Pagination of tile catalog
- [x] Mobile responsive layout
- [x] Canvas zoom and pan (mouse wheel + drag)
- [ ] Canvas export / download as image
- [ ] Share visualization via link

### Phase 2 (PLANNED) — Tile Catalog System
- [x] Static JSON-based tile catalog (`catalog.json`)
- [x] Tile extraction pipeline (Python, PDF → images → JSON)
- [x] Product detail page with slug routing
- [x] Enquiry form on product page → WhatsApp notification
- [ ] Supabase-backed dynamic catalog

### Phase 3 (PLANNED) — WhatsApp Notification System
- [x] Product enquiry API (`/api/enquiry`)
- [x] Contact form API (`/api/contact`)
- [x] OpenWA integration for WhatsApp messaging
- [x] Queue-based message delivery (Supabase)
- [x] Queue worker process
- [x] Direct API fallback
- [ ] Delivery status tracking
- [ ] Read receipts

### Phase 4 (PLANNED) — AI Enhancement Layer
- [ ] Automatic floor/wall detection (segmentation)
- [ ] Depth estimation for perspective correction
- [ ] Lighting adaptation to match room conditions
- [ ] Shadow reconstruction under tiles
- [ ] Reflection preservation for glossy surfaces

### Phase 5 (PLANNED) — Export & Share
- [ ] Download visualization as PNG/JPEG
- [ ] Generate sharable public link
- [ ] Share to WhatsApp / social media
- [ ] PDF quote generation

---

## 7. Success Criteria

| Metric | Target |
|--------|--------|
| Time to first visualization | < 30 seconds |
| Tile catalog size | 100+ products |
| Mobile usability score | > 80/100 |
| WhatsApp enquiry delivery rate | > 95% |
| Page load time | < 2 seconds |
| SEO organic ranking | Top 3 in Bhusawal tile queries |

---

## 8. Constraints

- All tile images served from `/public/extracted/` (local, not CDN)
- WhatsApp delivery via OpenWA (self-hosted) or direct API
- Primary market: Bhusawal, Jalgaon, Maharashtra, India
- Language: English UI (Hindi customer enquiries via WhatsApp)
- No user accounts in Phase 1 (anonymous visualizer)
