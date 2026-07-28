# 03_AI_PIPELINE.md — AI Pipeline Development Specification
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: AI Models, Inference, Segmentation, Depth, Lighting, Shadow  
> Phase: 4 | Last Updated: 2026-07-03

---

## Objective

Define the complete specification for building the AI enhancement layer. This governs model selection, inference architecture, API design, quality standards, and the autonomous image regression testing protocol.

---

## Phase 4 AI Pipeline Overview

```
Room Photo (uploaded by user)
          │
          ▼
┌─────────────────────────────────────────────────────────┐
│  STEP 1: Scene Understanding (YOLOv8)                   │
│  Input: RGB Image                                        │
│  Output: Room type + surface bounding boxes             │
│  Latency target: < 100ms                                │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│  STEP 2: Instance Segmentation (SAM 2)                  │
│  Input: RGB Image + surface hints from Step 1           │
│  Output: Polygon mask per surface (floor, wall)         │
│  Latency target: < 2s                                   │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│  STEP 3: Depth Estimation (Depth Anything V2)           │
│  Input: RGB Image                                        │
│  Output: Per-pixel depth map (normalized 0-1)           │
│  Latency target: < 500ms                                │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│  STEP 4: Perspective Analysis                           │
│  Input: Depth map + surface masks                       │
│  Output: Homography matrix H per surface                │
│  Algorithm: OpenCV findHomography + RANSAC              │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│  STEP 5: Texture Mapping (Client-side JS)               │
│  Input: H matrix + tile texture + tile parameters       │
│  Output: Perspective-correct tiled texture              │
│  Latency target: < 500ms tile switch                    │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│  STEP 6: Lighting Adaptation                            │
│  Input: Original image + tile texture layer             │
│  Output: Lighting-matched tile texture                  │
│  Method: Intrinsic image decomposition                  │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│  STEP 7: Shadow Reconstruction                          │
│  Input: Original image shadows + tile layer             │
│  Output: Shadow overlay map                             │
│  Method: Shadow mask extraction + alpha blend           │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│  STEP 8: Layer Composition                              │
│  Input: Original image + tile layer + shadow + lighting │
│  Output: Final composited image                         │
│  Method: Alpha blending + feathered edges               │
└─────────────────────────────────────────────────────────┘
                        │
                        ▼
              Final Visualization
```

---

## AI Models Specification

### Model 1: SAM 2 (Segment Anything Model 2)

| Field | Value |
|-------|-------|
| Source | Meta AI Research |
| Repo | https://github.com/facebookresearch/segment-anything-2 |
| License | Apache 2.0 |
| Variants | ViT-T (tiny), ViT-S (small), ViT-B (base), ViT-L (large), ViT-H (huge) |
| Recommended | ViT-B (balance of speed and accuracy) |
| Input | RGB image (any resolution) + optional prompts (points, boxes) |
| Output | Binary segmentation masks with confidence scores |
| Accuracy Benchmark | IoU > 0.85 on indoor scenes |
| Inference Time (GPU A10G) | ViT-B: ~300ms, ViT-L: ~800ms |
| Inference Time (CPU) | ViT-B: ~8s (not suitable for realtime) |
| GPU Memory | ViT-B: ~3GB VRAM |
| Fallback | Manual polygon drawing (current Phase 1 system) |

**Integration Pattern**:
```python
# FastAPI endpoint wrapper
from segment_anything import sam_model_registry, SamAutomaticMaskGenerator

sam = sam_model_registry["vit_b"](checkpoint="sam_vit_b.pth")
sam.to(device="cuda")  # or "cpu"
mask_generator = SamAutomaticMaskGenerator(
    sam,
    pred_iou_thresh=0.88,
    stability_score_thresh=0.92,
    min_mask_region_area=500  # Filter small noise regions
)

def segment_image(image_np: np.ndarray) -> list[dict]:
    masks = mask_generator.generate(image_np)
    # Sort by area descending (largest = floor)
    masks.sort(key=lambda x: x['area'], reverse=True)
    return masks
```

