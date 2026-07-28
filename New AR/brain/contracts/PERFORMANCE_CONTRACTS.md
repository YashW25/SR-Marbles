# PERFORMANCE_CONTRACTS.md — Measurable Performance Targets
> **Brain / Contracts** | AI Tile Visualization Platform  
> Phase: 0.9 | Last Updated: 2026-07-03

---

## 1. Network & Infrastructure Targets

| Metric | Target | Hard Limit | Notes |
|--------|--------|------------|-------|
| Client Image Downsample | < 200ms | 500ms | Canvas API |
| Image Upload to Supabase | < 2s | 5s | Depends on user connection |
| FastAPI Cold Start | < 5s | 15s | Modal.com GPU container |
| End-to-End AI Pipeline | < 3s | 10s | Excluding upload/download |
| API Enquiry Route | < 300ms | 2s | Netlify function to Supabase |

---

## 2. AI Inference Targets (GPU)

Measured on T4 or A10G GPU using FP16 ONNX Runtime.

| Module | Target | Hard Limit |
|--------|--------|------------|
| YOLOv11s Detection | < 15ms | 30ms |
| SAM 2 Segmentation | < 65ms | 120ms |
| Depth Anything V2 | < 50ms | 100ms |
| OpenCV Homography (CPU) | < 5ms | 20ms |
| Guided Filter (CPU) | < 30ms | 100ms |

---

## 3. Client-Side Rendering Targets (WebGL)

| Metric | Target | Hard Limit | Notes |
|--------|--------|------------|-------|
| WebGL Context Init | < 50ms | 100ms | Once per session |
| Texture Upload to GPU | < 30ms | 100ms | 1024x1024 texture |
| Tile Switching Latency | < 100ms | 300ms | User clicks a new tile |
| Render Framerate | 60 FPS | 30 FPS | Continuous dragging/zooming |
| Peak Memory Usage | < 150MB | 300MB | Prevents iOS Safari crash |

---

## 4. Hardware Constraints

- **Backend GPU**: Minimum 16GB VRAM (required for concurrent SAM 2 and Depth Anything V2 in memory).
- **Backend Memory**: 8GB RAM minimum.
- **Client Mobile**: Must run at 30+ FPS on a 2020 mid-range Android (e.g., Snapdragon 732G).
