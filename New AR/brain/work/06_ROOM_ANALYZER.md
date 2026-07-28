# 06_ROOM_ANALYZER.md — Room Analyzer Development Specification
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: AI Scene Understanding, Surface Detection, Room Classification  
> Phase: 4 | Last Updated: 2026-07-03

---

## Objective

Define the specification for the Room Analyzer — the AI module responsible for understanding uploaded room photos, detecting surfaces (floor, wall, ceiling), classifying room type, and guiding the segmentation and tile placement pipeline. The Room Analyzer is the "brain" of the AI enhancement layer.

---

## Room Analyzer Architecture

```
Input: Room Photo (JPEG/PNG, any resolution)
          │
          ▼
┌─────────────────────────────────────────────────────┐
│  Pre-processing                                      │
│  - Resize to model input size                        │
│  - Normalize pixel values [0, 1]                    │
│  - Detect and correct image orientation (EXIF)      │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  Room Type Classification (YOLOv8 / ResNet)         │
│  Output: bathroom | kitchen | living_room |          │
│          bedroom | hallway | outdoor | unknown       │
│  Confidence threshold: > 0.70 to use classification  │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  Surface Detection (YOLOv8 Instance Detection)      │
│  Output: List of surface bounding boxes             │
│  Classes: floor, wall, ceiling, furniture, person   │
│  Confidence threshold: > 0.60                       │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  SAM 2 Guided Segmentation                          │
│  Input: Image + surface bounding boxes as prompts   │
│  Output: Precise polygon masks per surface           │
│  Mask filtering: area > 5% of image area            │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  Surface Ranking & Labeling                         │
│  - Label masks as floor/wall/ceiling/other          │
│  - Rank by: area, position, room type context        │
│  - Floor: typically large, bottom of image          │
│  - Wall: typically large, upper portion of image    │
│  - Confidence score per label                       │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  Output: AnalysisResult                             │
│  - room_type: string                                │
│  - surfaces: [{label, polygon, confidence, area}]   │
│  - tileable_surfaces: filtered list (floor + wall)  │
│  - recommended_surface: "floor" | "wall"            │
│  - depth_map: base64 (from parallel depth model)    │
└─────────────────────────────────────────────────────┘
```

---

## Output Schema

### Analysis Result (API Response)

```typescript
interface RoomAnalysisResult {
  // Room classification
  roomType: 'bathroom' | 'kitchen' | 'living_room' | 'bedroom' | 
            'hallway' | 'outdoor' | 'unknown';
  roomTypeConfidence: number;     // 0.0 – 1.0
  
  // Detected surfaces
  surfaces: SurfaceDetection[];
  
  // Recommended surface for tiling
  recommendedSurface: 'floor' | 'wall' | null;
  
  // Depth map (base64 encoded PNG, normalized 0-255)
  depthMap: string;
  
  // Processing metadata
  processingTimeMs: number;
  imageWidth: number;
  imageHeight: number;
  
  // Cache key (image hash for caching depth/perspective)
  imageHash: string;
}

interface SurfaceDetection {
  id: string;                     // UUID for frontend reference
  label: 'floor' | 'wall' | 'ceiling' | 'furniture' | 'other';
  confidence: number;             // 0.0 – 1.0
  areaPercent: number;            // % of image area covered
  polygon: Array<{x: number; y: number}>; // Simplified polygon (max 20 points)
  boundingBox: {
    x: number;
    y: number;
    width: number;
    height: number;
  };
  isTileable: boolean;            // false for furniture, ceiling, etc.
  depthRange: {
    near: number;                 // Depth value at nearest point
    far: number;                  // Depth value at farthest point
  };
}
```

---

## Surface Labeling Rules

### Floor Detection Heuristics
```python
def is_floor(mask: np.ndarray, image_height: int, depth_map: np.ndarray) -> bool:
    """Determine if a mask represents a floor surface."""
    # 1. Center of mass is in lower 60% of image
    cy = mask.nonzero()[0].mean()
    if cy < image_height * 0.4:
        return False
    
    # 2. Mask width-to-height ratio > 1.5 (floors are wide)
    bbox = get_bounding_box(mask)
    if bbox.width / bbox.height < 1.5:
        return False
    
    # 3. Mean depth value: floor is typically medium-to-far
    mean_depth = depth_map[mask.nonzero()].mean()
    if mean_depth < 0.3:  # Too close to be floor
        return False
    
    # 4. Gradient direction: floor should have horizontal depth gradient
    # (depth increases from bottom to top of floor area)
    
    return True
```

