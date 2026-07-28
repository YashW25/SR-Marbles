# PIPELINE.md — Rendering Pipeline Documentation
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## 1. Current Implementation: 2D Manual Polygon Pipeline

This is the **Phase 1** rendering pipeline — fully functional and deployed.

```
User Uploads Room Photo
        ↓
 [ManualEditor.tsx]
 Image loaded via useImage() hook (Konva)
 Canvas auto-fitted to container (90% scale on desktop, width-fit on mobile)
 Zoom: mouse wheel | Pan: drag (when not drawing)
        ↓
 User Draws Polygon
 [PolygonDrawer.tsx]
 Click to add Point → State stored in useVisualizerStore.polygonPoints[]
 First point re-clicked → Drawing complete (isDrawing = false)
 Points draggable for fine-tuning after drawing
        ↓
 User Selects a Tile
 [Controls.tsx → TileSelector]
 Tile catalog loaded from /public/extracted/catalog.json
 Filters: category, color, size, application
 Paginated: 9 tiles per page
 selectedTile stored in useVisualizerStore
        ↓
 Tile Texture Mapped into Polygon
 [TileClipper.tsx]
 Konva ClipFunc → clips drawing context to polygon shape
 Tile texture image loaded via useImage()
 Image tiled across the polygon using nested loops
 Scale controlled by tileScale (0.5× – 3×)
 Rotation applied via Konva rotation prop
 Grout rendered as lines between tiles (CSS overlay or canvas)
        ↓
 Visual Adjustments
 [Controls.tsx → Adjustments Section]
 Scale slider: 0.5 – 3.0
 Rotation slider: 0° – 360°
 Grout size: 0 – 20px
 Grout color: color picker
        ↓
 Preview Complete
 User sees tile texture overlaid on their room photo
        ↓
 [Planned] Export / Download
 Stage.toDataURL() → PNG download
 Share link generation
```

---

## 2. Future AI-Powered Pipeline (Phase 4)

```
Input Image (User Upload)
        ↓
 ┌─ Scene Understanding ─────────────────────────────────┐
 │  Model: YOLOv8 or similar object detector             │
 │  Output: Room type (bathroom, kitchen, living room)   │
 │  Surfaces identified: floor, wall, countertop         │
 └───────────────────────────────────────────────────────┘
        ↓
 ┌─ Instance Segmentation ───────────────────────────────┐
 │  Model: SAM 2 (ViT-B) by Meta AI                      │
 │  Purpose: Auto-segment floor and wall regions         │
 │  Output: Binary masks per surface segment             │
 │  Fallback: Grounded-SAM / Manual polygon drawing      │
 └───────────────────────────────────────────────────────┘
        ↓
 ┌─ Depth Estimation ────────────────────────────────────┐
 │  Model: Depth Anything V2 (Small)                     │
 │  Purpose: Estimate depth map of the room              │
 │  Output: Per-pixel depth values (relative depth)      │
 │  Usage: Determine floor surface normal for perspective│
 └───────────────────────────────────────────────────────┘
        ↓
 ┌─ Perspective Analysis ────────────────────────────────┐
 │  Algorithm: RANSAC Plane Fit + OpenCV Homography      │
 │  Purpose: Compute perspective transform matrix        │
 │  Input: Depth map + Floor mask                        │
 │  Output: Homography matrix H (9 floats)               │
 └───────────────────────────────────────────────────────┘
        ↓
 ┌─ WebGL Texture Mapping (Client-Side) ─────────────────┐
 │  Tile texture → WebGL fragment shader                 │
 │  Apply H matrix via inverse projective transform      │
 │  Grout lines rendered procedurally                    │
 │  User controls (scale, rotation) update instantly     │
 └───────────────────────────────────────────────────────┘
        ↓
 ┌─ Object & Shadow Preservation (Server-Side) ──────────┐
 │  Algorithm: Guided Filter                             │
 │  Purpose: Soften object boundaries & extract shadows  │
 │  Output: Soft floor mask + Shadow opacity mask        │
 └───────────────────────────────────────────────────────┘
        ↓
 ┌─ Reflection Preservation ─────────────────────────────┐
 │  For glossy/polished tiles: apply specular mask       │
 │  Detect reflections in original image                 │
 │  Blend tile reflections with preserved room elements  │
 └───────────────────────────────────────────────────────┘
        ↓
 ┌─ Layer Composition (Client-Side WebGL) ───────────────┐
 │  Lighting: Multiplicative Illumination Transfer       │
 │  Shadows: Alpha blend shadow mask over lit tile       │
 │  Occlusion: Blend with original using soft floor mask │
 └───────────────────────────────────────────────────────┘
        ↓
 ┌─ Realtime Tile Switching ─────────────────────────────┐
 │  Cache depth map + perspective matrices per image     │
 │  On tile change: only redo texture + lighting steps   │
 │  Target: < 500ms switch time                          │
 └───────────────────────────────────────────────────────┘
        ↓
 Final Composited Image
        ↓
 Export: PNG download | Shareable link | WhatsApp share
```

