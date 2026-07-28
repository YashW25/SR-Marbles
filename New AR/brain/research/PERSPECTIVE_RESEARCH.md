# PERSPECTIVE_RESEARCH.md — Perspective Estimation Technology Comparison
> **Brain / Research** | AI Tile Visualization Platform  
> Phase: 0.75 | Last Updated: 2026-07-03

---

## Problem Statement

When tiles are applied to a floor in a perspective photo, they must appear smaller in the distance and larger in the foreground. A flat repeating texture pattern looks unrealistic. The system must:

1. Estimate the **floor plane orientation** in 3D space from a 2D image
2. Compute a **homography matrix** H that maps a flat tile texture to perspective-correct image coordinates
3. Handle diverse camera angles (top-down, angled, near-horizontal)
4. Work robustly on indoor scenes without known camera parameters

The technical challenge: given only a 2D RGB image, recover the perspective transform of a flat surface.

---

## Core Concepts

### Homography (H)
A 3×3 matrix that maps points from one plane to another via projective transformation:
```
[x']     [h11 h12 h13] [x]
[y']  =  [h21 h22 h23] [y]
[w']     [h31 h32 h33] [1]

Final coords: (x'/w', y'/w')
```
8 degrees of freedom. Requires minimum 4 point correspondences to solve.

### The Floor-as-Plane Assumption
For floor tile mapping, we assume the floor is a flat planar surface (reasonable for most rooms). The homography between the floor plane and the image is determined by:
- Camera position and orientation
- Floor plane normal (approximately vertical, pointing up)
- Camera intrinsics (focal length, principal point)

---

## Candidate Approaches

### Approach 1: Depth Map + Floor Mask → Homography (RECOMMENDED)

**Algorithm**:
```python
def compute_floor_homography_from_depth(
    depth_map: np.ndarray,
    floor_mask: np.ndarray,
    image_shape: tuple
) -> np.ndarray:
    """
    Use depth map and floor mask to estimate floor homography.
    
    Strategy:
    1. Fit a plane to the floor depth values (RANSAC)
    2. Sample 4 corner correspondences from the floor plane
    3. Compute homography from correspondences
    """
    h, w = image_shape[:2]
    
    # Get floor pixel coordinates and their depth values
    ys, xs = np.where(floor_mask > 0)
    depths = depth_map[ys, xs]
    
    # Fit plane: depth = a*x + b*y + c (RANSAC for robustness)
    coords = np.column_stack([xs, ys])
    plane_model = fit_plane_ransac(coords, depths)  # Returns (a, b, c)
    a, b, c = plane_model
    
    # Sample 4 floor corners from the plane model
    # These are reference points on the physical floor tile grid
    # Map 1m x 1m grid squares to image coordinates
    floor_pts_3d = np.float32([
        [0, 0], [1, 0], [1, 1], [0, 1]   # Unit square in "floor space"
    ])
    
    # Project these through the depth plane to find image positions
    img_pts = project_floor_points(floor_pts_3d, plane_model, (h, w))
    
    # Compute homography
    H = cv2.getPerspectiveTransform(floor_pts_3d, img_pts)
    return H
```

**Strengths**:
- Uses actual depth data → most accurate
- Works even without vanishing points
- Handles extreme camera angles
- Combines well with SAM 2 floor mask

**Weaknesses**:
- Requires depth model (adds latency)
- Relative depth may not give metric accuracy
- Sensitive to depth map quality

---

### Approach 2: Vanishing Point Detection

**Algorithm**: Detect parallel floor lines (tile grout, floorboard edges) → find their convergence point (vanishing point) → compute perspective transform.

```python
# Step 1: Edge detection
edges = cv2.Canny(image_gray, 50, 150)

# Step 2: Hough line detection
lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)

# Step 3: Find vanishing point (intersection of parallel lines)
# For floor: horizontal lines converge to vanishing point on horizon
vp = find_vanishing_point(lines)

# Step 4: Compute homography from vanishing point + floor corners
H = compute_H_from_vp(vp, floor_corners)
```

**Strengths**:
- No depth model required (lighter pipeline)
- Works well on tiled floors (natural grid lines!)
- Fast computation
- Interpretable result

