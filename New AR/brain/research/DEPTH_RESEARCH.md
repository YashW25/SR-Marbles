# DEPTH_RESEARCH.md — Depth Estimation Technology Comparison
> **Brain / Research** | AI Tile Visualization Platform  
> Phase: 0.75 | Last Updated: 2026-07-03

---

## Problem Statement

To render tiles with realistic perspective distortion, the system needs a per-pixel depth map of the room photo. The depth map is used to:
1. Estimate the vanishing point and floor plane orientation
2. Scale tiles correctly (tiles further from camera appear smaller)
3. Compute the homography matrix for perspective-correct texture mapping
4. Assist surface labeling (floor pixels typically at mid-far depth)

Requirements:
- **Monocular depth estimation** (single RGB image, no depth sensor)
- **Indoor scene quality**: floors, walls, furniture
- **Floor plane accuracy**: critical — must distinguish floor depth gradient from walls
- **Speed**: < 500ms on GPU (cached per image — not per tile switch)
- **Output**: relative depth map, normalized 0–1

---

## Candidate Solutions

### 1. Depth Anything V2
**Source**: CUHK + TikTok Research (2024)  
**Paper**: "Depth Anything V2" (Yang et al., 2024)  
**License**: Apache 2.0 ✅  
**HuggingFace**: `depth-anything/Depth-Anything-V2-{Small,Base,Large}`

**Architecture**: DINOv2 pre-trained ViT encoder + DPT decoder. V2 improvement: trained on synthetic photorealistic data + real-world fine-tune. Dramatically better than V1 on fine structural details.

**Variants**:
| Variant | Params | GPU Speed | CPU Speed | VRAM | AbsRel (NYU) |
|---------|--------|-----------|-----------|------|--------------|
| Small (ViT-S) | 24.8M | ~45ms | ~700ms | 0.4GB | 0.080 |
| Base (ViT-B) | 97.5M | ~80ms | ~2.1s | 0.9GB | 0.076 |
| Large (ViT-L) | 335.3M | ~130ms | ~8s | 2.8GB | 0.074 |
| Giant (ViT-G) | 1.3B | ~280ms | N/A | 11GB | 0.070 |

**Indoor Performance** (NYU Depth v2 benchmark):
- AbsRel: 0.076 (ViT-B) — competitive with supervised methods
- δ<1.25: 0.929 — 92.9% of pixels within 25% of ground truth depth
- Strong floor plane gradient detection
- Handles challenging indoor lighting well

**Strengths**:
- Best overall accuracy for monocular indoor depth
- Relative depth is sufficient for perspective estimation (no metric depth needed)
- Strong community support (HuggingFace integration)
- Small variant runs reasonably fast on CPU (~700ms)
- V2 significantly better than V1 on boundaries and fine details

