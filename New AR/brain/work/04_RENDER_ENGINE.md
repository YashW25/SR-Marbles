# 04_RENDER_ENGINE.md — Render Engine Development Specification
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: Canvas Rendering, Texture Mapping, Polygon, Grout, Export  
> Last Updated: 2026-07-03

---

## Objective

Define the complete specification for the rendering engine — covering Phase 1 (2D Konva canvas), Phase 4 (AI-enhanced perspective rendering), and Phase 5 (export). Every rendering bug, visual artifact, or performance issue must be diagnosed and resolved against this specification.

---

## Current Engine State (Phase 1)

| Component | File | Status | Known Issues |
|-----------|------|--------|-------------|
| Canvas Stage | ManualEditor.tsx | ✅ Working | No zoom limits |
| Polygon Draw | PolygonDrawer.tsx | ✅ Working | None |
| Tile Clip | TileClipper.tsx | ✅ Working | No grout render |
| Controls Panel | Controls.tsx | ✅ Working | None |
| Grout Rendering | TileClipper.tsx | ❌ Missing | State exists, no render |
| Canvas Export | Controls.tsx | ❌ Missing | Not implemented |

---

## Requirements

### REQ-R-001: Grout Rendering

**Priority**: HIGH (DEBT-001 — existing state, missing visual)

The tile clipper must render grout lines between individual tiles.

**Algorithm**:
```typescript
// Inside TileClipper.tsx, within the clip group
// After drawing all tile KonvaImage nodes:

// Draw horizontal grout lines
for (let y = bbox.minY; y <= bbox.maxY; y += tileHeight * scale) {
  const lineNode = new Konva.Line({
    points: [bbox.minX, y, bbox.maxX, y],
    stroke: groutColor,
    strokeWidth: groutSize,
  });
  group.add(lineNode);
}

// Draw vertical grout lines
for (let x = bbox.minX; x <= bbox.maxX; x += tileWidth * scale) {
  const lineNode = new Konva.Line({
    points: [x, bbox.minY, x, bbox.maxY],
    stroke: groutColor,
    strokeWidth: groutSize,
  });
  group.add(lineNode);
}
```

**Acceptance criteria**:
- Grout lines visible between tiles at groutSize > 0
- Grout color matches selected color picker value
- No grout rendered when groutSize = 0
- Grout lines scale with tile scale
- Grout renders correctly after rotation
- Grout does not appear outside polygon clip region

### REQ-R-002: Canvas Zoom Limits

**Priority**: LOW (DEBT-005)

Prevent extreme zoom levels that break the UX.

```typescript
const MIN_SCALE = 0.05;
const MAX_SCALE = 20;

const handleWheel = (e: KonvaEventObject<WheelEvent>) => {
  e.evt.preventDefault();
  const scaleBy = 1.1;
  const stage = e.target.getStage();
  if (!stage) return;

  const oldScale = stage.scaleX();
  const pointer = stage.getPointerPosition();
  if (!pointer) return;

  const mousePointTo = {
    x: (pointer.x - stage.x()) / oldScale,
    y: (pointer.y - stage.y()) / oldScale,
  };

  const rawScale = e.evt.deltaY < 0 ? oldScale * scaleBy : oldScale / scaleBy;
  const newScale = Math.min(Math.max(rawScale, MIN_SCALE), MAX_SCALE);  // Clamp
  
  setStageScale(newScale);
  setStagePos({
    x: pointer.x - mousePointTo.x * newScale,
    y: pointer.y - mousePointTo.y * newScale,
  });
};
```

### REQ-R-003: Canvas Export

**Priority**: HIGH (FEAT-001)

Allow user to download the current visualization as a PNG.

```typescript
// In Controls.tsx download handler
const handleDownload = () => {
  // Get the Konva Stage reference
  const stage = stageRef.current;
  if (!stage) return;
  
  // Generate high-res PNG
  const dataURL = stage.toDataURL({
    mimeType: 'image/png',
    quality: 1,
    pixelRatio: 2, // 2x for high-res
  });
  
  // Trigger browser download
  const link = document.createElement('a');
  link.download = `sr-marbles-visualization-${Date.now()}.png`;
  link.href = dataURL;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
};
```

**Stage ref propagation pattern**:
```typescript
// ManualEditor.tsx — expose stage ref
const stageRef = useRef<Konva.Stage>(null);

<Stage ref={stageRef} ...>

// Pass ref up via callback or context
useImperativeHandle(ref, () => ({
  getStage: () => stageRef.current
}));
```

### REQ-R-004: Tile Performance Optimization

**Priority**: MEDIUM

Replace multiple `KonvaImage` nodes with a single canvas `Pattern` for better performance.

**Current**: N KonvaImage nodes (one per tile in grid) — O(n) nodes
**Target**: 1 `Konva.Image` with pattern fill — O(1) nodes