**Output post-processing**:
```python
# Convert SAM mask to polygon for frontend
import cv2

def mask_to_polygon(mask: np.ndarray) -> list[dict]:
    contours, _ = cv2.findContours(
        mask.astype(np.uint8), 
        cv2.RETR_EXTERNAL, 
        cv2.CHAIN_APPROX_SIMPLE
    )
    # Take largest contour, simplify with Douglas-Peucker
    contour = max(contours, key=cv2.contourArea)
    epsilon = 0.01 * cv2.arcLength(contour, True)
    approx = cv2.approxPolyDP(contour, epsilon, True)
    return [{"x": int(pt[0][0]), "y": int(pt[0][1])} for pt in approx]
```

---

### Model 2: Depth Anything V2

| Field | Value |
|-------|-------|
| Source | Depth Anything Team (CUHK + TikTok Research) |
| Repo | https://github.com/DepthAnything/Depth-Anything-V2 |
| License | Apache 2.0 |
| Variants | Small (24M params), Base (97M), Large (335M) |
| Recommended | Small (fastest, sufficient for perspective estimation) |
| Input | RGB image (any resolution, resized to 518×518 internally) |
| Output | Per-pixel relative depth map (0=near, 1=far) |
| Inference Time (GPU) | Small: ~50ms |
| Inference Time (CPU) | Small: ~800ms |
| GPU Memory | Small: ~300MB VRAM |

**Integration Pattern**:
```python
import torch
from depth_anything_v2.dpt import DepthAnythingV2

model = DepthAnythingV2(encoder='vits', features=64, out_channels=[48, 96, 192, 384])
model.load_state_dict(torch.load('depth_anything_v2_vits.pth'))
model.eval()
model = model.to('cuda')

def estimate_depth(image_np: np.ndarray) -> np.ndarray:
    with torch.no_grad():
        depth = model.infer_image(image_np)  # Returns normalized 0-1 depth map
    return depth
```

---

### Model 3: YOLOv8 (Room Detection)

| Field | Value |
|-------|-------|
| Source | Ultralytics |
| License | AGPL-3.0 |
| Variant | yolov8n (nano, fastest) |
| Purpose | Detect room type, identify floor/wall/ceiling regions |
| Input | RGB image |
| Output | Bounding boxes + class labels |
| Inference Time (CPU) | ~30ms (nano) |

**Usage**: Guide SAM mask selection by providing bounding box prompts for floor/wall regions.

---

## Inference Infrastructure

### Option A: Replicate.com (Recommended for Phase 4 start)

| Pros | Cons |
|------|------|
| Zero infrastructure management | Higher cost per call |
| Instant deployment | Cold starts possible |
| Pay-per-use | Less control |
| Pre-deployed SAM/Depth models available | Internet dependency |

```typescript
// Next.js API route using Replicate
import Replicate from 'replicate';

const replicate = new Replicate({ auth: process.env.REPLICATE_API_TOKEN });

export async function POST(request: Request) {
  const { imageUrl } = await request.json();
  
  const output = await replicate.run(
    "meta/sam-2:version",
    { input: { image: imageUrl } }
  );
  
  return NextResponse.json({ masks: output });
}
```

### Option B: Modal.com (Recommended for Phase 4 scale)

```python
# modal_app.py
import modal

app = modal.App("sr-marbles-ai")

@app.function(gpu="A10G", image=modal.Image.debian_slim().pip_install("segment_anything"))
def segment(image_bytes: bytes) -> dict:
    import numpy as np
    import cv2
    # ... inference code
    return {"masks": [...]}
```

### Option C: Self-hosted FastAPI

