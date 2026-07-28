# FINAL_RECOMMENDATIONS.md — Research Phase 0.75 Conclusions
> **Brain / Research** | AI Tile Visualization Platform  
> Phase: 0.75 | Last Updated: 2026-07-03

---

## Executive Summary

After comprehensive research into scene segmentation, depth estimation, perspective rendering, and performance optimization, the architecture for Phase 4 (AI Enhancement Layer) is validated and ready for implementation.

The fundamental shift in architecture is moving from a **pure client-side 2D approach** to a **hybrid Server-AI + Client-WebGL pipeline**.

---

## Technical Recommendations

### 1. Segmentation (Mask Generation)
- **Primary**: SAM 2 (ViT-B)
- **Strategy**: Auto-generate masks, filter by area/position heuristics to identify floor and walls.
- **Alternative**: Grounded-SAM if heuristic filtering proves unreliable on real Indian interior photos.
- **Reference**: `SEGMENTATION_RESEARCH.md`

### 2. Depth & Perspective
- **Model**: Depth Anything V2 (Small)
- **Algorithm**: RANSAC plane fitting on floor depth values to extract surface normal, followed by OpenCV projective homography computation.
- **Why**: Much more robust than traditional line-based vanishing point detection, works on plain floors.
- **Reference**: `DEPTH_RESEARCH.md` & `PERSPECTIVE_RESEARCH.md`

### 3. Real-Time Rendering
- **Engine**: Custom WebGL GLSL Shader (replacing Konva.js Canvas 2D)
- **Why**: Canvas 2D cannot perform 8-DOF perspective transforms. Three.js is too large (600KB) and overkill. A custom shader guarantees 60fps performance and instant slider updates.
- **Reference**: `RENDERING_RESEARCH.md`

### 4. Lighting & Shadows (Realism)
- **Shadows**: Server-side Guided Filter (fast edge-preserving smoothing) to generate an alpha mask, blended client-side.
- **Lighting**: Multiplicative Illumination Transfer. Extract mean luminance from original floor, apply to tile in LAB color space, with blend strength based on tile finish (Polished vs Matte).
- **Reference**: `LIGHTING_RESEARCH.md` & `SHADOW_RESEARCH.md`

### 5. Backend Infrastructure
- **Framework**: Python + FastAPI
- **Host**: Modal.com (Serverless GPU) for cost-effective A10G/T4 access with minimal cold starts.
- **Optimization**: FP16 precision, ONNX runtime, client-side downsampling to 1024px.
- **Reference**: `PERFORMANCE_RESEARCH.md` & `TECHNOLOGY_COMPARISON.md`

### 6. Storage & State
- **Session ID**: SHA-256 hash of the uploaded image.
- **Cache**: Store AI outputs (masks, H matrix) in Supabase tied to the image hash.
- **Benefit**: Instantly load AI results if a user re-uploads the same image later.
- **Reference**: `STORAGE_RESEARCH.md`

---

## Implementation Roadmap (Phase 4 Sequence)

To minimize risk and deliver incremental value, Phase 4 should be executed in this order:

1. **Step 1: The Python AI Service (Isolated)**
   - Build FastAPI service locally
   - Implement Depth Anything V2 + OpenCV Homography
   - Validate on `dummy images/` folder

2. **Step 2: WebGL Migration (Client)**
   - Replace Konva.js with WebGL shader
   - Hardcode a homography matrix to verify perspective rendering works
   - Connect UI sliders to WebGL uniforms

3. **Step 3: Integration**
   - Connect frontend to Python AI service
   - Implement Supabase caching (image hash)

4. **Step 4: Realism Polish**
   - Add lighting adaptation
   - Add shadow mask compositing

---

## Identified Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| **AI Cold Starts** | User waits 15+ seconds for first visualization | Use Modal.com with `keep_warm=1` during Indian business hours. |
| **Glass Tables** | Tile renders over transparent glass surfaces | Add manual erase/polygon tools as a fallback; note as known limitation. |
| **WebGL Device Support** | Older mobile phones fail to render WebGL | Fall back to flat 2D Canvas rendering if WebGL context creation fails. |
| **Network Latency** | Uploading 12MB photos on 3G network fails | Downsample on client-side JS to max 1024x1024 before uploading to server. |

---

## Conclusion

The proposed architecture is technically sound, cost-effective, and capable of producing highly realistic, perspective-correct interior visualisations. The research phase validates that open-source models (SAM 2, Depth Anything V2) are now capable enough to replace proprietary commercial solutions.

**Phase 0.75 is complete. The system is cleared for Phase 1 (Production Backend) implementation.**