```typescript
// Create pattern from tile texture
const canvas = document.createElement('canvas');
const ctx = canvas.getContext('2d')!;
canvas.width = tileWidth * scale;
canvas.height = tileHeight * scale;
ctx.drawImage(tileImage, 0, 0, canvas.width, canvas.height);

// Use as Konva pattern (future approach)
// Konva.Image with repeating pattern fill via custom canvas
```

> Note: Konva doesn't natively support pattern fills for shapes. This may require a custom canvas draw function inside `clipFunc`.

### REQ-R-005: Multiple Polygon Regions (Phase 2)

Allow drawing multiple independent polygon regions, each with a different tile selection.

**State change required in `useVisualizerStore`**:
```typescript
interface PolygonLayer {
  id: string;
  points: Point[];
  tileId: string | null;
  tileScale: number;
  tileRotation: number;
  groutSize: number;
  groutColor: string;
}

interface VisualizerState {
  // Replace:
  // polygonPoints: Point[];
  // selectedTile: Tile | null;
  
  // With:
  polygonLayers: PolygonLayer[];
  activeLayerId: string | null;
}
```

---

## Rendering Pipeline (Current Phase 1)

```
ManualEditor renders:
  Stage (Konva root)
    └─ Layer (single composite layer)
         ├─ KonvaImage: room photo (z-index: 0)
         ├─ Group (clip=polygon): tile texture (z-index: 1)  ← TileClipper
         │    ├─ KonvaImage[]: grid of tile images
         │    └─ Line[]: grout lines (PLANNED)
         └─ Group: polygon overlay (z-index: 2)             ← PolygonDrawer
              ├─ Line: polygon outline
              └─ Circle[]: vertex handles
```

---

## Phase 4 Rendering: Perspective-Correct Engine

### Homography-Based Texture Mapping

```typescript
// In Phase 4, replace TileClipper's flat grid with warped texture

function applyHomographyToTile(
  ctx: CanvasRenderingContext2D,
  tileImage: HTMLImageElement,
  H: number[][],  // 3x3 homography matrix
  polygon: Point[],
  canvasWidth: number,
  canvasHeight: number
): void {
  // 1. Create offscreen canvas with tiled texture
  const offscreen = document.createElement('canvas');
  // ... draw tile pattern at source coordinates
  
  // 2. Apply homography transform pixel by pixel
  // (or use WebGL shader for GPU acceleration)
  for (let y = 0; y < canvasHeight; y++) {
    for (let x = 0; x < canvasWidth; x++) {
      if (!pointInPolygon({x, y}, polygon)) continue;
      
      // Inverse homography: dest pixel → source texture coord
      const srcX = (H[0][0]*x + H[0][1]*y + H[0][2]) / (H[2][0]*x + H[2][1]*y + H[2][2]);
      const srcY = (H[1][0]*x + H[1][1]*y + H[1][2]) / (H[2][0]*x + H[2][1]*y + H[2][2]);
      
      // Sample tile texture at (srcX % tileW, srcY % tileH)
      // ... bilinear interpolation
    }
  }
}
```

**Performance note**: Pixel-by-pixel homography in JavaScript is too slow (< 1fps). Must use WebGL shader or Three.js for this feature.

### Three.js Migration Plan (Phase 4)

If perspective-correct rendering is required:

1. Replace Konva Stage with Three.js WebGLRenderer
2. Render room photo as a `PlaneGeometry` with texture
3. Apply tile texture to floor polygon using UV mapping
4. Use custom vertex shader for homography warp
5. Maintain same user interaction model (click, drag, zoom)

**Decision required**: Log in `brain/DECISIONS.md` before starting Three.js migration.

---

## Screen Agent Inspection Checklist (Render Engine)

The Screen Agent must verify the following for every render engine change:

### Polygon Drawing
- [ ] Click adds visible point marker
- [ ] Lines drawn between consecutive points
- [ ] Closing the polygon (click first point) works
- [ ] Polygon outline color: correct brand color
- [ ] Vertex handles: visible circles, correct size
- [ ] Vertex handles: draggable
- [ ] Vertex handles: stay within canvas bounds

### Tile Rendering
- [ ] Tile texture fills entire polygon (no gaps)
- [ ] Tile texture does NOT render outside polygon boundary
- [ ] Tile texture repeats correctly (seamless tiling)
- [ ] Scale 0.5×: tiles appear small, many per area
- [ ] Scale 3.0×: tiles appear large, few per area
- [ ] Rotation 90°: tiles rotate correctly
- [ ] Rotation 180°: tiles rotate correctly
- [ ] Texture loads without flicker on first select
- [ ] Texture loads without flicker on tile switch

### Grout Rendering (Phase 1 fix)
- [ ] Grout lines visible at groutSize > 0
- [ ] Grout lines = 0px: no lines visible
- [ ] Grout lines = 10px: clearly visible lines
- [ ] Grout color: matches color picker selection
- [ ] Grout lines do not extend outside polygon
- [ ] Grout lines align with tile boundaries