```python
# ai/main.py
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
import numpy as np
import cv2

app = FastAPI()

@app.post("/segment")
async def segment(file: UploadFile = File(...)):
    image_bytes = await file.read()
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    masks = run_sam(image)
    polygons = [mask_to_polygon(m['segmentation']) for m in masks]
    return JSONResponse({"masks": polygons})

@app.post("/depth")
async def depth(file: UploadFile = File(...)):
    image_bytes = await file.read()
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    depth_map = run_depth(image)
    return JSONResponse({"depth": depth_map.tolist()})
```

---

## Perspective Correction Algorithm

```python
# Compute homography from depth map + floor mask

def compute_floor_homography(
    depth_map: np.ndarray,
    floor_mask: np.ndarray,
    image_shape: tuple
) -> np.ndarray:
    """
    Given depth map and floor mask, compute homography matrix
    that maps tile texture coordinates to image coordinates.
    
    Returns 3x3 homography matrix H.
    """
    h, w = image_shape[:2]
    
    # Sample floor pixels and their depths
    floor_pixels = np.where(floor_mask)
    depths = depth_map[floor_pixels]
    
    # Estimate vanishing point from depth gradient
    # ... (simplified here)
    
    # Define source points (tile texture corners)
    src_pts = np.float32([[0, 0], [1, 0], [1, 1], [0, 1]])
    
    # Define destination points in image space (warped by depth)
    dst_pts = estimate_floor_corners(depth_map, floor_mask)
    
    H, _ = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
    return H
```

---

## Image Regression Testing Protocol

### Test Images Directory
```
dummy images/
├── bathroom_01.jpg     ← Bathroom with visible floor tiles
├── bathroom_02.jpg     ← Bathroom with visible wall tiles
├── kitchen_01.jpg      ← Kitchen with floor
├── kitchen_02.jpg      ← Kitchen with backsplash wall
├── living_room_01.jpg  ← Living room with large floor area
├── living_room_02.jpg  ← Angled/perspective floor view
├── hallway_01.jpg      ← Narrow hallway with perspective
├── bedroom_01.jpg      ← Bedroom with floor
└── outdoor_01.jpg      ← Outdoor patio (edge case)
```

### Per-Image Validation Report Schema
```json
{
  "image": "bathroom_01.jpg",
  "build": "v2.0.0",
  "timestamp": "2026-07-03T12:00:00+05:30",
  "processing_time_ms": 1842,
  
  "segmentation": {
    "masks_found": 3,
    "floor_mask_detected": true,
    "floor_coverage_percent": 62.4,
    "floor_confidence": 0.91,
    "wall_mask_detected": true,
    "wall_confidence": 0.88,
    "polygon_points": 14,
    "pass": true
  },
  
  "depth": {
    "min_depth": 0.12,
    "max_depth": 0.98,
    "mean_depth_floor": 0.45,
    "mean_depth_wall": 0.82,
    "gradient_direction": "correct",
    "pass": true
  },
  
  "perspective": {
    "homography_computed": true,
    "condition_number": 12.4,
    "tile_scale_near": 1.0,
    "tile_scale_far": 0.43,
    "perspective_ratio": 0.43,
    "pass": true
  },
  
  "lighting": {
    "adapted": true,
    "brightness_match_percent": 94,
    "contrast_match_percent": 88,
    "pass": true
  },
  
  "final_render": {
    "tile_visible": true,
    "perspective_correct": true,
    "lighting_adapted": true,
    "no_artifacts": true,
    "edge_feathering": true,
    "pass": true
  },
  
  "regression": {
    "vs_previous_build": "v1.9.0",
    "segmentation_iou_change": "+0.02",
    "depth_mae_change": "-0.003",
    "render_ssim_change": "+0.015",
    "pass": true
  },
  
  "overall": "PASS",
  "output_image": "outputs/2026-07-03_1200/bathroom_01_final.png"
}
```

### Regression Threshold Rules
| Metric | Max Acceptable Regression |
|--------|--------------------------|
| Segmentation IoU | -0.05 (5 percentage points) |
| Depth MAE | +0.02 |
| Render SSIM | -0.03 |
| Processing time | +20% |

If any regression exceeds threshold: **block merge, alert developer**.

