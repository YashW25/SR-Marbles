# LIGHTING_RESEARCH.md — Lighting Adaptation Technology Comparison
> **Brain / Research** | AI Tile Visualization Platform  
> Phase: 0.75 | Last Updated: 2026-07-03

---

## Problem Statement

When a tile texture is overlaid on a room floor, it looks artificial if it doesn't match the room's lighting conditions. A white marble tile in a dim, warm-lit room should appear dimmer and warmer — not bright white as in the texture photo.

The system must:
1. Extract the room's lighting characteristics (brightness, color temperature, directionality)
2. Modify the tile texture appearance to match those conditions
3. Preserve specular highlights appropriate to the tile finish (glossy vs. matte)
4. Handle spatially varying illumination (one side of room brighter than the other)

---

## Key Concepts

### Intrinsic Image Decomposition
An image `I` can be decomposed into:
```
I(x,y) = R(x,y) × L(x,y)

R = Reflectance (albedo) — the tile's "true color" independent of lighting
L = Shading (illumination) — how light falls on the surface
```

Goal: Extract `L` from the room's floor region, apply it to the tile texture.

---

## Candidate Approaches

### Approach 1: Histogram Matching (Simplest)

Match the luminance histogram of the tile texture to the original floor histogram.

```python
def histogram_match_lighting(
    tile: np.ndarray,
    floor_region: np.ndarray
) -> np.ndarray:
    """
    Match tile luminance distribution to room floor region.
    
    Converts both to LAB color space, matches L channel only.
    """
    import cv2
    from skimage.exposure import match_histograms
    
    # Convert to LAB
    tile_lab = cv2.cvtColor(tile, cv2.COLOR_BGR2LAB)
    floor_lab = cv2.cvtColor(floor_region, cv2.COLOR_BGR2LAB)
    
    # Match only L channel (luminance)
    tile_lab[:,:,0] = match_histograms(tile_lab[:,:,0], floor_lab[:,:,0])
    
    # Optional: partially match color channels (A and B = color)
    blend = 0.3  # 30% color temperature matching
    tile_lab[:,:,1] = tile_lab[:,:,1] * (1 - blend) + \
                      match_histograms(tile_lab[:,:,1], floor_lab[:,:,1]) * blend
    tile_lab[:,:,2] = tile_lab[:,:,2] * (1 - blend) + \
                      match_histograms(tile_lab[:,:,2], floor_lab[:,:,2]) * blend
    
    result = cv2.cvtColor(tile_lab, cv2.COLOR_LAB2BGR)
    return result
```

**Speed**: < 10ms  
**Quality**: ⭐⭐⭐ — Simple but effective for moderate lighting differences  
**Limitation**: Destroys tile's color identity if floor is strongly colored; no spatial variation

---

### Approach 2: Multiplicative Illumination Transfer (Recommended Core Method)

Extract the floor's illumination map and multiply it onto the tile texture.

