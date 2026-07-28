import cv2
import numpy as np

# Mock SAM 2 implementation for Proof of Concept purposes
# In production, this would import from segment_anything

def mock_sam_generate(image: np.ndarray) -> list:
    """
    Simulates SAM 2 automatic mask generation.
    Returns a list of dictionaries with mock masks.
    """
    h, w = image.shape[:2]
    
    # Create a mock floor mask (lower half of image)
    floor_mask = np.zeros((h, w), dtype=np.uint8)
    # Draw a trapezoid simulating perspective floor
    pts = np.array([
        [int(w*0.1), h], 
        [int(w*0.9), h], 
        [int(w*0.7), int(h*0.6)], 
        [int(w*0.3), int(h*0.6)]
    ], np.int32)
    pts = pts.reshape((-1, 1, 2))
    cv2.fillPoly(floor_mask, [pts], 1)
    
    # Create a mock wall mask (upper half of image)
    wall_mask = np.zeros((h, w), dtype=np.uint8)
    wall_pts = np.array([
        [0, 0], [w, 0], [w, int(h*0.5)], [0, int(h*0.5)]
    ], np.int32)
    cv2.fillPoly(wall_mask, [wall_pts.reshape((-1, 1, 2))], 1)
    
    return [
        {"segmentation": floor_mask, "area": np.sum(floor_mask), "predicted_iou": 0.95},
        {"segmentation": wall_mask, "area": np.sum(wall_mask), "predicted_iou": 0.88}
    ]

def filter_masks(masks: list, image_shape: tuple) -> dict:
    """
    Applies heuristics to identify the floor and wall from SAM masks.
    """
    h, w = image_shape[:2]
    total_area = h * w
    
    floor_mask = None
    wall_mask = None
    
    for mask_dict in masks:
        mask = mask_dict["segmentation"]
        area_ratio = mask_dict["area"] / total_area
        
        # Ignore tiny masks
        if area_ratio < 0.05:
            continue
            
        # Get centroid
        M = cv2.moments(mask)
        if M["m00"] != 0:
            cY = int(M["m01"] / M["m00"])
            
            # Floor heuristic: lower half of image
            if cY > h * 0.5:
                if floor_mask is None or mask_dict["area"] > np.sum(floor_mask):
                    floor_mask = mask
            # Wall heuristic: upper half of image
            else:
                if wall_mask is None or mask_dict["area"] > np.sum(wall_mask):
                    wall_mask = mask

    return {"floor": floor_mask, "wall": wall_mask}

def test_segmentation():
    """Run the proof of concept."""
    print("--- Running Segmentation POC ---")
    
    # Create dummy image
    image = np.zeros((600, 800, 3), dtype=np.uint8)
    
    print("1. Generating SAM 2 masks...")
    all_masks = mock_sam_generate(image)
    print(f"   Found {len(all_masks)} candidate masks.")
    
    print("2. Applying spatial heuristics to identify surfaces...")
    surfaces = filter_masks(all_masks, image.shape)
    
    if surfaces["floor"] is not None:
        floor_area = np.sum(surfaces["floor"]) / (image.shape[0] * image.shape[1])
        print(f"   [SUCCESS] Floor detected. Covers {floor_area*100:.1f}% of image.")
    else:
        print("   [FAIL] No floor detected.")
        
    if surfaces["wall"] is not None:
        wall_area = np.sum(surfaces["wall"]) / (image.shape[0] * image.shape[1])
        print(f"   [SUCCESS] Wall detected. Covers {wall_area*100:.1f}% of image.")
    else:
        print("   [FAIL] No wall detected.")

if __name__ == "__main__":
    test_segmentation()
