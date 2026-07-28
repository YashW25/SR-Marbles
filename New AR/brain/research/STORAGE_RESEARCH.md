# STORAGE_RESEARCH.md — File & State Storage Strategy
> **Brain / Research** | AI Tile Visualization Platform  
> Phase: 0.75 | Last Updated: 2026-07-03

---

## Problem Statement

The AI Visualizer pipeline generates significant data during the analysis phase (masks, depth maps, homography matrices). Processing this data is slow and expensive. 

If a user uploads an image, visualizes a tile, closes the browser, and returns the next day to upload the *same* image, the system should not re-run the 5-second AI pipeline.

The system needs a storage strategy for:
1. User-uploaded original images
2. Pre-computed AI results (the "Scene Cache")
3. Generated visualization exports (for sharing)
4. Local development vs. Production environments

---

## Candidate Storage Solutions

### 1. Browser LocalStorage / IndexedDB (Client-side)

Store the AI output directly in the user's browser.

**Strengths**:
- Zero server cost
- Instant retrieval
- Completely private

**Weaknesses**:
- Max storage limit (LocalStorage: 5MB, IndexedDB: ~50MB reliable)
- A single 1080p image + depth map + masks = ~2-3MB
- Lost if user clears cache or uses a different device
- Cannot share visualizer sessions via URL

### 2. Supabase Storage (Production Object Storage)

Standard S3-compatible object storage integrated with our Supabase database.

**Strengths**:
- Unified auth and access control (RLS)
- Unlimited scale
- CDN caching built-in
- Enables cross-device sharing

**Weaknesses**:
- Bandwidth costs
- Slightly higher latency than local cache

### 3. Redis / Memcached (Ephemeral Server Cache)

Store AI results in memory on the backend.

**Strengths**:
- Extremely fast access for the AI worker
- Auto-expiring data

**Weaknesses**:
- High cost for storing large base64 image strings
- Overkill for our scale
- Data loss on server restart

---

## Recommended Storage Architecture

We will use a hybrid approach: **Supabase Database + Supabase Storage**.

### Concept: The `visualization_session`

When an image is uploaded, it is hashed (SHA-256). This hash becomes the primary key for the session.

```typescript
interface VisualizationSession {
  id: string;              // UUID
  image_hash: string;      // SHA-256 of original image file
  
  // Stored in Supabase DB (JSONB)
  metadata: {
    room_type: string;
    surfaces: {
      label: string;
      confidence: number;
      polygon: Point[];
    }[];
    homography_matrix: number[];  // 9 floats
  };
  
  // Stored in Supabase Storage buckets
  paths: {
    original_image: string;       // uploads/{image_hash}.jpg
    soft_floor_mask: string;      // masks/{image_hash}_floor.png
    shadow_mask: string;          // masks/{image_hash}_shadow.png
  };
  
  created_at: string;
  expires_at: string;             // Auto-delete after 7 days
}
```

### Storage Buckets Required

1. **`user_uploads`**: Temporary storage for original room photos.
   - Access: Public read, Anon write (with rate limits).
   - Lifecycle: Auto-delete objects older than 7 days.
2. **`ai_cache`**: Processed masks and depth maps.
   - Access: Public read, Service Role write.
   - Lifecycle: Auto-delete objects older than 7 days.
3. **`shared_visualizations`**: Final composited PNGs that users generate to share on WhatsApp.
   - Access: Public read, Anon write.
   - Lifecycle: Auto-delete objects older than 30 days.

### Image Hashing Strategy

To prevent redundant AI processing, we hash the file *content* before upload:

```typescript
// Client-side hashing before upload
async function hashFile(file: File): Promise<string> {
  const buffer = await file.arrayBuffer();
  // Only hash the first 100KB for speed on mobile
  const slice = buffer.slice(0, 100000); 
  const hashBuffer = await crypto.subtle.digest('SHA-256', slice);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
}
```

**Upload Flow**:
1. User selects image
2. Client hashes image → `hash123`
3. Client calls `GET /api/ai/session?hash=hash123`
4. If exists: Return cached masks/homography immediately (0s wait!)
5. If not exists: Upload to `user_uploads/hash123.jpg` → Call AI Analysis pipeline (5s wait)

---

## Local Development Storage

During development, relying on Supabase Storage slows down the iteration cycle and consumes bandwidth.

**Strategy**: `LocalFileSystemStorage` for development, `SupabaseStorage` for production.

```typescript
// src/lib/storage/index.ts
import { LocalStorageProvider } from './local';
import { SupabaseStorageProvider } from './supabase';
import { Config } from '@/config';

export const Storage = Config.isProduction 
  ? new SupabaseStorageProvider() 
  : new LocalStorageProvider(path.join(process.cwd(), 'tmp/uploads'));
```

The `LocalFileSystemStorage` will write to a `.gitignore`d folder in the project root:
```
tmp/
  uploads/
  masks/
  shared/
```

This ensures the AI pipeline can be tested entirely locally without depending on Supabase.

---

## Caching Strategy (CDN)

For Supabase Storage objects, we must set aggressive caching headers to prevent re-downloading masks when the user switches tiles:

```typescript
// Uploading mask to Supabase
await supabase.storage.from('ai_cache').upload(
  `${hash}_floor.png`, 
  maskBlob,
  {
    cacheControl: '31536000', // 1 year (immutable, tied to image hash)
    upsert: false
  }
);
```

Since the filename contains the image hash, the file contents will never change. We can cache it forever on the client and CDN.

---

## ADR Created
- ADR-019: Use content-hash based session caching in Supabase
- ADR-020: Use local file system storage provider during development