```python
def multiplicative_light_transfer(
    tile_texture: np.ndarray,       # 512x512 tile
    room_image: np.ndarray,         # Full room photo
    floor_mask: np.ndarray,         # Binary floor mask
    depth_map: np.ndarray,          # Depth map (for spatial variation)
) -> np.ndarray:
    """
    Transfer room lighting onto tile texture using multiplicative illumination.
    
    This preserves the tile's color identity while adapting to room lighting.
    """
    # Step 1: Estimate room floor illumination
    # Assume floor has approximately uniform reflectance
    # Then illumination ≈ floor_image / mean_floor_brightness
    floor_pixels = room_image[floor_mask > 0].astype(np.float32)
    
    # Compute mean floor luminance (LAB L channel)
    floor_lab = cv2.cvtColor(room_image, cv2.COLOR_BGR2LAB).astype(np.float32)
    floor_L = floor_lab[:,:,0]
    
    # Floor illumination map: normalized brightness of floor region
    floor_mean_L = floor_L[floor_mask > 0].mean()
    illum_map = floor_L / (floor_mean_L + 1e-8)  # Normalized: 1.0 = average brightness
    illum_map = np.clip(illum_map, 0.3, 2.0)     # Clamp extreme values
    
    # Step 2: Resize illumination map to match tile texture
    # Take a patch from the floor center (most representative)
    floor_center = get_floor_center_patch(floor_mask, size=(64, 64))
    illum_patch = illum_map[
        floor_center[1]:floor_center[1]+64,
        floor_center[0]:floor_center[0]+64
    ]
    
    # Compute scalar adjustments
    brightness_factor = illum_patch.mean()
    color_temp = estimate_color_temperature(room_image, floor_mask)
    
    # Step 3: Apply to tile texture
    tile_adapted = tile_texture.astype(np.float32)
    
    # Brightness adjustment (multiply L channel in LAB)
    tile_lab = cv2.cvtColor(tile_adapted.astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    tile_lab[:,:,0] = np.clip(tile_lab[:,:,0] * brightness_factor, 0, 255)
    
    # Color temperature shift (adjust B channel for warm/cool)
    tile_lab[:,:,2] = np.clip(tile_lab[:,:,2] + color_temp.b_shift * 0.3, 0, 255)
    tile_lab[:,:,1] = np.clip(tile_lab[:,:,1] + color_temp.a_shift * 0.2, 0, 255)
    
    result = cv2.cvtColor(tile_lab.astype(np.uint8), cv2.COLOR_LAB2BGR)
    return result


def estimate_color_temperature(image: np.ndarray, mask: np.ndarray) -> ColorTemp:
    """Estimate color temperature from floor region."""
    region = image[mask > 0].astype(np.float32)
    mean_b = region[:, 0].mean()
    mean_g = region[:, 1].mean()
    mean_r = region[:, 2].mean()
    
    # Warm light (incandescent): high R, low B
    # Cool light (daylight): high B, lower R
    # Neutral (fluorescent): roughly equal
    b_shift = (mean_r - mean_b) * 0.3   # Positive = warm shift toward b-channel
    a_shift = (mean_r + mean_b) / 2 - mean_g  # Green/magenta shift
    
    return ColorTemp(b_shift=b_shift, a_shift=a_shift)
```

**Speed**: ~20ms  
**Quality**: ⭐⭐⭐⭐ — Good preservation of tile identity with realistic lighting

---

### Approach 3: Intrinsic Image Decomposition (Advanced)

Separate the scene into reflectance (albedo) and shading layers, then apply the shading layer to the tile.

**Available models**:
- **IIW (Intrinsic Images in the Wild)**: MIT license. Crowd-sourced annotation training.
- **CGIntrinsics**: MIT. Trained on synthetic + real data.
- **Omnidata**: MIT. Part of larger vision foundation model.
- **IntrinsicNet**: Modern neural approach.

```python
# Using IIW-trained network
from intrinsic import decompose

shading, reflectance = decompose(room_image)

# Resample floor shading to tile texture dimensions
floor_shading = shading[floor_mask > 0]
mean_shading = floor_shading.mean()
spatial_shading = downsample_to_tile(shading, floor_mask, tile_size=(512,512))

# Apply shading to tile
tile_adapted = tile_texture * (spatial_shading / 0.5)  # Normalize to 0.5=neutral
tile_adapted = np.clip(tile_adapted, 0, 255).astype(np.uint8)
```

**Speed**: ~100-500ms (model inference)  
**Quality**: ⭐⭐⭐⭐⭐ — Best theoretical quality  
**Practical issue**: IIW model can fail on extreme lighting or very dark images  
**Decision**: Overkill for Phase 4 initial implementation; use as enhancement in Phase 5

---

### Approach 4: Environment Map Estimation (PBR-Based)

For physically based rendering with glossy tile reflections:
1. Estimate environment lighting (HDR environment map) from room photo
2. Apply to tile using BRDF model (Lambertian for matte, GGX for glossy)
3. Render specular highlights for polished marble tiles

**Tools**: EnvMapNet, DiffusionLight, EMLight

**When to use**: Phase 5, for high-fidelity renders where users want realistic reflections on glossy tiles.

---

### Approach 5: Neural Style Transfer (Rejected)