### Wall Detection Heuristics
```python
def is_wall(mask: np.ndarray, image_shape: tuple) -> bool:
    """Determine if a mask represents a wall surface."""
    h, w = image_shape[:2]
    bbox = get_bounding_box(mask)
    
    # 1. Mask is taller than it is wide OR vertical orientation
    # 2. Center of mass is in upper 70% of image
    cy = mask.nonzero()[0].mean()
    if cy > h * 0.7:
        return False  # Too low to be wall
    
    # 3. Typically a large area (> 15% of image)
    area_percent = mask.sum() / (h * w)
    if area_percent < 0.15:
        return False
    
    return True
```

---

## Room Type → Tile Recommendation Logic

```python
ROOM_TILE_RECOMMENDATIONS = {
    'bathroom': {
        'preferred_application': ['Wall', 'Ground'],
        'preferred_finish': ['Glossy', 'Polished'],
        'size_range': ['200x300mm', '300x600mm', '600x600mm'],
        'note': 'Smaller tiles common for bathroom floors'
    },
    'kitchen': {
        'preferred_application': ['Ground', 'Wall'],
        'preferred_finish': ['Polished', 'Matte'],
        'size_range': ['600x600mm', '600x1200mm'],
        'note': 'Vitrified tiles preferred for kitchen floors'
    },
    'living_room': {
        'preferred_application': ['Ground'],
        'preferred_finish': ['Polished', 'Matte'],
        'size_range': ['800x800mm', '600x1200mm'],
        'note': 'Large format tiles create spacious feel'
    },
    'bedroom': {
        'preferred_application': ['Ground'],
        'preferred_finish': ['Matte', 'Textured'],
        'size_range': ['600x600mm', '800x800mm'],
    },
    'hallway': {
        'preferred_application': ['Ground'],
        'preferred_finish': ['Polished', 'Textured'],
        'size_range': ['200x1200mm', '600x600mm'],
        'note': 'Long format tiles emphasize corridor length'
    },
}
```

---

## API Endpoint: POST /api/ai/analyze

```typescript
// Request
interface AnalyzeRequest {
  imageData: string;    // Base64 encoded image OR
  imageUrl?: string;    // URL if uploaded to Supabase Storage
}

// Response
type AnalyzeResponse = RoomAnalysisResult;

// Error responses
// 400: Invalid or too small image
// 408: Analysis timeout
// 500: Model inference error
// 503: AI service unavailable → client falls back to manual mode
```

**Caching strategy**: Cache result by `imageHash` in `visualization_sessions` table for 7 days. If same image re-analyzed: return cached result immediately (< 50ms).

---

## Frontend Integration

### UX Flow

```
User uploads image
       │
       ▼
Show "Analyzing your room..." overlay with animation
       │
       ├─ Call POST /api/ai/analyze
       │
       ├─ (timeout: 8 seconds)
       │
       ├─ Success:
       │    │
       │    ├─ Render polygon overlays on image
       │    ├─ Color by surface type:
       │    │    floor: blue tint
       │    │    wall: green tint
       │    │    other: grey tint
       │    │
       │    ├─ Show label tooltip per surface
       │    ├─ Highlight recommended surface
       │    └─ User taps/clicks to select → tile visualization starts
       │
       └─ Failure / timeout:
            │
            ├─ Show message: "Auto-detection unavailable. Draw manually."
            └─ Activate manual polygon drawing mode (Phase 1 fallback)
```

### Polygon Overlay Component

```typescript
interface SurfaceOverlayProps {
  surfaces: SurfaceDetection[];
  imageWidth: number;
  imageHeight: number;
  onSurfaceSelect: (surface: SurfaceDetection) => void;
}

// In Konva canvas:
// For each surface:
//   - Draw filled polygon with 30% opacity tint
//   - Draw outline with 70% opacity
//   - On hover: increase opacity, show label
//   - On click: select as active region → start tile rendering
//   - If isTileable=false: greyed out, not clickable
```

---

## Screen Agent Inspection (Room Analyzer)

The Screen Agent must verify for all 9 test images in `dummy images/`:

- [ ] "Analyzing your room..." overlay appears within 200ms of upload
- [ ] Analysis completes within 8 seconds (or timeout message shown)
- [ ] Surface overlays appear correctly on image (correct positions)
- [ ] Floor polygon covers actual floor area (not walls)
- [ ] Wall polygon covers actual wall area (not floor)
- [ ] Recommended surface is highlighted differently
- [ ] Surface label tooltips show correct text
- [ ] Clicking floor surface → tile visualization activates on floor
- [ ] Clicking wall surface → tile visualization activates on wall
- [ ] Fallback mode activates when analysis timeout occurs
- [ ] Fallback mode shows clear explanation to user
- [ ] No console errors during analysis or surface selection
- [ ] Analysis result cached: second analysis of same image is instant

