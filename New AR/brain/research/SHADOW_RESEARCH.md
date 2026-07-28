# SHADOW_RESEARCH.md — Shadow Preservation Technology Comparison
> **Brain / Research** | AI Tile Visualization Platform  
> Phase: 0.75 | Last Updated: 2026-07-03

---

## Problem Statement

When replacing a floor with a new tile texture, existing shadows (from furniture, walls, or people) must be preserved and applied over the new tile. If shadows are lost, the furniture appears to "float" above the floor, completely destroying the realism of the visualization.

The system must:
1. Extract shadows from the original floor region
2. Separate shadow information from the original floor texture/color
3. Blend the extracted shadows realistically over the new tile texture
4. Execute fast enough for interactive rendering

---

## Key Concepts

### Shadow Modeling
A shadow is a reduction in illumination. In the intrinsic image model (I = R × L), a shadow is a region where L is significantly lower than the surrounding unshadowed areas.

### The Problem with Color
If the original floor is red, the shadowed region is dark red. We cannot simply overlay the "dark red" pixels over a white marble tile, or the shadow will tint the marble red. We must extract the *luminance reduction* (alpha/opacity) independently of color.

---

## Candidate Approaches

### Approach 1: Luminance Ratio (Alpha Blending)

**Algorithm**:
Compare the luminance of each floor pixel to the average or expected "unshadowed" luminance of the floor.

```python
def extract_shadow_mask_ratio(
    image: np.ndarray, 
    floor_mask: np.ndarray
) -> np.ndarray:
    """Extract shadow opacity mask using luminance ratio."""
    # Convert to LAB for luminance (L channel)
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0].astype(np.float32)
    
    # 1. Estimate unshadowed floor luminance (P85 or P90)
    # Using 85th percentile assumes 15% of floor is highlighted, 
    # most is normal, and some is shadowed
    floor_L = L[floor_mask > 0]
    unshadowed_L = np.percentile(floor_L, 85)
    
    # 2. Compute shadow ratio
    # ratio = L(x,y) / L_unshadowed
    # If ratio < 1.0, it's a shadow (or a dark pattern on the floor)
    ratio = L / (unshadowed_L + 1e-8)
    
    # 3. Convert ratio to opacity (alpha)
    # shadow = 1.0 - ratio (clamped)
    shadow_opacity = np.clip(1.0 - ratio, 0.0, 1.0)
    
    # Filter noise
    shadow_opacity = cv2.GaussianBlur(shadow_opacity, (5, 5), 0)
    
    return shadow_opacity
```

**Blending**:
```python
# Multiply shadow over new tile (subtract from brightness)
tile_darkened = tile_texture * (1.0 - (shadow_opacity * shadow_strength))
```

**Strengths**:
- Very fast (< 10ms)
- Simple to implement (can easily run in WebGL shader)
- Good for uniformly colored floors

**Weaknesses**:
- **Pattern problem**: Interprets dark patterns on the original floor (e.g., grout lines, dark wood grain) as shadows.
- Fails on multi-colored floors (e.g., checkerboard).

---

### Approach 2: HSV Saturation-Value Analysis

Shadows typically cause a drop in Value (brightness) and an increase in Saturation (due to ambient light scattering).

```python
def extract_shadow_hsv(image: np.ndarray, floor_mask: np.ndarray) -> np.ndarray:
    """Extract shadows using HSV heuristics."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).astype(np.float32)
    S = hsv[:, :, 1]
    V = hsv[:, :, 2]
    
    # Shadow heuristic: Low V, High S relative to local neighborhood
    # Use bilateral filter to get local unshadowed estimate preserving edges
    V_local_max = cv2.dilate(V, np.ones((15, 15), np.uint8))
    
    shadow_prob = (V_local_max - V) / (V_local_max + 1e-8)
    
    # Combine with saturation info
    # ...
    return shadow_prob
```

**Strengths**: Fast, better than pure luminance  
**Weaknesses**: Still struggles with dark floor patterns

---

### Approach 3: Deep Learning Shadow Extraction

Use a neural network trained specifically to detect and extract shadows (e.g., BDRAR, GhostFreeShadow).

**Architecture**: Typically an encoder-decoder network trained on datasets like ISTD or SRD (Shadow Region Dataset).

**Strengths**:
- Can distinguish between a dark pattern (texture) and a true shadow
- Best quality output