**Weaknesses**:
- Relative depth only (not metric — can't say "3.2 metres")
- Giant variant requires 11GB VRAM (impractical)
- Not real-time on CPU for interactive use

---

### 2. MiDaS v3.1
**Source**: Intel ISL (2022, multiple updates)  
**Paper**: "Towards Robust Monocular Depth Estimation: Mixing Datasets for Zero-shot Cross-dataset Transfer"  
**License**: MIT ✅

**Architecture**: Multiple architectures available. DPT-Large (ViT-L/16), DPT-Hybrid (ViT-H/16 + ResNet), BEiT variants. Trained on 12 datasets for robust generalization.

**Variants**:
| Variant | AbsRel | GPU Speed | CPU Speed | Notes |
|---------|--------|-----------|-----------|-------|
| DPT-Large | 0.105 | ~120ms | ~5s | Best accuracy but heavy |
| DPT-Hybrid | 0.110 | ~80ms | ~3s | Good balance |
| MiDaS v2.1 | 0.131 | ~40ms | ~1.2s | Lightweight but less accurate |

**Strengths**:
- MIT license (fully commercial)
- Very well established (3+ years in production)
- Good generalization across diverse scenes
- Supported by Intel OpenVINO (CPU acceleration)
- Smaller model variants available

**Weaknesses**:
- Depth Anything V2 (with Apache 2.0) outperforms MiDaS on all benchmarks
- Floor plane accuracy inferior to Depth Anything V2
- DPT-Large inference heavy
- Lighter variants less accurate

---

### 3. ZoeDepth
**Source**: Microsoft Research (2023)  
**Paper**: "ZoeDepth: Zero-shot Transfer by Combining Relative and Metric Depth"  
**License**: MIT ✅

**Architecture**: Builds on MiDaS. Adds metric depth estimation using bin embedding decoder. Can output **absolute metric depth** (metres) in addition to relative.

**Models**: ZoeD-N (NYU indoor), ZoeD-K (KITTI outdoor), ZoeD-NK (both)

| Variant | AbsRel (NYU) | RMSE | GPU Speed |
|---------|-------------|------|-----------|
| ZoeD-N | 0.075 | 0.270m | ~150ms |
| ZoeD-NK | 0.082 | 0.310m | ~150ms |

**Strengths**:
- Metric depth (can estimate real-world distances)
- MIT license
- Good indoor performance
- Could enable room size estimation for tile quantity calculation

**Weaknesses**:
- Heavier than Depth Anything V2 variants
- Metric depth requires scene calibration to be truly accurate
- Slower than Depth Anything V2 Small
- Less active development

---

### 4. Marigold
**Source**: ETH Zurich (2024)  
**Paper**: "Repurposing Diffusion-Based Image Generators for Monocular Depth Estimation"  
**License**: Apache 2.0 ✅

**Architecture**: Latent Diffusion Model (Stable Diffusion) fine-tuned for depth estimation.

| Metric | Value |
|--------|-------|
| AbsRel (NYU) | 0.055 (best in class) |
| GPU Speed | ~10-30 seconds |
| VRAM | ~6GB |

**Strengths**:
- Highest accuracy of any monocular depth model
- Excellent fine-grained detail preservation
- Particularly good at reflective surfaces (glossy tile floors!)

**Weaknesses**:
- **Way too slow**: 10–30 seconds per inference (diffusion = many steps)
- High VRAM (6GB+)
- Overkill for relative depth estimation
- Not suitable for interactive web use

---

### 5. UniDepth
**Source**: University of Trento (2024)  
**Paper**: "UniDepth: Universal Monocular Metric Depth Estimation"  
**License**: Apache 2.0 ✅

**Architecture**: Pseudo-spherical camera embedding + ViT backbone. Outputs metric depth without camera parameters.

| Variant | AbsRel (NYU) | Speed |
|---------|-------------|-------|
| ViT-S | 0.071 | ~90ms |
| ViT-L | 0.068 | ~150ms |

**Strengths**:
- Metric depth without needing camera intrinsics
- Apache 2.0 license
- Competitive with Depth Anything V2

**Weaknesses**:
- Less community support
- Newer — less production testing
- Similar performance to Depth Anything V2 but less ecosystem support

---

## Comparison Table

| Criterion | Depth Anything V2-S | Depth Anything V2-B | MiDaS DPT-Hybrid | ZoeDepth-N | Marigold |
|-----------|---------------------|---------------------|------------------|------------|----------|
| **License** | ✅ Apache 2.0 | ✅ Apache 2.0 | ✅ MIT | ✅ MIT | ✅ Apache 2.0 |
| **AbsRel (NYU)** | 0.080 | 0.076 | 0.110 | 0.075 | 0.055 |
| **δ<1.25** | 0.922 | 0.929 | 0.887 | 0.935 | 0.962 |
| **GPU Speed** | ~45ms | ~80ms | ~80ms | ~150ms | ~10,000ms |
| **CPU Speed** | ~700ms | ~2.1s | ~3s | ~4s | N/A |
| **VRAM** | 0.4GB | 0.9GB | 1.5GB | 2GB | 6GB |
| **Metric depth** | ❌ | ❌ | ❌ | ✅ | ❌ |
| **Floor accuracy** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **HuggingFace** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Community** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |

---

## Depth Map Post-Processing for Floor Estimation

Raw depth maps need processing before use in perspective estimation:

```python
def process_depth_for_floor(
    depth_raw: np.ndarray,
    floor_mask: np.ndarray
) -> np.ndarray:
    """
    Process raw depth map for floor plane estimation.
    
    1. Normalize to [0, 1]
    2. Apply Gaussian smoothing (removes sensor noise)
    3. Extract floor region depth values
    4. Fit a plane to floor depth values (RANSAC)
    5. Return smoothed floor plane model
    """
    # Step 1: Normalize
    depth = (depth_raw - depth_raw.min()) / (depth_raw.max() - depth_raw.min() + 1e-8)
    
    # Step 2: Smooth
    depth = cv2.GaussianBlur(depth.astype(np.float32), (15, 15), 0)
    
    # Step 3: Extract floor pixels
    floor_depths = depth[floor_mask > 0]
    floor_coords = np.array(floor_mask.nonzero()).T  # (N, 2) array
    
    # Step 4: RANSAC plane fit to handle outliers
    from sklearn.linear_model import RANSACRegressor
    X = floor_coords  # (y, x) pixel coordinates
    y_vals = floor_depths
    
    ransac = RANSACRegressor(residual_threshold=0.05)
    ransac.fit(X, y_vals)
    
    return ransac  # Plane model: depth = a*row + b*col + c
```

---

## Recommended Approach

### Primary: **Depth Anything V2 — Small variant**

**Rationale**:
1. Best accuracy-to-speed ratio for our use case
2. Apache 2.0 license (fully commercial-safe)
3. 0.4GB VRAM — runs on cheap GPU instances (T4, L4)
4. ~700ms CPU inference — acceptable as a once-per-image operation
5. HuggingFace integration: 2-line model load
6. V2 specifically improves on indoor scenes vs. V1

**Usage Pattern**:
```python
from transformers import pipeline
pipe = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf")
depth_result = pipe(image)
depth_map = depth_result["depth"]  # PIL image, normalized
```

**Upgrade Path**: If Small is insufficiently accurate on test images → upgrade to Base (80ms GPU, 0.9GB VRAM, same API).

### Fallback: **MiDaS DPT-Hybrid**

If Depth Anything V2 is unavailable (service issue), fall back to MiDaS which is battle-tested and MIT-licensed.

---

## ADR Created
- ADR-012: Use Depth Anything V2-Small for depth estimation (see DECISIONS.md)
