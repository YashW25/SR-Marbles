# RENDER_ENGINE.md — Rendering Engine Documentation
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## 1. Current Engine: 2D Canvas Renderer (Phase 1)

**Technology**: Konva.js + react-konva  
**Rendering Mode**: 2D Canvas API (HTML5)  
**Client-Side Only**: All rendering happens in the browser  
**No GPU usage**: Pure Canvas 2D context

---

## 2. Canvas Architecture

### Stage Hierarchy (Konva)
```
<Stage>                    ← Root canvas element
  └─ <Layer>              ← Single compositing layer
       ├─ <KonvaImage>    ← Background room photo
       ├─ <TileClipper>   ← Clipped tile texture (when tile selected)
       └─ <PolygonDrawer> ← Polygon vertices and edges
```

### Stage Properties
| Property | Value | Description |
|----------|-------|-------------|
| Width | `container.offsetWidth` | Fills parent container |
| Height | `container.offsetHeight` | Fills parent container |
| scaleX | `stageScale` | Current zoom level |
| scaleY | `stageScale` | Current zoom level (same as X) |
| x | `stagePos.x` | Canvas pan offset X |
| y | `stagePos.y` | Canvas pan offset Y |

---

## 3. Perspective Estimation (Current)

**Status**: Not implemented (Phase 1 is flat projection only)

The current renderer performs no perspective correction. Tiles are mapped flat into the user-drawn polygon. This is intentional for Phase 1 — the user is responsible for drawing the polygon that matches the actual visible floor/wall area.

**Known Limitation**: On angled floors (e.g., hallways photographed from the side), the tile pattern will not follow natural perspective lines. This is addressed in Phase 4 via depth estimation.

---

## 4. Texture Mapping

### Implementation: `TileClipper.tsx`

**Algorithm**: Repeating grid fill within polygon clip region

```
Given: polygon vertices, tile texture, scale, rotation

1. Compute bounding box of polygon
   - minX, minY, maxX, maxY

2. Load tile texture via useImage() hook
   - Texture dimensions: texture.width × texture.height

3. Apply polygon clip path
   - Konva clipFunc traces polygon vertices
   - All drawing outside clip region is discarded

4. Compute tiled grid positions
   For x from boundingBox.minX to boundingBox.maxX, step = texture.width × scale:
     For y from boundingBox.minY to boundingBox.maxY, step = texture.height × scale:
       Draw KonvaImage at (x, y) with dimensions (texture.width×scale, texture.height×scale)

5. Apply rotation
   - Entire Group rotated by `rotation` degrees
   - Rotation center: bounding box center

6. Clip discards tiles outside polygon
   - Net result: seamlessly tiled texture within polygon boundary
```

### Grout Rendering

**Current Status**: Grout size and color are stored in state but **grout rendering is not yet implemented** in the canvas.  
**Planned**: Draw thin rectangles between tile rows/columns in grout color.

---

## 5. Tile Scaling

**Control**: Scale slider in Controls panel (0.5× – 3.0×)  
**Effect**: Multiplies tile texture dimensions  
**Example**: At 1.0×, a 512×512px texture fills one tile. At 0.5×, tiles appear half-size (more tiles per area). At 2.0×, tiles appear double-size (fewer tiles per area).

**Relation to real-world size**: Currently no calibration between screen pixels and real-world cm/mm. This is a Phase 4 improvement using depth information.

---

## 6. Zoom & Pan

**Zoom**:
- Mouse wheel: `scaleBy = 1.1` (zoom in = scale × 1.1, zoom out = scale ÷ 1.1)
- Zoom origin: pointer position (zooms toward cursor)
- No min/max zoom limits currently

**Pan**:
- Available only when `isDrawing = false` (edit mode)
- Konva `draggable` prop on Stage
- Touch: single-finger drag on mobile

---

## 7. Drawing Mode

### Polygon Drawing (`isDrawing = true`)
- Stage click → add point to polygon
- Visual: hollow circles at each vertex, lines between them
- Close polygon: click within ~10px of first point
- Transition: `setIsDrawing(false)`

### Edit Mode (`isDrawing = false`)
- Polygon vertex handles become draggable
- Stage becomes pannable
- Tile texture renders in polygon (if tile selected)

---

## 8. Image Upload & Display

**Upload**:
- `<input type="file" accept="image/*">`
- `URL.createObjectURL(file)` → stored in `backgroundImage` state
- No server upload — image stays in browser memory

**Display**:
- `useImage(backgroundImage)` → returns HTMLImageElement
- Rendered as `<KonvaImage>` (fills natural image dimensions)
- Auto-fit on load: scaled to fit container while preserving aspect ratio (90% on desktop)

**Mobile Handling**:
- Container height computed as `containerWidth × (imageHeight/imageWidth)`
- Maintains aspect ratio without overflowing viewport

---

## 9. Planned Enhancements

### Phase 4: AI Rendering Additions

#### Perspective Correction
- Compute homography matrix from depth map + vanishing points
- Apply `warpPerspective` to tile texture before mapping
- Tiles near horizon appear smaller, tiles near camera appear larger

#### Lighting Adaptation
- Extract albedo and shading from room image
- Multiply tile texture by extracted light map
- Result: tile appears lit by same light source as rest of room

#### Shadow Reconstruction
- Detect shadow regions in original image
- Overlay shadow map on tile texture layer
- Blend: `shadow_alpha = 0.3–0.5` for realism

#### Reflection Handling
- For glossy/polished tiles: add specular highlight layer
- Extract environment reflections from original image
- Blend reflection into tile texture at configurable intensity

### Phase 5: Export Engine

```
Canvas Export:
  stage.toDataURL({ mimeType: 'image/png', quality: 1.0 })
  → Download as PNG via <a download> element
  
Shareable Link:
  1. Upload canvas PNG to Supabase Storage
  2. Generate signed URL (expires in 7 days)
  3. Return short link for sharing
```

---

## 10. Renderer Performance Notes

| Operation | Current Cost | Optimization |
|-----------|-------------|-------------|
| Background image load | ~100ms | Cached after first load |
| Tile texture load | ~50ms | useImage() caches per URL |
| Polygon redraw | < 1ms | Pure canvas ops, very fast |
| Tile grid fill | ~10–50ms | Depends on polygon size and tile count |
| Full stage render | < 60ms | Konva batches and throttles |

**Known Performance Issue**: Very large polygons with very small tile scale can result in hundreds of KonvaImage nodes. This can cause frame drops on low-end devices. Mitigation: cap minimum tile scale or use a single tiled canvas pattern instead.

---

## 11. Three.js / WebGL Roadmap (Phase 4+)

The Phase 4 AI-enhanced renderer may migrate from Konva.js (2D Canvas) to **Three.js** (WebGL) for:
- Perspective-correct texture mapping
- Real-time lighting with Physically Based Rendering (PBR)
- Reflection and shadow rendering at GPU speed
- 60fps interactive tile switching

This decision is pending. See [DECISIONS.md](./DECISIONS.md) for the trade-off analysis when made.
