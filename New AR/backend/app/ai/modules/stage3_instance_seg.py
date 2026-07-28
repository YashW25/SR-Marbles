import torch
import numpy as np
from PIL import Image
from ultralytics import YOLO
import logging

logger = logging.getLogger(__name__)

class Stage3InstanceSegmentation:
    def __init__(self, model_id="yolov8n-seg.pt"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading Stage 3 Instance Seg Model ({model_id}) on {self.device}...")
        # Ultralytics auto-downloads the model if not present locally
        self.model = YOLO(model_id)
        
    def segment_instances(self, image: Image.Image) -> dict:
        """Generates instance segmentation masks."""
        logger.info("Running Stage 3 Instance Segmentation")
        
        # YOLO natively handles PIL Images
        results = self.model(image, device=self.device, verbose=False)
        result = results[0]
        
        instances = []
        if result.masks is not None:
            masks = result.masks.data.cpu().numpy()
            boxes = result.boxes.xyxy.cpu().numpy()
            classes = result.boxes.cls.cpu().numpy()
            confidences = result.boxes.conf.cpu().numpy()
            
            # Original image dimensions
            orig_h, orig_w = result.orig_shape
            
            for i, mask in enumerate(masks):
                # YOLOv8 masks are resized to 160x160 or similar by default inside result.masks.data
                # We need to resize them back to original resolution if we want pixel-perfect alignment.
                # Ultralytics provides a helper, but doing it via cv2 is reliable.
                import cv2
                mask_resized = cv2.resize(mask, (orig_w, orig_h), interpolation=cv2.INTER_LINEAR)
                binary_mask = (mask_resized > 0.5).astype(np.uint8) * 255
                
                class_id = int(classes[i])
                class_name = self.model.names[class_id]
                
                instances.append({
                    "instance_id": i,
                    "class_name": class_name,
                    "class_id": class_id,
                    "confidence": float(confidences[i]),
                    "bbox": boxes[i].tolist(), # [x1, y1, x2, y2]
                    "mask": binary_mask
                })
                
        return {
            "instances": instances,
            "count": len(instances)
        }
