# 09_OPTIMIZATION.md — Performance Optimization Specification
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: Frontend Performance, Canvas Performance, API Performance, AI Latency  
> Last Updated: 2026-07-03

---

## Objective

Define the performance standards, profiling methodology, optimization techniques, and acceptance criteria for every layer of the platform. Performance is not an afterthought — it must be validated at every phase.

---

## Performance Targets (Summary)

| Metric | Phase 1 Target | Phase 4 Target |
|--------|---------------|----------------|
| Lighthouse Score (Mobile) | > 85 | > 80 (AI overhead) |
| Lighthouse Score (Desktop) | > 95 | > 90 |
| First Contentful Paint (FCP) | < 1.5s | < 1.5s |
| Largest Contentful Paint (LCP) | < 2.5s | < 2.5s |
| Cumulative Layout Shift (CLS) | < 0.1 | < 0.1 |
| Time to Interactive (TTI) | < 3s | < 3s |
| Total Bundle Size (gzipped) | < 250KB | < 350KB |
| Tile switch time | < 500ms | < 500ms (cached depth) |
| Canvas frame rate (interactions) | 60fps | 60fps |
| API response (P95) | < 500ms | < 500ms |
| AI analysis (first load) | N/A | < 5s |
| AI analysis (cached) | N/A | < 50ms |

---

## 1. Frontend Bundle Optimization

### Code Splitting
Every heavy component MUST use `next/dynamic` with `ssr: false`:

```typescript
// In app/visualizer/page.tsx — CORRECT
const ManualEditor = dynamic(
  () => import('@/components/visualizer/2d/ManualEditor'),
  {
    ssr: false,
    loading: () => <div className="animate-pulse">Loading visualizer...</div>,
  }
);

// WRONG — causes hydration mismatch + large initial bundle
import ManualEditor from '@/components/visualizer/2d/ManualEditor';
```

**Components requiring dynamic import**:
- `ManualEditor` (depends on Konva.js — browser only)
- `PolygonDrawer` (browser only)
- `TileClipper` (browser only)
- Future: `AIOverlayRenderer` (browser only)
- Future: `ThreeJsRenderer` (browser only — Three.js is large)

### Bundle Analysis
```bash
# Analyze bundle composition
ANALYZE=true npm run build

# Or use @next/bundle-analyzer
npm install --save-dev @next/bundle-analyzer
```

Expected bundle breakdown:
| Package | Max Size (gzipped) |
|---------|--------------------|
| react + react-dom | ~45KB |
| next | ~80KB |
| konva + react-konva | ~40KB |
| framer-motion | ~25KB |
| zustand | ~3KB |
| @supabase/supabase-js | ~30KB |
| Application code | ~30KB |
| **Total** | **~253KB** |

### Tree Shaking Checks
```typescript
// CORRECT — named import, tree-shakeable
import { motion } from 'framer-motion';

// WRONG — imports entire library
import * as framer from 'framer-motion';
```

### Font Optimization
```typescript
// In layout.tsx — use next/font (automatic subset + self-host)
import { Poppins } from 'next/font/google';

const poppins = Poppins({
  subsets: ['latin'],
  weight: ['400', '600', '700'],
  display: 'swap',  // Prevents flash of invisible text
  preload: true,
});
```

---

## 2. Image Optimization

### Tile Texture Images

**Problem**: Many tile textures could be loaded simultaneously on the catalog page.

**Solutions**:
1. **Lazy loading**: Use `loading="lazy"` on all tile card images
2. **Next.js Image**: Use `<Image>` component with `fill` and `sizes` props
3. **Appropriate sizes**: Catalog thumbnails at 200×200px, product page at 600×600px
4. **Format**: Serve WebP where supported (Next.js handles this automatically)

```typescript
// Tile card — thumbnail
<Image
  src={tile.texturePath}
  alt={tile.name}
  fill
  sizes="(max-width: 768px) 50vw, (max-width: 1200px) 33vw, 25vw"
  className="object-cover"
  loading="lazy"
/>
```

5. **Canvas texture**: Use `useImage()` from `use-image`. Tile texture is cached by URL. Don't change URLs unnecessarily.

```typescript
// TileClipper.tsx — cache key is texturePath
const [image] = useImage(tile.texturePath);
// Same URL = cached; different URL = refetch
```

### Texture Loading Strategy (Visualizer)

When user selects a tile, preload adjacent tiles:
```typescript
// Controls.tsx — preload next page of tiles
useEffect(() => {
  const nextPageTiles = getPage(tiles, currentPage + 1);
  nextPageTiles.forEach(tile => {
    const img = new window.Image();
    img.src = tile.texturePath;  // Preloads into browser cache
  });
}, [currentPage]);
```

---

## 3. Canvas Performance

### The N-Tiles Problem

**Current issue**: For small tile scale, the canvas renders many tile images simultaneously. Each `KonvaImage` node is a separate draw call.

