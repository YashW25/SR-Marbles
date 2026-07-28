import torch
from transformers import AutoProcessor, AutoModelForZeroShotImageClassification
from PIL import Image
import logging

logger = logging.getLogger(__name__)

class Stage1Classification:
    def __init__(self, model_id="google/siglip-base-patch16-224"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading Stage1 Classification Model ({model_id}) on {self.device}...")
        self.processor = AutoProcessor.from_pretrained(model_id)
        self.model = AutoModelForZeroShotImageClassification.from_pretrained(model_id).to(self.device)
        self.candidate_labels = [
            "Living room",
            "Bedroom",
            "Kitchen",
            "Bathroom",
            "Office",
            "Hallway",
            "Outdoor"
        ]
        
    def classify_scene(self, image: Image.Image) -> dict:
        """Classifies the room type."""
        logger.info(f"Running Stage 1 Classification")
        
        inputs = self.processor(
            text=self.candidate_labels, 
            images=image, 
            padding="max_length", 
            return_tensors="pt"
        ).to(self.device)
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            
        logits = outputs.logits_per_image
        probs = torch.sigmoid(logits).squeeze().cpu().numpy()
        
        results = {}
        for label, prob in zip(self.candidate_labels, probs):
            results[label] = float(prob)
            
        best_label = max(results, key=results.get)
        
        return {
            "best_match": best_label,
            "confidence": results[best_label],
            "all_scores": results
        }
