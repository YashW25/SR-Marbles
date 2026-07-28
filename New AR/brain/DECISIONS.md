# DECISIONS.md — Architecture Decision Log
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03  
> **⚠️ This log is IMMUTABLE. Never delete or modify past decisions. Only append.**

---

## Decision Format

Each decision follows this template:
```
## ADR-[NNN]: [Short Title]
- **Date**: YYYY-MM-DD
- **Status**: ACCEPTED | SUPERSEDED | DEPRECATED
- **Superseded by**: ADR-[NNN] (if applicable)
```

---

## ADR-001: Use Next.js 14 App Router (not Pages Router)

- **Date**: 2026-06-01 (estimated project start)
- **Status**: ACCEPTED
- **Context**: Needed a React-based full-stack framework that supports both static pages and API routes without a separate backend server.
- **Decision**: Use Next.js 14 with App Router. All pages in `src/app/`, API routes in `src/app/api/`.
- **Alternatives Considered**:
  - Next.js Pages Router — older, less optimal for this project
  - Vite + Express — requires separate deployment for API
  - Remix — less ecosystem maturity for this use case
- **Reason**: App Router provides native TypeScript support, layouts, streaming, and combined frontend+backend in a single deployment. Netlify supports it natively.
- **Impact**: All routing follows App Router conventions. Server Components available. `"use client"` required for interactive components.

---

## ADR-002: Use Konva.js for Canvas Rendering (not WebGL/Three.js)

- **Date**: 2026-06-01 (estimated)
- **Status**: ACCEPTED
- **Context**: Needed a canvas library for polygon drawing and tile texture mapping in the browser.
- **Decision**: Use Konva.js + react-konva.
- **Alternatives Considered**:
  - Three.js — 3D-focused, overkill for 2D Phase 1; harder to implement simple polygon clipping
  - Fabric.js — less maintained, fewer TypeScript types
  - Raw Canvas 2D API — no React integration, more boilerplate
  - Paper.js — good but less React ecosystem support
- **Reason**: Konva.js is purpose-built for 2D canvas with React integration. Supports layers, shapes, events, drag-drop natively. react-konva provides clean declarative API.
- **Impact**: Tile rendering is 2D flat projection (no WebGL). Phase 4 may require migration to Three.js for perspective-correct 3D rendering.

---

## ADR-003: Use Zustand for State Management (not Redux/Context)

- **Date**: 2026-06-01 (estimated)
- **Status**: ACCEPTED
- **Context**: Needed global state for visualizer (selected tile, polygon, image) and analytics.
- **Decision**: Use Zustand v5.
- **Alternatives Considered**:
  - Redux Toolkit — too verbose for this scale; overkill
  - React Context — performance concerns with frequent canvas updates; prop drilling
  - Jotai — good alternative but Zustand chosen for familiarity
- **Reason**: Zustand is minimal, TypeScript-native, no boilerplate, supports middleware (persist), and integrates well with Next.js client components.
- **Impact**: All global state in `src/lib/store/`. Stores are named `use[Domain]Store`. `persist` middleware for analytics.

---

## ADR-004: Use Supabase for Database and Queue (not raw PostgreSQL or Redis)

- **Date**: 2026-06-01 (estimated)
- **Status**: ACCEPTED
- **Context**: Needed persistent message queue for WhatsApp delivery reliability.
- **Decision**: Use Supabase (managed PostgreSQL) with `@supabase/supabase-js`.
- **Alternatives Considered**:
  - Redis Queue (Bull/BullMQ) — requires separate Redis server; infrastructure overhead
  - Raw PostgreSQL — requires server provisioning
  - Firebase Firestore — NoSQL, less ideal for structured queue data
  - In-memory queue — data lost on server restart
- **Reason**: Supabase provides hosted PostgreSQL with a simple SDK. Realtime subscriptions available for future use. Free tier sufficient for current scale. No additional infrastructure.
- **Impact**: Queue requires `SUPABASE_SERVICE_ROLE_KEY` on server. App degrades gracefully if Supabase unavailable (direct API fallback).

---

## ADR-005: Use OpenWA for WhatsApp Messaging (not Twilio/Official API)

