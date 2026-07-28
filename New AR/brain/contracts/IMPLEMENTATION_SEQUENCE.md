# IMPLEMENTATION_SEQUENCE.md — Implementation Order
> **Brain / Contracts** | AI Tile Visualization Platform  
> Phase: 0.9 | Last Updated: 2026-07-03

---

## Overview
This document defines the strict sequential order in which the remaining phases and modules must be implemented. No phase may begin until its dependencies are fully complete and validated.

---

## Phase 2: Quality & Stability (Next)

**Objective**: Harden the Phase 1 codebase for production.
**Dependencies**: Phase 1 (Complete)

### Sequence:
1. **Module**: Zod Validation Layer
   - Add schemas for `/api/enquiry` and `/api/contact`.
2. **Module**: Rate Limiting & Security
   - Add IP-based rate limit middleware. Add CAPTCHA.
3. **Module**: Performance Optimizations
   - Implement Canvas `createPattern()` for grout rendering to solve mobile lag.
4. **Module**: Testing Infrastructure
   - Setup Vitest. Write tests for `tileUtils.ts` and `useVisualizerStore.ts`.

---

## Phase 3: Dynamic Catalog & CRM

**Objective**: Move static JSON catalog and local queue to Supabase.
**Dependencies**: Phase 2

### Sequence:
1. **Module**: Database Migrations
   - Execute `DATABASE_CONTRACTS.md` SQL scripts in Supabase.
2. **Module**: Catalog Data Seeding
   - Write Node script to upload `catalog.json` and images to Supabase.
3. **Module**: Next.js API Routes (Catalog)
   - Implement `/api/tiles` endpoint.
4. **Module**: Frontend Integration
   - Update `useProductStore` to fetch from `/api/tiles` instead of JSON.
5. **Module**: Admin Dashboard (Basic)
   - UI to view `enquiries` table.

---

## Phase 4: AI Enhancement Layer

**Objective**: Integrate automated floor detection and perspective rendering.
**Dependencies**: Phase 3, Phase 0.75 (Architecture Validated)

### Sequence:
1. **Module**: FastAPI Microservice Skeleton
   - Setup Modal.com config, FastAPI router, and health check.
2. **Module**: AI Models Initialization
   - Load SAM 2 and Depth Anything V2 in FP16.
3. **Module**: Scene Analyzer & Perspective Engine
   - Implement the segmentation and homography Python code.
4. **Module**: Lighting & Shadow Engine
   - Implement Guided Filter Python code.
5. **Module**: WebGL Render Engine (Frontend)
   - Replace Konva with custom WebGL fragment shader for perspective mapping.
6. **Module**: Frontend-to-Backend Integration
   - Implement client-side image downsampling, Supabase upload, and API polling.

---

## Phase 5: Export, Share & Scale

**Objective**: Add social sharing and PDF generation.
**Dependencies**: Phase 4

### Sequence:
1. **Module**: Canvas Export
   - `canvas.toDataURL()` implementation for saving images.
2. **Module**: Shared Visualizations
   - Upload export to Supabase, generate `/share/[id]` dynamic route.
3. **Module**: PDF Quote Generator
   - Generate printable PDF combining tile metadata and rendered image.
