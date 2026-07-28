# PERFORMANCE_RESEARCH.md — Performance Optimization Strategy
> **Brain / Research** | AI Tile Visualization Platform  
> Phase: 0.75 | Last Updated: 2026-07-03

---

## Problem Statement

The AI Tile Visualizer combines heavy machine learning inference (Segmentation, Depth Estimation) with real-time graphics rendering (WebGL). These are computationally intensive tasks. If executed poorly, the application will feel sluggish, crash on mobile devices, or incur massive cloud compute costs.

We must optimize:
1. **AI Inference Latency**: Time from image upload to first visualization
2. **Rendering Frame Rate**: Smoothness of sliders (scale/rotation)
3. **Memory Footprint**: Preventing browser crashes on mobile
4. **Cloud Compute Costs**: Maximizing GPU utilization

---

## 1. AI Inference Optimization (Server-Side)

The Python AI worker runs SAM 2, Depth Anything V2, and OpenCV routines.

### Candidate Optimization Techniques

**A. Model Quantization (INT8 / FP16)**
Run models in lower precision rather than standard FP32.
- **FP16 (Half Precision)**: Practically zero accuracy loss, 2x faster, 50% less VRAM.
- **INT8**: 4x faster, but may cause unacceptable depth map banding or mask artifacts.
- **Recommendation**: Use FP16 for all PyTorch models.

**B. ONNX Runtime / TensorRT**
Export PyTorch models to optimized execution engines.
- **TensorRT**: Nvidia's proprietary optimizer. Offers 2-3x speedup over PyTorch, but requires compiling the model specifically for the exact GPU hardware it runs on.
- **ONNX Runtime**: Cross-platform, ~1.5x speedup, easier to deploy.
- **Recommendation**: Export Depth Anything V2 and SAM 2 to ONNX format for production.

**C. Image Downsampling Before Inference**
AI models operate on fixed resolutions internally (e.g., Depth Anything resizes to 518x518). Sending a 12-megapixel (4000x3000) image to the server wastes bandwidth and CPU preprocessing time.
- **Recommendation**: Client resizes image to max 1024x1024 before uploading. The homography matrix computed at 1024px can be easily scaled back to the original resolution for high-res export later.

### Inference Pipeline Timings (Estimated, T4 GPU)

| Step | Unoptimized | Optimized (FP16 + ONNX) |
|------|-------------|--------------------------|
| Network Upload (1024px) | 300ms | 300ms |
| YOLOv11s (Surface Detect) | 40ms | 15ms |
| SAM 2 (ViT-B) | 250ms | 110ms |
| Depth Anything V2 (Small) | 180ms | 65ms |
| OpenCV RANSAC + Homography | 50ms | 30ms (Numba JIT) |
| Guided Filter (Shadows) | 80ms | 30ms |
| Total Server Time | **~900ms** | **~250ms** |

**Conclusion**: Proper optimization can bring the AI pipeline under 500ms, making it feel near-instant to the user.

---

## 2. Real-Time Rendering Optimization (Client-Side)

### The Canvas Bottleneck

As discovered in `RENDERING_RESEARCH.md`, rendering 400 individual tile images on an HTML5 `<canvas>` using 2D context causes massive frame drops.

### Candidate Solutions

**A. WebGL Shaders (Recommended)**
Push all rendering to the GPU. WebGL can process 1080p images at 60fps effortlessly.
- Send the tile texture, floor mask, and homography matrix to the GPU once.
- Sliders (scale, rotation) simply update uniform variables (0.1ms).

**B. OffscreenCanvas + Web Workers**
Move rendering off the main thread so the UI (sliders, buttons) doesn't freeze during render.
- **Weakness**: Transferring image bitmaps between the worker and main thread has overhead.
- **Recommendation**: Use this only if WebGL is unavailable on the device.

**C. Texture Atlas / Sprite Sheets**
Instead of loading 10 separate tile images, load one large image containing 10 tiles.
- **Recommendation**: Not applicable here, as we only render one tile type at a time across the floor.

---

## 3. Memory Optimization (Mobile Devices)

Mobile Safari (iOS) strictly limits canvas memory. If exceeded, the tab crashes silently.

**Memory calculation**:
- 1920x1080 image (RGBA) = 8.3 MB
- 1024x1024 tile texture (RGBA) = 4.2 MB
- WebGL Context buffers = ~30 MB

**Strategies to prevent crashes**:
1. **Object URL Cleanup**: When a user selects a new room image, explicitly call `URL.revokeObjectURL(oldImage)` to free memory immediately.
2. **Canvas Pooling**: Do not create a new `<canvas>` element for every operation. Reuse a single WebGL context.
3. **Texture Max Size**: Downsample extremely large tile textures (e.g., 4K) to 1024x1024 before loading into WebGL. A 1024px repeating texture is visually identical to 4K on a mobile screen.

---

## 4. Cloud Compute Strategy

GPU servers (AWS EC2 p3, Modal, Replicate) are expensive. They charge by the second.

**A. Serverless GPUs (Modal.com, Replicate)**
- **Pros**: Scales to 0. Pay only for exact milliseconds used.
- **Cons**: "Cold starts" — if the model isn't loaded in VRAM, the first user waits 15-30 seconds.

**B. Persistent VM (AWS EC2 / DigitalOcean)**
- **Pros**: Zero cold starts. Consistent latency.
- **Cons**: You pay 24/7. An A10G instance costs ~$1.00/hour (~$720/month) even when idle.

**C. Hybrid Strategy (Recommended)**
- Run a small, persistent CPU-only backend for simple tasks (OpenCV processing, routing).
- Use a Serverless GPU provider (like Modal) with a "keep-warm" concurrency of 1 for business hours.
- Cache all results aggressively in Supabase to avoid re-triggering the GPU.

---

## Summary of Optimization Directives

1. **Client-side Resize**: Always resize user photos to 1024x1024 before network transfer.
2. **FP16 Inference**: Configure PyTorch to use `torch.float16` for SAM 2 and Depth Anything.
3. **WebGL Rendering**: Deprecate Canvas 2D for tile rendering; use GLSL shaders.
4. **Aggressive Hashing**: Hash image content on the client; hit the CDN cache before invoking the AI pipeline.
5. **Memory Management**: Explicitly garbage-collect ObjectURLs in React `useEffect` cleanups.

## ADR Created
- ADR-021: Client-side downsampling to 1024px before AI processing
- ADR-022: FP16 precision for all PyTorch inference