**Weaknesses**:
- Fails on plain/untiled floors (no lines to detect)
- Unreliable on soft surfaces (carpet, rugs)
- Sensitive to clutter and furniture
- Requires visible parallel lines
- Misses vanishing point if camera nearly top-down

**Benchmark**: On structured floors with visible tiles: ~0.85 accuracy. On plain floors: ~0.35 accuracy.

---

### Approach 3: Horizon Line Estimation

**Algorithm**: Estimate the horizon line (boundary between floor and wall) using:
1. Floor/wall segmentation boundary
2. Semantic gradient analysis
3. Fit a line to the floor/wall boundary

```python
def estimate_horizon_from_masks(floor_mask, wall_mask, image_h):
    # Find the top boundary of the floor mask
    floor_top_y = []
    for col in range(floor_mask.shape[1]):
        col_mask = floor_mask[:, col]
        if col_mask.any():
            floor_top_y.append(col_mask.argmax())
    
    # Fit a line through the floor boundary
    xs = np.arange(len(floor_top_y))
    ys = np.array(floor_top_y)
    coeffs = np.polyfit(xs, ys, 1)  # Linear horizon
    horizon_slope, horizon_intercept = coeffs
    
    return horizon_slope, horizon_intercept
```

**Strengths**:
- Uses segmentation output (already computed)
- No additional models needed
- Fast

**Weaknesses**:
- Horizon line alone insufficient for full homography
- Needs additional constraints (vanishing points)
- Poor on oblique camera angles

---

### Approach 4: Learning-Based Perspective Estimation

#### 4a. PersFormer / PerspNet
Neural networks trained to directly predict floor plane homography from images.

**Performance**: ~0.88 IoU on standard benchmarks.  
**Speed**: ~50-100ms on GPU.  
**Issue**: Models trained on specific datasets may not generalize to Indian home interiors.

#### 4b. GeoNet / PlaneRCNN
Predict planar surface segmentation + surface normals.

**PlaneRCNN** (Facebook Research):
- Outputs planes as surface normals + depth
- Directly gives floor plane equation
- COCO-trained: may not generalize without fine-tuning
- ~200ms inference

**Strengths**: Direct output of surface normals → directly usable for homography  
**Weaknesses**: Requires fine-tuning, complex setup, not actively maintained

---

### Approach 5: OpenCV Homography (Pure Geometric)

**Manual approach**: User clicks 4 floor corner points → compute H directly.

```python
# This is essentially what Phase 1 manual polygon does
# Can be extended: detect grid points automatically
src_pts = np.float32([[0,0],[tile_w,0],[tile_w,tile_h],[0,tile_h]])
dst_pts = np.float32([[p1.x,p1.y],[p2.x,p2.y],[p3.x,p3.y],[p4.x,p4.y]])
H = cv2.getPerspectiveTransform(src_pts, dst_pts)
```

**Strengths**: Reliable, fast, no models needed  
**Weaknesses**: Requires manual input (defeats automation purpose)

---

## Comparison Table

| Approach | Accuracy | Speed | Dependencies | Auto? | Floor type |
|----------|----------|-------|--------------|-------|------------|
| **Depth + RANSAC** | ⭐⭐⭐⭐⭐ | Med (depth model) | Depth model | ✅ | Any |
| Vanishing Point | ⭐⭐⭐ (tiled) | Fast | OpenCV | ✅ | Tiled only |
| Horizon Estimation | ⭐⭐ | Fast | Segmentation | ✅ (partial) | Any |
| PersFormer | ⭐⭐⭐⭐ | Med | Pretrained model | ✅ | Seen in training |
| PlaneRCNN | ⭐⭐⭐⭐ | Slow | Heavy model | ✅ | Seen in training |
| Manual (OpenCV) | ⭐⭐⭐⭐⭐ | Instant | None | ❌ | Any |

---

## Recommended Pipeline

### Primary: **Depth Map + RANSAC Plane Fit → OpenCV Homography**

This is the most robust approach:

