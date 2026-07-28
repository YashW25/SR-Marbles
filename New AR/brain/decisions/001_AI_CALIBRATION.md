# Architecture Decision Record: 001 - AI Validation and Calibration

## Context
During Phase 3.5, the AI Scene Understanding Engine was validated against a regression suite of dummy images to baseline its quality, performance, and tolerance to failures. Since the AI outputs directly influence the tile mapping, depth estimation, and 3D rendering phases, establishing stable, deterministic configuration profiles is essential to prevent unpredictable behaviors.

## Decision
We are freezing the following model configurations and parameters:

1. **Model Versions**:
   - Instance Segmentation: `yolo11n-seg.pt` (Ultralytics)
   - Semantic Segmentation: `nvidia/segformer-b0-finetuned-ade-512-512`
   - Scene Classification: `openai/clip-vit-base-patch32`

2. **Configuration Profiles (`app/core/ai_config.py`)**:
   - **Development Profile**: Relaxed validation to allow easy testing. `blur_threshold=10.0`, `confidence_threshold=0.2`.
   - **Staging Profile**: Medium constraints for functional tests. `blur_threshold=30.0`, `confidence_threshold=0.4`.
   - **Production Profile**: High confidence and strict constraints. `blur_threshold=50.0`, `confidence_threshold=0.5`.

3. **Error Fallbacks**:
   - Modules missing hardware accelerators (CUDA/GPUs) automatically fall back to CPU via PyTorch device bindings.
   - Faults during image pipeline execution (such as `IMAGE_TOO_BLURRY` or corrupted input bytes) will surface safely as `DomainException` preventing pipeline cascades.

## Consequences
- Testing new image features requires running in the Development profile if the images are low resolution or blurry dummy images.
- AI memory bloat is actively mitigated by explicit resource unloads (`self.manager.cleanup_all()`) between analysis executions.