**Measurement**:
```typescript
// Add performance timing around tile render
const start = performance.now();
// ... render tiles
const end = performance.now();
console.log(`[TileClipper] Rendered ${tileCount} tiles in ${end - start}ms`);
```

**Optimization 1: Canvas Pattern API**

Replace N KonvaImage nodes with 1 canvas pattern (single draw call):

```typescript
// Create tile pattern once
const createTilePattern = (
  image: HTMLImageElement,
  tileW: number,
  tileH: number
): CanvasPattern | null => {
  const canvas = document.createElement('canvas');
  canvas.width = tileW;
  canvas.height = tileH;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;
  ctx.drawImage(image, 0, 0, tileW, tileH);
  
  // Add grout lines to the pattern canvas
  if (groutSize > 0) {
    ctx.strokeStyle = groutColor;
    ctx.lineWidth = groutSize;
    ctx.strokeRect(0, 0, tileW, tileH);
  }
  
  const offscreen = document.createElement('canvas');
  offscreen.width = 1;
  offscreen.height = 1;
  const patternCtx = offscreen.getContext('2d');
  if (!patternCtx) return null;
  
  return patternCtx.createPattern(canvas, 'repeat');
};
```

Then use a single Konva shape with the pattern as fill — 1 draw call regardless of tile count.

**Optimization 2: Tile Count Limit**
```typescript
const MAX_TILES = 400; // 20x20 grid
const tileCountX = Math.min(Math.ceil(bboxWidth / scaledTileW) + 1, 20);
const tileCountY = Math.min(Math.ceil(bboxHeight / scaledTileH) + 1, 20);
```

**Optimization 3: Canvas Layer Separation**

Use separate Konva layers for different elements:
```typescript
<Stage>
  <Layer>  {/* Static background — redraws rarely */}
    <KonvaImage image={backgroundImage} />
  </Layer>
  <Layer>  {/* Tile layer — redraws on scale/rotation/tile change */}
    <TileClipper />
  </Layer>
  <Layer>  {/* Interactive layer — redraws on every mouse move */}
    <PolygonDrawer />
  </Layer>
</Stage>
```

**Why this helps**: Moving the mouse doesn't trigger tile texture redraw.

### Canvas Memoization
```typescript
// TileClipper.tsx — don't recompute tiling grid if inputs haven't changed
const tiles = useMemo(() => {
  return computeTileGrid(polygon, tileWidth, tileHeight, scale, rotation);
}, [polygon, tileWidth, tileHeight, scale, rotation]); // Only recompute when these change
```

---

## 4. State & Re-Render Optimization

### Zustand Selector Pattern
```typescript
// WRONG — component re-renders on any store change
const store = useVisualizerStore();
const scale = store.tileScale;

// CORRECT — component only re-renders when tileScale changes
const tileScale = useVisualizerStore(state => state.tileScale);
```

### Controls Component Optimization
The Controls panel has a catalog of potentially 200+ tiles. Performance issues:
1. Search/filter triggers full re-render of tile grid
2. Slider drag causes rapid state updates

```typescript
// Debounce search input (don't filter on every keypress)
const [searchInput, setSearchInput] = useState('');
const debouncedSearch = useDebounce(searchInput, 300);
// Filter tiles only when debouncedSearch changes
const filteredTiles = useMemo(
  () => tiles.filter(t => t.name.toLowerCase().includes(debouncedSearch)),
  [tiles, debouncedSearch]
);

// Debounce scale/rotation sliders
const handleScaleChange = useCallback(
  debounce((value: number) => setTileScale(value), 50),
  [setTileScale]
);
```

---

## 5. API Performance

### Tile Catalog Response Caching
```typescript
// GET /api/tiles — add cache headers
return NextResponse.json(data, {
  status: 200,
  headers: {
    'Cache-Control': 'public, s-maxage=300, stale-while-revalidate=60',
  },
});
```

### Supabase Connection Pooling
```typescript
// Create Supabase client once, reuse across requests
// in lib/supabaseServer.ts
let _supabase: ReturnType<typeof createClient> | null = null;

export const getSupabase = () => {
  if (!_supabase) {
    _supabase = createClient(Config.supabase.url, Config.supabase.serviceRoleKey, {
      auth: { persistSession: false },
    });
  }
  return _supabase;
};
```

### Queue Processor Optimization
```typescript
// Process multiple messages in parallel (within batch)
const results = await Promise.allSettled(
  batch.map(message => sendWhatsApp(message))
);
// Not awaited sequentially — true parallel processing
```

---

## 6. AI Performance (Phase 4)

### Depth Map Caching
The depth map computation is expensive (500ms GPU). Cache it:

```typescript
// Before calling AI endpoint
const imageHash = await computeImageHash(imageData);
const cached = await checkCache(imageHash);

if (cached) {
  return cached; // < 50ms
}

// Only if not cached:
const result = await runAIPipeline(imageData);
await saveCache(imageHash, result);
return result;
```