---

## Expected Behaviour

### Auto-Segmentation UX Flow
1. User uploads room photo
2. UI shows "Analyzing your room..." with spinner
3. App calls `POST /api/ai/segment`
4. Response returns polygon array
5. Polygons rendered as selectable overlays on image
6. User taps/clicks target region (floor or wall)
7. Tile visualization begins in selected region
8. If segmentation fails/times out: fallback to manual drawing mode
9. Timeout: 8 seconds (show fallback message)

### Depth + Perspective UX Flow
1. (Transparent to user — happens automatically)
2. Depth map computed when image uploaded
3. Cached in `visualization_sessions` by image hash
4. Tile switch: only re-runs texture mapping (uses cached depth)
5. Perspective-correct tiles render seamlessly

---

## Success Criteria

- [ ] SAM 2 segments floor correctly in > 85% of test images
- [ ] Depth Anything produces valid depth gradients in 100% of test images
- [ ] Perspective correction visible: tiles smaller near horizon
- [ ] Tile switch after initial setup < 500ms
- [ ] Full pipeline (cold start) < 8 seconds
- [ ] Fallback to manual mode when AI fails
- [ ] All 9 test images produce `PASS` validation reports
- [ ] No regressions > threshold when code changes
- [ ] Lighting adaptation: tile brightness matches room ± 10%
- [ ] Shadow reconstruction visible under tile edges
- [ ] No visual artifacts (seams, halos, color bleeding)

---

## Failure Conditions

- ❌ SAM returns empty mask list on valid room photo
- ❌ Depth map is uniform (no gradient — model failure)
- ❌ Perspective correction makes tiles larger near horizon (wrong direction)
- ❌ Tile switch time > 2 seconds
- ❌ Total pipeline > 15 seconds (unacceptable UX)
- ❌ Application crashes when AI service is unavailable
- ❌ Fallback to manual mode doesn't trigger on AI timeout
- ❌ Visual artifacts: halos around tile edges, color banding
- ❌ Regression detected but merge not blocked

---

## Performance Targets

| Step | Target (GPU) | Target (CPU fallback) |
|------|-----------|-----------------------|
| SAM 2 segmentation | < 2s | < 15s (acceptable for once-per-image) |
| Depth estimation | < 500ms | < 5s |
| Perspective computation | < 50ms | < 50ms |
| Texture mapping (client) | < 200ms | < 200ms |
| Lighting adaptation | < 300ms | < 1s |
| Shadow reconstruction | < 200ms | < 500ms |
| Tile switch (cached) | < 500ms | < 500ms |
| **Total (first load)** | **< 4s** | **< 20s** |

---

## Known Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|-----------|
| GPU cold start > 30s | HIGH | BAD UX | Keep-warm strategy; fallback to manual |
| SAM wrong region selected | MEDIUM | Wrong tile placement | User can tap to select correct mask |
| Depth model fails indoors | LOW | No perspective | Graceful fallback to flat mapping |
| Lighting model washes out tiles | MEDIUM | Ugly render | Blend strength cap at 50% |
| Model update breaks regression | LOW | Silent quality drop | Regression tests block merge |

---

## Completion Checklist

- [ ] AI inference platform selected (ADR logged in DECISIONS.md)
- [ ] FastAPI microservice created (`ai/` directory)
- [ ] SAM 2 integration complete
- [ ] Depth Anything V2 integration complete
- [ ] YOLOv8 room detection complete
- [ ] Perspective correction algorithm implemented
- [ ] Lighting adaptation implemented
- [ ] Shadow reconstruction implemented
- [ ] `/api/ai/segment` endpoint live
- [ ] `/api/ai/depth` endpoint live
- [ ] All 9 test images pass validation
- [ ] Regression test framework active
- [ ] Fallback to manual polygon verified
- [ ] Performance targets met on GPU
- [ ] brain/AI_MODELS.md updated with final model versions
- [ ] brain/PIPELINE.md updated with actual implementation
