# MODULE_CONTRACTS.md — Backend Module Specifications
> **Brain / Contracts** | AI Tile Visualization Platform  
> Phase: 0.9 | Last Updated: 2026-07-03

---

## 1. Scene Analyzer Module (Python FastAPI)

**Purpose**: Orchestrates the AI vision pipeline to extract semantic understanding from a raw room image.

**Responsibilities**:
- Validate input image format and size.
- Execute YOLOv11s surface detection.
- Execute SAM 2 segmentation.
- Combine outputs into surface-specific binary masks.

**Inputs**:
- `image_tensor`: Normalized FP16 tensor (3, 1024, 1024).

**Outputs**:
- `dict`: `{"floor_mask": ndarray, "wall_mask": ndarray}`

**Performance Targets**:
- < 150ms total execution time (GPU).

**Failure Modes & Recovery**:
- *Failure*: Model out of memory. *Recovery*: Fallback to CPU execution (slow) and log fatal error.
- *Failure*: No floor detected. *Recovery*: Return empty mask, frontend falls back to manual polygon.

---

## 2. Perspective Engine Module (Python FastAPI)

**Purpose**: Computes the 3D floor plane orientation to allow perspective-correct tile rendering.

**Responsibilities**:
- Execute Depth Anything V2.
- Perform RANSAC plane fitting on floor region depth.
- Compute OpenCV Homography matrix.

**Inputs**:
- `image_tensor`: Normalized FP16 tensor.
- `floor_mask`: Binary ndarray from Scene Analyzer.

**Outputs**:
- `homography_matrix`: 3x3 float array.
- `confidence_score`: float (0.0 - 1.0).

**Performance Targets**:
- < 100ms total execution time.

---

## 3. Lighting & Composition Engine (Python FastAPI)

**Purpose**: Extracts lighting, shadows, and object boundaries to ensure realistic compositing.

**Responsibilities**:
- Calculate mean luminance and color temperature.
- Execute Guided Filter to feather floor boundaries.
- Extract shadow ratio mask.

**Inputs**:
- `image_array`: Original RGB numpy array.
- `floor_mask`: Binary ndarray.

**Outputs**:
- `soft_mask`: Base64 encoded single-channel PNG.
- `shadow_mask`: Base64 encoded single-channel PNG.
- `lighting_data`: dict (luminance, temp shift).

**Performance Targets**:
- < 50ms (CPU/OpenCV).

---

## 4. Render Engine (Next.js / WebGL)

**Purpose**: Renders the final composited image in the browser at 60fps.

**Responsibilities**:
- Initialize WebGL context and load tile textures.
- Apply inverse homography in fragment shader.
- Apply lighting multiplication and shadow blending.
- Expose uniform setters for React UI sliders (scale, rotation).

**Inputs**:
- `homography_matrix`
- `soft_mask_texture`
- `shadow_mask_texture`
- `tile_texture`
- User parameters (scale, rot, grout)

**Outputs**:
- Rendered pixels to HTML5 `<canvas>`.

**Failure Modes**:
- *Failure*: WebGL Context Lost. *Recovery*: Auto-reinitialize context and reload textures.
- *Failure*: WebGL unsupported. *Recovery*: Fallback to Canvas 2D manual mode.

---

## 5. Queue Manager (Next.js Background Worker)

**Purpose**: Guarantees delivery of WhatsApp messages via OpenWA.

**Responsibilities**:
- Poll `message_queue` table every 5 seconds.
- Execute HTTP requests to OpenWA API.
- Handle exponential backoff retries.

**Inputs**:
- Rows from `message_queue` where status = 'PENDING' or 'RETRYING'.

**Outputs**:
- Updates to `status` and `next_retry` columns.

**Performance Targets**:
- Processes up to 50 messages per batch.
