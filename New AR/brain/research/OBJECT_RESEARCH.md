# OBJECT_RESEARCH.md — Object Preservation & Compositing Technology
> **Brain / Research** | AI Tile Visualization Platform  
> Phase: 0.75 | Last Updated: 2026-07-03

---

## Problem Statement

When a user uploads a room photo containing furniture (sofas, tables, plants, people), the new tile must be rendered *under* the furniture. If the tile renders over the furniture, the visualization is ruined.

The system must:
1. Identify regions that belong to the floor
2. Identify foreground objects that overlap the floor boundary
3. Composite the foreground objects accurately over the new tile layer
4. Handle complex object boundaries (e.g., plant leaves, glass tables, table legs)

---

## The Segmentation Boundary Problem

In many naive implementations, object preservation relies entirely on the floor segmentation mask:
```
Result = (Tile * FloorMask) + (Original * (1 - FloorMask))
```

**Why this fails:**
Segmentation models (even SAM 2) often produce "hard" binary masks (0 or 1).
When a binary mask cuts across an object (like a blurry table leg or a transparent glass table), it creates a jagged, artificial edge. The composite looks "photoshopped."

---

## Candidate Approaches

### Approach 1: High-Precision Instance Segmentation (Mask2Former / SAM 2)

Use SAM 2 to generate extremely tight binary masks around every object.

**Mechanism**:
- Ask SAM to segment all foreground objects
- Exclude these from the floor mask

**Strengths**:
- Conceptually simple
- SAM 2 handles complex boundaries well

**Weaknesses**:
- Binary edge artifacts (aliasing) at object boundaries
- Fails completely on transparent/translucent objects (glass tables, sheer curtains)
- Shadows often get lumped into the object mask or floor mask incorrectly

---

### Approach 2: Image Matting (Alpha Matting)

Matting is different from segmentation. Segmentation assigns a hard label (0 or 1) to each pixel. Matting estimates an alpha value (0.0 to 1.0) representing the fractional foreground coverage, allowing for soft edges and transparency.

**Equation**: `I = alpha * Foreground + (1 - alpha) * Background`

**Models**:
- **ViTMatte**: State-of-the-art trimap-based matting.
- **MODNet**: Real-time portrait matting (no trimap needed).
- **Matting Anything Model (MAM)**: Combines SAM with matting.

**Algorithm (Trimap-based)**:
1. Generate binary floor mask using SAM
2. Erode mask → Definite Floor
3. Dilate mask → Definite Object
4. The region between (the boundary) = Unknown (Trimap)
5. Run ViTMatte on the trimap to get precise alpha values for the edges

**Strengths**:
- Perfect, hair-level detail on edges
- Handles motion blur, defocus blur, and some transparency
- Eliminates "photoshopped" cut-out look

**Weaknesses**:
- Computationally very expensive (adds ~500ms to pipeline)
- Matting models struggle with glass tables where the background is visible *through* the object

---

### Approach 3: Boundary Feathering (Guided Filter)

A fast, traditional CV approach to soften binary segmentation masks, guided by the original image edges.

**Algorithm**:
```python
def soften_floor_mask(image: np.ndarray, binary_mask: np.ndarray) -> np.ndarray:
    """
    Soften a binary mask to create a pseudo-alpha matte.
    Uses the original image to guide the edge transitions.
    """
    # 1. Convert mask to float
    mask_float = binary_mask.astype(np.float32)
    
    # 2. Use guided filter to align mask edges with image edges
    # The guide image helps push the mask boundary exactly to the object edge
    # while allowing for soft transitions where the image itself is blurry
    gray_guide = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    
    soft_mask = cv2.ximgproc.guidedFilter(
        guide=gray_guide,
        src=mask_float,
        radius=5,
        eps=1e-3
    )
    
    # Optional: apply slight blur for final feathering
    soft_mask = cv2.GaussianBlur(soft_mask, (3, 3), 0)
    
    return soft_mask
```

**Strengths**:
- Extremely fast (10ms)
- Removes jagged binary artifacts
- Aligns mask perfectly with visual edges

**Weaknesses**:
- Not a true alpha matte (struggles with hair, glass)

---

### Approach 4: Glass & Mirror Handling (Advanced)

Glass tables are the hardest problem in AR interior visualization. A simple mask cuts them out (leaving a floating glass top) or covers them completely with tile.

**Solution: Reflection/Transmission separation**
- Detect glass material
- Extract the reflection layer
- Render new tile *under* the reflection

**Research**: This requires specialized models (e.g., "Glass Segmentation Network").
**Conclusion**: Too complex for Phase 4. Will require fallback to manual polygon tuning.

---

## Layer Compositing Pipeline

To achieve realism, the compositing must combine the Soft Mask (Object Preservation), the Shadow Mask, and the Lighting-Adapted Tile.

```
Final_Pixel = (Original_Pixel * (1.0 - Soft_Floor_Mask)) + 
              (Adapted_Tile_Pixel * Soft_Floor_Mask * Shadow_Factor)
```

### WebGL Shader Implementation

```glsl
uniform sampler2D u_originalImage;
uniform sampler2D u_tileTexture;
uniform sampler2D u_softFloorMask;
uniform sampler2D u_shadowMask;

void main() {
    // 1. Get base pixels
    vec4 origColor = texture2D(u_originalImage, v_texCoord);
    
    // 2. Get masks (pre-computed on server)
    float floorAlpha = texture2D(u_softFloorMask, v_texCoord).r;
    float shadowOpacity = texture2D(u_shadowMask, v_texCoord).r;
    
    // 3. Early exit for background/objects
    if (floorAlpha < 0.01) {
        gl_FragColor = origColor;
        return;
    }
    
    // 4. Compute perspective tile color (simplified here)
    vec4 tileColor = getPerspectiveTileColor();
    
    // 5. Apply lighting to tile
    vec3 litTile = tileColor.rgb * lightingFactor;
    
    // 6. Apply shadow to lit tile
    vec3 shadowedTile = litTile * (1.0 - (shadowOpacity * 0.8));
    
    // 7. Final alpha composite (Object preservation)
    vec3 finalRGB = mix(origColor.rgb, shadowedTile, floorAlpha);
    
    gl_FragColor = vec4(finalRGB, 1.0);
}
```

---

## Comparison Summary

| Approach | Quality | Speed | Complexity | Hardware |
|----------|---------|-------|------------|----------|
| Raw SAM Mask | ⭐ | 0ms | Low | — |
| **Guided Filter (Feathering)** | **⭐⭐⭐** | **10ms** | **Low** | **CPU** |
| Matting (ViTMatte) | ⭐⭐⭐⭐⭐ | 500ms | High | GPU |

---

## Recommended Approach

### Phase 4: Guided Filter Feathering
Use the binary mask from SAM 2, but pass it through a Guided Filter server-side before sending it to the client. This smooths out the jagged edges and creates a soft composite boundary.

```python
# Server pipeline output includes:
# 1. H_matrix
# 2. soft_floor_mask (Base64 PNG, single channel, guided filter output)
# 3. shadow_mask (Base64 PNG, single channel)
```

### Phase 5: Matting Anything
Integrate an alpha matting model for high-fidelity edges, particularly around complex furniture like fluffy rugs, plants, or wireframe chairs.

---

## ADR Created
- ADR-018: Use Guided Filter mask softening for object preservation boundaries