- **Date**: 2026-06-01 (estimated)
- **Status**: ACCEPTED
- **Context**: Business needs to receive WhatsApp enquiries from customers.
- **Decision**: Use OpenWA self-hosted REST API.
- **Alternatives Considered**:
  - Twilio WhatsApp API — requires paid Twilio account + WhatsApp Business approval; higher cost
  - WhatsApp Business Cloud API (Meta official) — requires business verification; complex setup
  - Telegram bot — wrong platform; customers use WhatsApp
- **Reason**: OpenWA allows using an existing WhatsApp number without requiring official WhatsApp Business API approval. Lower cost. Already familiar to the business.
- **Risk**: OpenWA is not officially supported by Meta. May be blocked. Mitigation: fallback to contact form email (planned).
- **Impact**: WhatsApp number and API key stored as env vars. Queue system buffers messages during OpenWA downtime.

---

## ADR-006: Static JSON Tile Catalog (not CMS or Database)

- **Date**: 2026-06-01 (estimated)
- **Status**: ACCEPTED — will be SUPERSEDED by Phase 3
- **Context**: Needed a tile catalog for the visualizer. Tiles come from physical PDF catalogs.
- **Decision**: Use a static `catalog.json` file in `/public/extracted/`.
- **Alternatives Considered**:
  - Supabase database — not needed for read-only Phase 1
  - Contentful/Sanity CMS — overkill; external dependency; cost
  - Hardcoded JSON in TypeScript — harder to update without code changes
- **Reason**: Maximum simplicity for Phase 1. Python pipeline outputs JSON. Next.js can import and serve static JSON with zero latency.
- **Impact**: `getAllTiles()` reads from JSON. No database queries in Phase 1. Updating catalog requires re-running Python pipeline + redeploy.
- **Planned Supersession**: ADR-006 will be superseded when Phase 3 migrates catalog to Supabase.

---

## ADR-007: Manual Polygon Drawing (not Auto-Segmentation)

- **Date**: 2026-06-01 (estimated)
- **Status**: ACCEPTED — will be SUPERSEDED by Phase 4
- **Context**: Phase 1 visualizer needs a way to define the region where tiles are applied.
- **Decision**: User manually draws a polygon by clicking points on the canvas.
- **Alternatives Considered**:
  - SAM auto-segmentation — not feasible for Phase 1 without AI infrastructure
  - Click-to-fill (flood fill) — requires AI or color-segmentation; complex to implement reliably
  - Rectangle selection — too imprecise for room floors/walls
- **Reason**: Manual polygon is reliable, works on any room photo, requires no server, and is available immediately in Phase 1. Expected 15–30 second workflow per session.
- **Impact**: User experience requires more manual effort than AI auto-detection. Acceptable trade-off for Phase 1.
- **Planned Supersession**: ADR-007 will be superseded when Phase 4 adds SAM auto-segmentation.

---

## ADR-008: Netlify for Deployment (not Vercel)

- **Date**: 2026-06-01 (estimated)
- **Status**: ACCEPTED
- **Context**: Need to deploy the Next.js app with API routes.
- **Decision**: Deploy to Netlify using `@netlify/functions`.
- **Alternatives Considered**:
  - Vercel — optimal for Next.js but costs more at scale; less flexible for custom functions
  - AWS Amplify — more complex setup
  - Self-hosted (VPS) — requires server management
- **Reason**: Netlify free tier supports Next.js with API routes. Team already familiar with Netlify workflow.
- **Impact**: `netlify.toml` configuration required. Some Next.js features may need Netlify-specific adapters. Edge functions not currently used.

---

## ADR-009: Client-Side Image Processing Only (no server upload)

- **Date**: 2026-06-01 (estimated)
- **Status**: ACCEPTED
- **Context**: User needs to upload a room photo for the visualizer.
- **Decision**: Process images entirely client-side using `URL.createObjectURL()`. Never upload to server.
- **Alternatives Considered**:
  - Upload to Supabase Storage — adds latency; privacy concerns; storage costs
  - Upload to server for AI processing — necessary for Phase 4 but not Phase 1
- **Reason**: No server needed for Phase 1's manual polygon approach. Eliminates privacy concerns (user's room photo never leaves their device).
- **Impact**: Image data is lost on page refresh. No server processing possible. Phase 4 will require server upload for AI segmentation.

