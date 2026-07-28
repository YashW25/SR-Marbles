# CACHE_CONTRACTS.md — Caching Strategy
> **Brain / Contracts** | AI Tile Visualization Platform  
> Phase: 0.9 | Last Updated: 2026-07-03

---

## 1. Scene Cache (Supabase Storage + DB)

**Purpose**: Prevents re-running the heavy AI pipeline when a user uploads the same photo multiple times (or refreshes the page).

- **Key Format**: SHA-256 hash of the first 100KB of the image file (e.g., `a1b2c3d4e5f6g7h8`).
- **Location**: 
  - Metadata: Supabase table `visualization_sessions`
  - Images: Supabase Storage bucket `ai_cache`
- **Lifetime**: 7 days.
- **Invalidation**: Auto-deletes via `pg_cron` schedule and Storage object lifecycle rules.
- **Maximum Size**: ~500KB per session (compressed PNG masks).

---

## 2. Tile Catalog Cache (Zustand + Next.js Data Cache)

**Purpose**: Instant loading of the tile catalog for browsing and filtering.

- **Location**: Client-side memory (Zustand `useProductStore`) + Next.js ISR (Incremental Static Regeneration).
- **Lifetime**: Next.js cache revalidates every 3600 seconds (1 hour).
- **Invalidation**: On-demand invalidation via `/api/revalidate` when admin updates the Supabase `tiles` table.

---

## 3. Tile Texture Cache (Browser HTTP Cache)

**Purpose**: Prevents re-downloading high-res tile textures when switching between them.

- **Location**: Browser Disk Cache / Supabase CDN.
- **Key Format**: Supabase storage URL.
- **Lifetime**: 1 year (Immutable).
- **Header**: `Cache-Control: public, max-age=31536000, immutable`
- **Invalidation**: Filenames include content hash; changing a tile creates a new filename. No manual invalidation required.

---

## 4. Render Cache (Client-Side)

**Purpose**: Holds the currently active WebGL textures in GPU memory.

- **Location**: GPU VRAM.
- **Lifetime**: Duration of the visualization session.
- **Cleanup**: React `useEffect` cleanup MUST call `gl.deleteTexture()` and `URL.revokeObjectURL()` when the component unmounts to prevent mobile Safari memory crashes.
