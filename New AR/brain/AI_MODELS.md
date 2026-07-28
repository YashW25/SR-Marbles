# AI_MODELS.md — AI Models Registry
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## Status Overview

| Model | Purpose | Status | Phase |
|-------|---------|--------|-------|
| None (current) | 2D manual pipeline only | ✅ Archived | Phase 1 |
| YOLO11n-seg | Object/Furniture segmentation | ✅ Active | Phase 3 |
| Segformer (B0) | Floor/Wall/Ceiling segmentation | ✅ Active | Phase 3 |
| CLIP ViT-B/32 | Zero-shot scene classification | ✅ Active | Phase 3 |
| Depth Anything V2 | Monocular depth estimation | ⬜ Planned | Phase 4 |
| Guided Filter | Shadow mask extraction | ⬜ Planned | Phase 4 |

---

## Currently Active: Phase 3 Scene Understanding

The Phase 3 implementation introduces active AI Models orchestrated by a ModelManager.
- **YoloModule**: YOLO11n-seg for precise object masks (e.g. furniture detection).
- **SegformerModule**: Segformer (ADE20K finetuned) for structural boundaries (floors, walls, ceilings, doors).
- **ClassificationModule**: CLIP for zero-shot text-prompt scene classification.

The Python `extractor/` pipeline uses OCR but this is a content processing tool, not a realtime AI model.

---

## Python Extractor — OCR Engine (Content Pipeline)

### ocr_engine.py
| Field | Detail |
|-------|--------|
| Purpose | Extract text from PDF catalog pages (tile names, codes, sizes, finishes) |
| Library | EasyOCR or Tesseract (configured in extractor) |
| Input | Page image (PNG at 300 DPI) |
| Output | Extracted text strings |
| Hardware | CPU only (no GPU required) |
| Status | ✅ Built and functional |
| Usage | Offline pipeline only — not called at runtime |

---

## Planned: Phase 4 AI Models

---

### Model 1: Segment Anything Model (SAM 2)

| Field | Detail |
|-------|--------|
| **Name** | Segment Anything Model 2 (SAM 2) |
| **Version** | SAM 2 ViT-B (Meta AI, 2024) |
| **Purpose** | Automatically detect and segment floor and wall surfaces from room photos |
| **Inputs** | RGB image (any resolution); optional click/box prompts |
| **Outputs** | Binary segmentation masks per surface region |
| **Accuracy** | State-of-the-art on SA-1B benchmark |
| **Performance** | ~110ms per image on GPU (optimized FP16 ONNX) |
| **Hardware** | NVIDIA GPU (A10G or T4) recommended |
| **Size** | ViT-B: 375MB |
| **Inference** | Python (PyTorch/ONNX) via FastAPI server |
| **Fallback** | Grounded-SAM or Manual polygon drawing |
| **License** | Apache 2.0 |
| **Source** | https://github.com/facebookresearch/segment-anything-2 |

**Integration Plan**:
1. User uploads image (downsampled to 1024px client-side)
2. Image sent to FastAPI backend
3. YOLOv11s + SAM 2 pipeline extracts floor/wall masks
4. Return JSON to frontend
5. Store masks in Supabase ai_cache bucket

---

### Model 2: Depth Anything V2

| Field | Detail |
|-------|--------|
| **Name** | Depth Anything V2 |
| **Version** | V2 (2024) |
| **Purpose** | Estimate monocular depth map of room from single photo |
| **Inputs** | RGB image |
| **Outputs** | Per-pixel depth values (normalized 0–1, or metric in meters) |
| **Accuracy** | Best in class for indoor scenes |
| **Performance** | ~65ms per image on GPU (FP16 ONNX) |
| **Hardware** | GPU recommended |
| **Size** | Small: 100MB |
| **Inference** | Python (PyTorch/ONNX) |
| **License** | Apache 2.0 |
| **Source** | https://github.com/DepthAnything/Depth-Anything-V2 |

**Usage**: Compute perspective correction matrix for tile mapping. Tiles near a far wall must appear smaller; tiles on a near floor must appear larger.

---

### Model 3: YOLOv11 Room Detector

| Field | Detail |
|-------|--------|
| **Name** | YOLOv11 |
| **Version** | YOLOv11s (small) |
| **Purpose** | Detect room type and surfaces from photo |
| **Inputs** | RGB image |
| **Outputs** | Bounding boxes + class labels (floor, wall, furniture, person) |
| **Performance** | < 15ms per image on GPU |
| **Hardware** | GPU |
| **Fine-tuning** | May need fine-tuning on Indian interior room dataset |
| **License** | AGPL-3.0 (Ultralytics) |

**Usage**: Automatically suggest which area to tile (floor vs wall). Help with scene type routing.

---

### Model 4: Lighting & Shadow (Heuristic / CV)

| Field | Detail |
|-------|--------|
| **Name** | Multiplicative Illumination + Guided Filter |
| **Purpose** | Extract room lighting conditions and shadow masks |
| **Inputs** | RGB image, Floor Mask |
| **Outputs** | Alpha shadow mask, Lighting blend factors |
| **Usage** | Multiply tile texture by light factor + blend shadows |
| **Status** | Research complete (Phase 0.75) |

---

## AI Infrastructure Plan (Phase 4)

```
Next.js App
     │
     │ POST /api/ai/segment   (image → masks)
     │ POST /api/ai/depth     (image → depth map)
     │
     ▼
FastAPI Microservice (Python)
     │
     ├── SAM inference
     ├── Depth Anything inference
     └── Lighting decomposition
     │
     ▼
GPU Server (AWS EC2 G4dn / Modal.com / Replicate.com)
```

**Deployment Options Considered**:
- **Replicate.com** — Easiest; pay-per-inference; no infrastructure management
- **Modal.com** — Serverless GPU functions; Python-native; cold start acceptable
- **AWS Lambda + EFS** — More control; requires model loading optimization
- **Self-hosted** — Full control but requires GPU server management

**Decision**: Modal.com (ADR-012) using FastAPI and FP16/ONNX optimization.

---

## AI Performance Targets (Phase 4)

| Operation | Target Latency | Priority |
|-----------|---------------|----------|
| Auto-segmentation (SAM) | < 3 seconds | High |
| Depth estimation | < 1 second | Medium |
| Tile switch (after setup) | < 500ms | Critical |
| Total pipeline (cold start) | < 8 seconds | High |