Apply room's "style" to tile texture using neural style transfer.

**Rejected because**:
- Destroys tile texture identity (makes marble look like the original floor)
- Slow (1-10 seconds per frame)
- Not controllable
- Not the right tool — we want lighting, not style

---

## Comparison Table

| Approach | Quality | Speed | Preserves tile identity | Spatial variation | Complexity |
|----------|---------|-------|------------------------|-------------------|------------|
| Histogram matching | ⭐⭐⭐ | 10ms | Partial | ❌ | Low |
| **Multiplicative transfer** | **⭐⭐⭐⭐** | **20ms** | **✅** | **Partial** | **Medium** |
| Intrinsic decomposition | ⭐⭐⭐⭐⭐ | 200ms | ✅ | ✅ | High |
| PBR environment map | ⭐⭐⭐⭐⭐ | 500ms+ | ✅ | ✅ | Very High |
| Neural style transfer | ⭐ | 5000ms | ❌ | ❌ | High |

---

## Finish-Specific Adaptation

Different tile finishes require different lighting treatment:

```python
FINISH_LIGHTING_PARAMS = {
    'Polished': {
        'specular_strength': 0.4,    # High specular (reflective surface)
        'diffuse_strength': 0.6,
        'brightness_sensitivity': 0.8,  # More affected by lighting
        'add_highlights': True,
    },
    'Glossy': {
        'specular_strength': 0.3,
        'diffuse_strength': 0.7,
        'brightness_sensitivity': 0.7,
        'add_highlights': True,
    },
    'Matte': {
        'specular_strength': 0.0,    # No specular (diffuse only)
        'diffuse_strength': 1.0,
        'brightness_sensitivity': 0.6,
        'add_highlights': False,
    },
    'Textured': {
        'specular_strength': 0.1,
        'diffuse_strength': 0.9,
        'brightness_sensitivity': 0.5,
        'add_highlights': False,
    },
}
```

For polished/glossy tiles, add specular highlight:
```python
def add_specular_highlight(tile: np.ndarray, light_pos: tuple, intensity: float) -> np.ndarray:
    """Add Blinn-Phong specular highlight to simulate glossy tile."""
    h, w = tile.shape[:2]
    lx, ly = light_pos
    
    # Compute per-pixel specular intensity
    ys, xs = np.mgrid[0:h, 0:w]
    dist_from_light = np.sqrt((xs - lx*w)**2 + (ys - ly*h)**2)
    specular = np.exp(-dist_from_light**2 / (2 * (w*0.3)**2))  # Gaussian
    specular = (specular * intensity * 255).astype(np.uint8)
    
    tile_bright = tile.copy()
    for c in range(3):
        tile_bright[:,:,c] = np.clip(tile[:,:,c].astype(int) + specular, 0, 255)
    
    return tile_bright
```

---

## Blend Strength Control

**Critical design decision**: How much lighting adaptation to apply.

Too much → tile texture becomes unrecognizable (looks like original floor)  
Too little → tile looks artificially pasted

**Recommended**: Blend factor between 0.3–0.6, tunable by finish type:
```python
def blend_adapted(original: np.ndarray, adapted: np.ndarray, blend: float) -> np.ndarray:
    return cv2.addWeighted(original, 1.0 - blend, adapted, blend, 0)
```

Default blend strengths:
| Finish | Blend Factor |
|--------|-------------|
| Polished | 0.55 |
| Glossy | 0.50 |
| Matte | 0.40 |
| Textured | 0.35 |

---

## Recommended Approach

### Phase 4: Multiplicative Illumination Transfer (20ms, fast and good)

1. Compute mean floor brightness and color temperature from masked floor region
2. Apply brightness and color temperature correction to tile in LAB color space
3. Add specular highlight based on tile finish type
4. Blend at finish-appropriate strength (0.35–0.55)

### Phase 5 Enhancement: Intrinsic Decomposition (spatial variation)

For premium renders with spatially varying lighting (one side brighter than the other).

---

## ADR Created
- ADR-016: Use multiplicative illumination transfer for Phase 4 lighting adaptation