---

## ADR-010: No User Authentication in Phase 1

- **Date**: 2026-06-01 (estimated)
- **Status**: ACCEPTED — will be SUPERSEDED by Phase 4
- **Context**: The visualizer is a marketing tool for a physical showroom. No user accounts needed initially.
- **Decision**: No authentication, no user accounts, no session management in Phase 1.
- **Alternatives Considered**:
  - Supabase Auth — can be added later without architectural changes
  - NextAuth.js — premature for Phase 1
- **Reason**: Authentication adds complexity and friction. Primary use case (browse tiles, visualize, enquire) requires no login. Analytics tracked client-side in localStorage.
- **Impact**: No user-specific data stored server-side. All personalization is session-based. WhatsApp enquiries capture contact info manually.

---

## ADR-011: Use SAM 2 for Auto-Segmentation
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Need to automatically mask floor and wall regions from room photos.
- **Decision**: Use SAM 2 (ViT-B) with spatial heuristics, fallback to Grounded-SAM.

## ADR-012: Use Depth Anything V2 for Perspective
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Need to understand floor perspective (homography) without relying on visible tile lines.
- **Decision**: Use Depth Anything V2 to extract relative depth, then RANSAC plane fitting to extract surface normal and compute OpenCV homography.

## ADR-013: Use Depth+RANSAC → OpenCV Homography
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Need to compute 8-DOF perspective transform for floor texture mapping.
- **Decision**: Extract 3D plane equation from depth map using RANSAC, project 4 corner points to image space, compute homography matrix.

## ADR-014: Hybrid Server-Side Python + Client-Side WebGL Rendering
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Need fast AI inference + 60fps real-time texture mapping.
- **Decision**: Python FastAPI backend computes AI masks and Homography matrix (once per image). Browser WebGL shader applies the matrix and renders the texture in real-time.

## ADR-015: Migrate from Konva.js to WebGL for Phase 4 Rendering
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Canvas 2D (Konva) does not support 8-DOF perspective transforms.
- **Decision**: Replace `TileClipper.tsx` with a custom WebGL fragment shader.

## ADR-016: Use Multiplicative Illumination Transfer
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Need to adapt tile texture lighting to match the room photo.
- **Decision**: Extract mean luminance and color temperature from the original floor region, apply multiplicatively to the tile texture in LAB color space based on finish type.

## ADR-017: Two-Stage Shadow Processing
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Need to preserve shadows over the new tile texture.
- **Decision**: Use Guided Filter on the server to extract an alpha shadow mask. Apply mask in the client-side WebGL shader.

## ADR-018: Guided Filter for Object Preservation
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Binary segmentation masks create jagged edges around furniture.
- **Decision**: Use Guided Filter on the server to feather the floor mask boundary along image edges, creating a soft alpha matte for compositing.

## ADR-019: Content-Hash Based Session Caching
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Avoid re-running 5-second AI pipeline when user re-uploads the same image.
- **Decision**: Hash the first 100KB of the image client-side, use hash as session ID to fetch cached AI results from Supabase.

## ADR-020: Local File System Storage for Development
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Need to run AI pipeline locally without Supabase bandwidth limits.
- **Decision**: Create an abstracted Storage interface that writes to `tmp/` in development and Supabase in production.

## ADR-021: Client-Side Downsampling
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Uploading 12MB phone photos is slow and crashes the AI worker.
- **Decision**: Downsample images to max 1024x1024 using browser Canvas API before network upload.

## ADR-022: FP16 Precision for PyTorch Inference
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Need to minimize AI inference latency on GPU.
- **Decision**: Run SAM 2 and Depth Anything V2 in FP16 precision, exported to ONNX Runtime.

## ADR-023: Phase 0.9 Implementation Contracts
- **Date**: 2026-07-03
- **Status**: ACCEPTED
- **Context**: Need to remove ambiguity before executing backend implementation phases.
- **Decision**: Created 10 formal contract documents in `brain/contracts/` covering APIs, Database, Caches, Jobs, Storage, Security, Performance, Error Handling, Modules, and Sequence. These contracts are immutable during implementation unless an ADR is explicitly approved.