**Weaknesses**:
- Requires running another heavy model (~100-300ms)
- Adds complexity to the AI pipeline

---

### Approach 4: Color Space Decorrelation (Illumination Invariant)

Project the RGB image into an illumination-invariant color space (e.g., intrinsic image decomposition or 1D shadow-free image).

```python
def get_illumination_invariant(image: np.ndarray) -> np.ndarray:
    """Compute 1D illumination invariant image."""
    # Assuming standard camera response
    # log(R) - log(G), log(B) - log(G) projection
    # Find angle alpha that minimizes variance (entropy)
    # ... complex calibration required per camera
```

**Weaknesses**: Too fragile for wild images (unknown camera parameters).

---

### Approach 5: Guided Filter / Edge-Preserving Smoothing

Use the original image as a guide to smooth out texture while preserving illumination gradients (shadows).

```python
def extract_shading_guided(image: np.ndarray, floor_mask: np.ndarray) -> np.ndarray:
    """Use guided filter to separate texture from shading."""
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    
    # 1. Smooth aggressively to remove texture (albedo)
    # Guided filter preserves strong edges (shadow boundaries) while blurring texture
    smoothed = cv2.ximgproc.guidedFilter(
        guide=gray, 
        src=gray, 
        radius=15, 
        eps=0.01
    )
    
    # 2. Extract shading ratio
    mean_val = np.mean(smoothed[floor_mask > 0])
    shading = smoothed / (mean_val + 1e-5)
    
    # Shading < 1.0 indicates shadow
    shadow_opacity = np.clip(1.0 - shading, 0.0, 1.0)
    return shadow_opacity
```

**Strengths**:
- Removes fine floor texture (like wood grain) from the shadow mask
- Fast enough for CPU (~30ms)
- Preserves sharp shadow edges

---

## Comparison Table

| Approach | Speed | Quality | Handles Patterns | WebGL port |
|----------|-------|---------|------------------|------------|
| **Luminance Ratio** | 5ms | ⭐⭐⭐ | ❌ | ✅ Easy |
| HSV Analysis | 10ms | ⭐⭐⭐ | ❌ | ✅ Medium |
| **Guided Filter** | 30ms | ⭐⭐⭐⭐ | ✅ (small) | ❌ Hard |
| Deep Learning | 200ms | ⭐⭐⭐⭐⭐ | ✅ | ❌ No |

---

## Two-Stage Recommended Architecture

Because WebGL shaders run per-pixel, complex spatial filters (like Guided Filter) are difficult to implement client-side at 60fps.

**Stage 1: Server-Side Processing (Python/OpenCV)**
Compute a high-quality `shadow_mask` once when the image is uploaded.

```python
# Server computes and returns this mask
shadow_mask = extract_shading_guided(room_image, floor_mask)
# Encode as single-channel PNG to send to client
```

**Stage 2: Client-Side Rendering (WebGL)**
Blend the pre-computed shadow mask over the tile texture in real-time.

```glsl
// WebGL Fragment Shader

uniform sampler2D u_tileTexture;
uniform sampler2D u_shadowMask;
uniform float u_shadowStrength; // Default ~0.8

// ... get tileColor from texture ...

// Read pre-computed shadow opacity (0.0 to 1.0)
float shadowAlpha = texture2D(u_shadowMask, v_texCoord).r;

// Apply shadow by darkening the tile color
vec3 finalColor = tileColor.rgb * (1.0 - (shadowAlpha * u_shadowStrength));

gl_FragColor = vec4(finalColor, 1.0);
```

### Advantages of Two-Stage:
1. Can use the best extraction algorithm (Guided Filter) in Python
2. Rendering is instant (60fps) because the mask is pre-computed
3. User gets a `u_shadowStrength` slider for fine-tuning
4. The mask can be heavily compressed (grayscale, low frequency)

---

## Handling Colored Shadows

True shadows are not perfectly black/gray; they often have an ambient color cast (e.g., blue from the sky).

**Advanced Blend (Phase 5)**:
```glsl
// Instead of just multiplying by (1-alpha), blend towards a shadow color
vec3 ambientShadowColor = vec3(0.1, 0.1, 0.15); // Slight blue tint
vec3 finalColor = mix(tileColor.rgb, ambientShadowColor, shadowAlpha * u_shadowStrength);
```

---

## ADR Created
- ADR-017: Use two-stage shadow processing (Guided filter server-side → WebGL alpha blend client-side)