### Canvas Controls
- [ ] Mouse wheel: zoom in/out (zoom centered on cursor)
- [ ] Zoom limits: cannot zoom beyond MIN/MAX
- [ ] Stage drag: canvas pans when not in drawing mode
- [ ] "Select Another Image" button: file picker opens
- [ ] Download button: PNG file downloaded
- [ ] Reset button: clears polygon and tile selection

### Mobile Rendering
- [ ] Canvas fills full screen width on mobile (375px)
- [ ] Canvas height maintains image aspect ratio on mobile
- [ ] Touch tap: adds polygon point
- [ ] Touch close polygon: works on first point tap
- [ ] No overflow or scrollbar on mobile canvas area

### Performance
- [ ] Tile switch completes in < 500ms (visual feedback)
- [ ] Zoom / pan: smooth at 60fps
- [ ] No janky frames during polygon vertex drag
- [ ] Large polygon with 20+ vertices: no performance drop
- [ ] Tile scale slider: smooth, no lag on drag

---

## Expected Behaviour

### Full Visualization Workflow
1. User uploads image → immediately displayed on canvas (no delay)
2. Canvas auto-scales to fit container (< 100ms)
3. User enters drawing mode → cursor shows crosshair
4. Each click → point appears, line drawn to previous point
5. Final point click on first point → polygon closes, mode switches
6. Tile selection → texture immediately fills polygon
7. Scale adjust → tile size updates smoothly (real-time)
8. Rotation adjust → tile rotates smoothly (real-time)
9. Grout adjust → grout lines update immediately
10. Download → file saved with full quality in < 1 second

---

## Success Criteria

- [ ] Tile texture maps into polygon with zero gaps
- [ ] Tile texture clipped exactly at polygon boundary
- [ ] Grout lines render correctly (Phase 1 fix)
- [ ] Grout lines match color picker value
- [ ] Canvas zoom clamped between MIN_SCALE and MAX_SCALE
- [ ] Download button saves valid PNG
- [ ] Downloaded PNG includes: background image + tile texture
- [ ] Rendering works on Chrome, Firefox, Safari, Edge
- [ ] Rendering works on mobile (Android Chrome, iOS Safari)
- [ ] No visual artifacts (seams, flicker, halos)
- [ ] No console errors during any rendering operation
- [ ] `useVisualizerStore` has zero stale state between sessions
- [ ] All 9 dummy images render correctly with each tile

---

## Failure Conditions

- ❌ Tile texture visible outside polygon boundary
- ❌ Grout color from previous session bleeds into new session
- ❌ Canvas crashes or shows blank on image upload
- ❌ Zoom beyond limits causes negative scale or NaN
- ❌ Download button produces corrupted PNG
- ❌ Polygon self-intersects causing incorrect clip
- ❌ Any console error during rendering
- ❌ Memory leak from old useImage() URLs not being revoked

---

## Performance Targets

| Operation | Target |
|-----------|--------|
| Image upload → display | < 200ms |
| Polygon point add | < 16ms (1 frame) |
| Tile selection → render | < 300ms |
| Tile switch (different tile) | < 500ms |
| Scale/rotation slider update | < 16ms |
| Canvas zoom (mouse wheel) | < 16ms |
| Download PNG generation | < 1000ms |
| Mobile: initial canvas render | < 500ms |

---

## Known Risks

| Risk | Impact | Mitigation |
|------|--------|-----------|
| Object URL memory leak | Browser crash (long sessions) | `URL.revokeObjectURL()` on image change |
| Many KonvaImage nodes (small tiles) | Frame drops | Use canvas Pattern API (REQ-R-004) |
| Three.js migration breaks mobile | Regression | Feature flag; Konva fallback |
| Stage ref not accessible across components | Download fails | Use Zustand or React context for ref |
| iOS Safari Canvas 2D limitations | Rendering errors | Test on iOS Safari specifically |

---

## Completion Checklist

- [ ] Grout rendering implemented in TileClipper.tsx (Phase 1)
- [ ] Canvas zoom limits implemented (Phase 1)
- [ ] Canvas export implemented (Phase 1)
- [ ] Stage ref properly accessible to download handler
- [ ] Object URL cleanup on image change
- [ ] Performance: tile switch < 500ms verified
- [ ] Grout renders correctly after rotation
- [ ] Grout renders correctly at all scales
- [ ] Download includes complete visual (background + tiles)
- [ ] All failure conditions verified as absent
- [ ] Mobile verified at 375px width
- [ ] brain/RENDER_ENGINE.md updated

---

## Future Improvements

- WebGL shader for perspective-correct texture mapping
- Three.js migration for PBR materials
- Tile pattern presets (herringbone, offset grid, diagonal)
- Ambient occlusion at polygon edges
- Reflection map for glossy tiles
- Multi-region support with independent tile selections
- Undo/redo for polygon operations
- Snap-to-grid for vertex placement
