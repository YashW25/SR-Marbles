# TECHNOLOGY_COMPARISON.md — Technical Stack Evaluation
> **Brain / Research** | AI Tile Visualization Platform  
> Phase: 0.75 | Last Updated: 2026-07-03

---

## Objective

Evaluate the core technology stack required for the AI Tile Visualization Platform across frontend, backend, AI inference, and database layers.

---

## 1. Frontend Framework

| Technology | Next.js (App Router) | Vite + React | Vanilla JS |
|------------|-----------------------|--------------|------------|
| **Architecture** | React Server Components | SPA (Client-side) | Traditional |
| **SEO** | ⭐⭐⭐⭐⭐ (Excellent SSR) | ⭐⭐ (Requires SSR setup) | ⭐ |
| **Bundle Size**| Medium | Small | Smallest |
| **API Routes** | Built-in | Requires separate backend | N/A |
| **Routing** | File-system based | React Router | Manual |
| **Decision** | **SELECTED** | Rejected | Rejected |

**Rationale**: The platform requires strong SEO for the `/catalog` pages to attract organic traffic. Next.js App Router provides Server-Side Rendering (SSR) for the catalog while allowing interactive Client Components for the WebGL Visualizer. The built-in API routes simplify backend deployment.

---

## 2. Real-Time Rendering Engine

| Technology | WebGL (Raw) | Three.js | Konva.js (Canvas 2D) |
|------------|-------------|----------|----------------------|
| **Capability** | 3D / Perspective | 3D / Perspective | 2D Flat only |
| **Performance**| 60fps (fastest) | 60fps | 30fps (heavy scenes) |
| **Bundle Size**| < 10KB | ~600KB | ~150KB |
| **Complexity** | Very High (GLSL) | Medium | Low |
| **Decision** | **SELECTED** | Rejected (too large) | Rejected (no perspective) |

**Rationale**: Phase 4 requires perspective-correct texture mapping (homography). Canvas 2D (Konva) physically cannot do this. Three.js is an excellent library but adds 600KB to the bundle, which harms initial load times. Writing a custom WebGL fragment shader provides maximum performance with minimum bundle size.

---

## 3. Database & Authentication

| Technology | Supabase (PostgreSQL) | Firebase (Firestore) | MongoDB |
|------------|------------------------|----------------------|---------|
| **Data Model**| Relational (SQL) | NoSQL Document | NoSQL Document |
| **Edge Compute**| Edge Functions (Deno) | Cloud Functions | Atlas Triggers |
| **Storage** | Built-in (S3) | Cloud Storage | GridFS / S3 needed |
| **Auth** | Built-in (GoTrue) | Built-in | Custom |
| **Decision** | **SELECTED** | Rejected | Rejected |

**Rationale**: The catalog structure (Tiles, Categories, Enquiries) is highly relational. Supabase provides a full PostgreSQL database, built-in S3-compatible storage for image uploads, and Row Level Security (RLS) for authorization. It aligns perfectly with Next.js.

---

## 4. AI Inference Backend

| Technology | FastAPI (Python) | Node.js / Express | Next.js API |
|------------|------------------|-------------------|-------------|
| **AI Ecosystem**| Native (PyTorch, OpenCV) | Poor (Bindings only) | Poor |
| **Concurrency** | Asyncio / Uvicorn | Event Loop | Serverless timeouts |
| **Dev Speed** | Fast | Slow for ML | Slow for ML |
| **Decision** | **SELECTED** | Rejected | Rejected |

**Rationale**: AI models (SAM 2, Depth Anything) are written in Python using PyTorch. Trying to run these via Node.js bindings is fragile and complex. A dedicated Python FastAPI microservice is the industry standard for serving ML models.

---

## 5. Python Server Deployment

| Technology | Modal.com | AWS EC2 (GPU) | Replicate |
|------------|-----------|---------------|-----------|
| **Billing** | Per millisecond | Per hour (24/7) | Per second |
| **Cold Starts**| 2-5 seconds | None | 15-30 seconds |
| **DevEx** | Excellent (CLI) | Poor (SSH, Docker) | Good |
| **Custom Code**| Full control | Full control | Limited (Templates) |
| **Decision** | **SELECTED** | Rejected | Rejected |

**Rationale**: Modal allows deploying custom Python code directly to serverless GPUs with very fast cold starts. It prevents paying for a 24/7 GPU instance (which costs hundreds of dollars) while the app is in the early growth phase.

---

## Complete Stack Selection

1. **Frontend**: Next.js 14 (App Router), React, TailwindCSS
2. **State Management**: Zustand (lightweight, fast for visualizer state)
3. **Rendering**: WebGL (custom shaders) + React wrapper
4. **Database & Storage**: Supabase
5. **API Layer**: Next.js Route Handlers (for DB/Business logic)
6. **AI Microservice**: Python, FastAPI, PyTorch, OpenCV
7. **AI Deployment**: Modal.com (Serverless GPUs)
8. **WhatsApp Integration**: OpenWA (Existing Node.js implementation)