---

## 3. Python Catalog Extraction Pipeline (extractor/)

This pipeline converts physical PDF catalogs into the digital tile database.

```
Input: PDF Catalog File(s)
        ↓
 pdf_reader.py
 → Convert each page to high-res image (300 DPI)
 → Output: page_001.png, page_002.png, ...
        ↓
 page_classifier.py
 → Classify each page: "tile_page" | "index" | "decorative" | "blank"
 → ML or heuristic-based (tile count, grid layout detection)
        ↓
 extract_raw.py
 → For tile pages: detect tile grid layout
 → Crop individual tile images
 → Extract surrounding text regions
        ↓
 ocr_engine.py
 → OCR text from tile description regions
 → Extract: design_id, name, size, finish, catalog code
        ↓
 metadata_extractor.py
 → Combine image crops with extracted text metadata
 → Normalize fields: size formats, finish names
        ↓
 preview_generator.py
 → Generate 256×256 or 512×512 thumbnail texture images
 → Optimize for web delivery
        ↓
 auto_audit.py
 → Validate: image quality, metadata completeness
 → Flag: low confidence extractions for manual review
        ↓
 manual_audit_ui.py (Tkinter)
 → Human reviews flagged tiles
 → Correct: name, size, finish, ID
 → Approve or reject
        ↓
 json_builder.py
 → Generate: audited_output/catalog.json
 → Copy approved images to: audited_output/images/
        ↓
Output: catalog.json + /extracted/ images
→ Copied to: /public/extracted/catalog.json
→ Images served at: /extracted/[texture].jpg
```

---

## 4. Tile Rendering Implementation Details

### TileClipper.tsx — Core Rendering Logic
```
Inputs:
  - points: Point[]          ← Polygon vertices in canvas space
  - texturePath: string      ← URL of tile texture image
  - scale: number            ← User-controlled tile scale
  - rotation: number         ← User-controlled rotation (degrees)

Process:
  1. Load texture image via useImage() hook
  2. Create Konva Group with clipFunc that traces polygon path
  3. Inside clip: render tiled pattern of KonvaImage nodes
  4. Calculate bounding box of polygon
  5. Loop x: boundingBox.x to boundingBox.x+width, step=tileWidth*scale
  6. Loop y: boundingBox.y to boundingBox.y+height, step=tileHeight*scale
  7. Each tile image: width=texture.width*scale, height=texture.height*scale
  8. Rotation applied to entire Group (not individual tiles)

Output: Konva Layer with clipped tiled texture
```

### PolygonDrawer.tsx — Polygon Logic
```
Drawing Mode (isDrawing=true):
  - Each stage click adds a Point to polygonPoints[]
  - Points rendered as circles (draggable handles)
  - Lines drawn between consecutive points
  - Click on first point: complete polygon (isDrawing=false)
  - Closing line drawn from last point to first

Edit Mode (isDrawing=false):
  - Each point handle is draggable
  - Dragging updates polygonPoints in store
  - Stage becomes pannable (draggable=true)
```

> **Implementation Contracts**: The execution sequence and processing flow are strictly defined in [`brain/contracts/IMPLEMENTATION_SEQUENCE.md`](./contracts/IMPLEMENTATION_SEQUENCE.md).

## Phase 1 Pipeline (Current)

| Pipeline | Status | Phase |
|----------|--------|-------|
| 2D Manual Polygon Visualizer | ✅ LIVE | Phase 1 |
| Python Catalog Extractor | ✅ BUILT | Phase 2 |
| AI Segmentation (SAM 2) | ⬜ PLANNED | Phase 4 |
| Depth Estimation (Depth Anything V2) | ⬜ PLANNED | Phase 4 |
| Perspective Correction (RANSAC) | ⬜ PLANNED | Phase 4 |
| Lighting & Shadow (Guided Filter) | ⬜ PLANNED | Phase 4 |
| WebGL Rendering Engine | ⬜ PLANNED | Phase 4 |
| Realtime Tile Switching | ⬜ PLANNED | Phase 4 |
| Export / Share | ⬜ PLANNED | Phase 5 |