### Image Hash Computation
```typescript
async function computeImageHash(imageData: string): Promise<string> {
  const encoder = new TextEncoder();
  const data = encoder.encode(imageData.slice(0, 10000)); // First 10KB (fast)
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 16);
}
```

### Tile Switching After AI (< 500ms)
Once depth map and homography are computed, tile switching must be fast:
- Tile texture change: only re-renders texture layer (not depth re-computation)
- Scale change: re-applies homography transform (pre-computed, fast)
- Rotation change: re-renders pattern (fast)

---

## 7. Performance Measurement

### Lighthouse Automation
```bash
# Run Lighthouse in CI
npm install -g lighthouse
lighthouse http://localhost:3000 \
  --output json \
  --output-path ./lighthouse-report.json \
  --chrome-flags="--headless"

# Check scores
node -e "
const r = require('./lighthouse-report.json');
const perf = r.categories.performance.score * 100;
if (perf < 85) {
  console.error('Performance score too low:', perf);
  process.exit(1);
}
"
```

### Canvas Frame Rate Monitoring
```typescript
// Add in development build only
let frameCount = 0;
let lastFpsCheck = Date.now();

const measureFps = () => {
  frameCount++;
  const now = Date.now();
  if (now - lastFpsCheck >= 1000) {
    console.log(`[Performance] Canvas FPS: ${frameCount}`);
    frameCount = 0;
    lastFpsCheck = now;
  }
  requestAnimationFrame(measureFps);
};

if (process.env.NODE_ENV === 'development') {
  requestAnimationFrame(measureFps);
}
```

### API Response Time Logging
```typescript
// In every API route handler
const startTime = Date.now();
// ... processing ...
const duration = Date.now() - startTime;
console.log(`[EnquiryRoute] Completed in ${duration}ms`);

// Alert on slow responses
if (duration > 1000) {
  console.warn(`[EnquiryRoute] ⚠️ Slow response: ${duration}ms`);
}
```

---

## Profiling Runbook

### Step 1: Identify bottleneck
```bash
# Run Lighthouse
lighthouse http://localhost:3000/visualizer

# Check what's slow:
# - Time to Interactive high? → JavaScript bundle too large
# - LCP high? → Hero image or fonts not optimized
# - CLS high? → Layout shifts during load
```

### Step 2: Profile JavaScript
1. Open Chrome DevTools → Performance tab
2. Record while performing: image upload → polygon draw → tile select
3. Look for: Long Tasks (> 50ms), Forced Layout, Paint events
4. Fix identified bottleneck

### Step 3: Profile Canvas
1. Open Chrome DevTools → Performance tab → Enable "Record frame rendering stats"
2. Perform tile operations (scale, rotate, switch tiles)
3. Check: frames per second, paint time per frame
4. If < 30fps: apply Canvas Layer Separation + Pattern API

### Step 4: Verify fix
1. Repeat measurement
2. Confirm metric improved
3. Confirm no regression on other metrics

---

## Success Criteria

- [ ] Lighthouse Mobile score > 85
- [ ] Lighthouse Desktop score > 95
- [ ] FCP < 1.5s on desktop
- [ ] LCP < 2.5s on desktop
- [ ] CLS < 0.1
- [ ] Total JS bundle < 250KB gzipped
- [ ] Canvas renders at stable 60fps during interactions
- [ ] Tile switch < 500ms on mid-range Android device
- [ ] No tile texture loading lag after first load (browser caching works)
- [ ] API responses < 500ms at P95
- [ ] `getAllTiles()` JSON parse < 10ms
- [ ] Catalog page renders 24 tiles < 500ms

---

## Failure Conditions

- ❌ Lighthouse score drops below 75 after any change
- ❌ Canvas frame rate drops below 30fps during polygon drag
- ❌ Tile switch takes > 2 seconds
- ❌ `console.log` statements left in production
- ❌ Entire store object subscribed instead of individual fields
- ❌ Heavy computation inside render (not memoized)
- ❌ Image loading causes CLS (no width/height or aspect-ratio CSS)
- ❌ Search input causes re-render on every keypress (not debounced)

---

## Completion Checklist

- [ ] Dynamic imports on all canvas components
- [ ] `next/font` used for all fonts
- [ ] `next/image` used for all catalog images
- [ ] Tile textures lazy-loaded in catalog
- [ ] Canvas Layer Separation implemented
- [ ] Pattern API used for tile rendering (replacing N-image approach)
- [ ] State selectors used everywhere (not full store subscription)
- [ ] Search input debounced (300ms)
- [ ] Scale/rotation sliders debounced (50ms)
- [ ] API responses include Cache-Control headers
- [ ] Lighthouse CI check added to CI pipeline
- [ ] Canvas FPS monitor available in dev mode