**Per test image**, save:
- `dummy images/outputs/[timestamp]/[image_name]_analysis.png` — image with overlays
- `dummy images/outputs/[timestamp]/[image_name]_report.json` — analysis report

---

## Expected Behaviour

### Bathroom with floor tiles
- `roomType`: "bathroom"
- `surfaces[0].label`: "floor", `areaPercent`: ~30-40%
- `surfaces[1].label`: "wall", `areaPercent`: ~40-60%
- `recommendedSurface`: "floor"
- Floor polygon: covers bottom portion with perspective distortion
- Wall polygon: covers upper portion (tiles visible on wall)

### Living room with large floor
- `roomType`: "living_room"
- `surfaces[0].label`: "floor", `areaPercent`: ~50-65%
- `recommendedSurface`: "floor"
- Floor polygon: large, covers majority of image

### Hallway (perspective view)
- `roomType`: "hallway"
- `surfaces[0].label`: "floor", `areaPercent`: ~25-40%
- Floor polygon: narrow perspective trapezoid shape
- Depth gradient: strong (near → far)

---

## Success Criteria

- [ ] Room type correctly classified in > 80% of test images
- [ ] Floor surface detected in > 90% of test images with visible floor
- [ ] Wall surface detected in > 85% of test images with visible wall
- [ ] Floor polygon does not overlap furniture (IoU < 0.1)
- [ ] Analysis completes in < 5 seconds on GPU
- [ ] Fallback triggers correctly when analysis > 8 seconds
- [ ] Cached result returns in < 50ms
- [ ] All 9 test images produce valid `PASS` reports
- [ ] Surface overlays render correctly on all test images
- [ ] Clicking a surface correctly sets active polygon region

---

## Failure Conditions

- ❌ Application crashes when AI service is unreachable
- ❌ Floor polygon covers ceiling area
- ❌ Analysis takes > 15 seconds (unacceptable UX)
- ❌ Cached result not returned for same image
- ❌ Surface overlays misaligned with actual surface in photo
- ❌ No fallback to manual mode when AI fails
- ❌ Console errors during surface selection
- ❌ Two surfaces overlap significantly (> 20% IoU)

---

## Performance Targets

| Metric | Target |
|--------|--------|
| API response (GPU inference) | < 5s |
| API response (cached) | < 50ms |
| Frontend overlay render | < 200ms |
| Surface selection → tile render start | < 300ms |
| Timeout trigger | 8s |

---

## Known Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|-----------|
| YOLOv8 misclassifies furniture as floor | MEDIUM | Wrong mask | SAM re-runs with refined prompt |
| Low light photos fail detection | HIGH | No surfaces found | Fallback to manual mode |
| Room with no clear surfaces | MEDIUM | Empty result | Fallback to manual mode |
| Photos with people in frame | HIGH | Person over floor | Person mask excluded, floor detected below |

---

## Completion Checklist

- [ ] YOLOv8 surface detection integrated
- [ ] SAM 2 guided segmentation integrated
- [ ] Surface labeling algorithm implemented
- [ ] Room type classification implemented
- [ ] `POST /api/ai/analyze` endpoint live
- [ ] Frontend overlay component built
- [ ] Fallback to manual mode implemented
- [ ] Result caching in `visualization_sessions`
- [ ] All 9 test images validated
- [ ] Regression tests covering all test images
- [ ] brain/AI_MODELS.md updated
- [ ] brain/MODULES.md: MOD-04 marked complete

---

## Dependencies

- SAM 2 model (03_AI_PIPELINE.md)
- Depth Anything V2 (03_AI_PIPELINE.md)
- YOLOv8 model (03_AI_PIPELINE.md)
- `visualization_sessions` table (02_DATABASE.md)
- `/api/ai/analyze` endpoint (07_API.md)
- Konva canvas overlay component (04_RENDER_ENGINE.md)

---

## Future Improvements

- Fine-tune YOLOv8 on Indian interior room dataset
- Multi-surface selection (tile floor AND accent wall simultaneously)
- Confidence score display to user
- "Re-analyze" button if result unsatisfactory
- Room type used to pre-filter tile catalog recommendations
- Automatic tile size suggestion based on room dimensions
- AR camera view using device camera (WebXR API)