```python
def compute_perspective_homography(
    image: np.ndarray,
    depth_map: np.ndarray,
    floor_mask: np.ndarray,
    tile_size_px: int = 256
) -> tuple[np.ndarray, float]:
    """
    Compute homography for perspective-correct tile mapping.
    
    Returns:
        H: 3x3 homography matrix
        confidence: 0.0-1.0 quality estimate
    """
    h, w = image.shape[:2]
    
    # Step 1: Get floor pixel coordinates and normalized depths
    ys, xs = np.where(floor_mask > 0)
    if len(ys) < 50:
        return None, 0.0  # Not enough floor pixels
    
    depths = depth_map[ys, xs].astype(np.float64)
    
    # Step 2: Fit plane to floor depths with RANSAC
    from sklearn.linear_model import RANSACRegressor
    coords_3d = np.column_stack([
        xs / w,       # Normalize to [0, 1]
        ys / h,
        np.ones(len(xs))
    ])
    
    ransac = RANSACRegressor(
        min_samples=0.5,
        residual_threshold=0.03,
        max_trials=100
    )
    ransac.fit(np.column_stack([xs/w, ys/h]), depths)
    inlier_ratio = ransac.inlier_mask_.sum() / len(ys)
    
    if inlier_ratio < 0.4:  # Floor is not planar → poor quality
        confidence = inlier_ratio
    else:
        confidence = min(inlier_ratio * 1.2, 1.0)
    
    # Step 3: Sample 4 floor plane points for homography
    # Choose corners of the floor bounding box in image space
    floor_bbox = get_floor_bbox(floor_mask)
    src_pts = np.float32([
        [0, 0], [tile_size_px, 0],
        [tile_size_px, tile_size_px], [0, tile_size_px]
    ])
    
    # Project floor bbox corners through plane model to get tile grid positions
    plane_coeffs = ransac.estimator_.coef_
    dst_pts = project_tile_corners_to_image(
        floor_bbox, plane_coeffs, (h, w)
    )
    
    # Step 4: Compute homography
    H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
    
    return H, confidence


def apply_perspective_tiles(
    canvas: np.ndarray,
    tile_texture: np.ndarray,
    H: np.ndarray,
    floor_mask: np.ndarray
) -> np.ndarray:
    """
    Apply tile texture to floor with perspective correction.
    
    Uses inverse homography to map each canvas pixel back to 
    tile texture coordinates.
    """
    h, w = canvas.shape[:2]
    tile_h, tile_w = tile_texture.shape[:2]
    
    H_inv = np.linalg.inv(H)
    
    # Create mesh grid of all pixels
    ys, xs = np.where(floor_mask > 0)
    
    # Transform floor pixels to tile texture space
    pts = np.column_stack([xs, ys, np.ones(len(xs))]).T  # (3, N)
    tile_pts = H_inv @ pts  # (3, N)
    tile_xs = tile_pts[0] / tile_pts[2]
    tile_ys = tile_pts[1] / tile_pts[2]
    
    # Tile wrap (modulo)
    tile_xs = tile_xs % tile_w
    tile_ys = tile_ys % tile_h
    
    # Sample texture (bilinear interpolation via remap)
    map_x = tile_xs.reshape(floor_mask.shape[0], -1).astype(np.float32)
    map_y = tile_ys.reshape(floor_mask.shape[0], -1).astype(np.float32)
    
    tile_layer = cv2.remap(tile_texture, map_x, map_y, cv2.INTER_LINEAR)
    
    # Apply to canvas only in floor mask region
    result = canvas.copy()
    result[floor_mask > 0] = tile_layer[floor_mask > 0]
    
    return result
```

### Secondary (Hybrid): **Vanishing Point + Depth**

For floors with existing tile grout lines visible:
1. Detect vanishing points from floor line segments
2. Use depth map to validate/refine
3. Combine for more accurate H

### Fallback: **Flat Mapping (Phase 1 behavior)**

If homography computation fails (confidence < 0.4):
```python
# Fall back to flat tile mapping (no perspective)
# Equivalent to H = identity for tile tiling
H = np.eye(3)
confidence = 0.0
```

---

## Confidence Scoring

The system should communicate perspective confidence to the user:

| Confidence | Behavior | User Message |
|------------|----------|-------------|
| > 0.75 | Full perspective correction | No message |
| 0.4–0.75 | Partial perspective | "Perspective approximate" |
| < 0.4 | Flat mapping | "Using flat tile view" |

---

## ADR Created
- ADR-013: Use Depth+RANSAC → OpenCV homography for perspective (see DECISIONS.md)
