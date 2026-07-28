import cv2
import numpy as np

def simulate_guided_filter(image: np.ndarray, binary_mask: np.ndarray) -> np.ndarray:
    """
    Simulates a guided filter to create a soft alpha mask from a binary mask.
    This preserves object boundaries (like furniture legs).
    """
    # 1. Blur the binary mask to create a transition zone
    blurred_mask = cv2.GaussianBlur(binary_mask.astype(np.float32), (15, 15), 0)
    
    # 2. Simulate edge-alignment using image gradients
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150).astype(np.float32) / 255.0
    
    # 3. Suppress mask transitions where there are strong image edges
    # (This is a naive approximation of guided filter for POC purposes)
    soft_mask = np.clip(blurred_mask - (edges * 0.5), 0, 1)
    return soft_mask

def composite_layers(
    bg_image: np.ndarray, 
    tile_layer: np.ndarray, 
    soft_mask: np.ndarray,
    shadow_mask: np.ndarray
) -> np.ndarray:
    """
    Composites the layers together: Background + Tile (with shadow) masked by SoftMask.
    """
    # Expand masks to 3 channels for broadcasting
    alpha = soft_mask[:, :, np.newaxis]
    shadow = shadow_mask[:, :, np.newaxis]
    
    # 1. Apply shadow to tile (darken tile)
    shadowed_tile = tile_layer * (1.0 - (shadow * 0.7))  # 0.7 shadow strength
    
    # 2. Alpha composite
    bg_float = bg_image.astype(np.float32)
    composite = (bg_float * (1.0 - alpha)) + (shadowed_tile * alpha)
    
    return np.clip(composite, 0, 255).astype(np.uint8)

def test_compositing():
    """Run compositing POC."""
    print("--- Running Compositing & Object Preservation POC ---")
    
    h, w = 600, 800
    
    # Generate mock inputs
    bg_image = np.ones((h, w, 3), dtype=np.uint8) * 200  # Gray background
    tile_layer = np.zeros((h, w, 3), dtype=np.uint8)
    tile_layer[:] = [100, 150, 250]  # Blueish tile
    
    binary_mask = np.zeros((h, w), dtype=np.uint8)
    binary_mask[300:, :] = 1
    # Simulate a table leg blocking the floor
    binary_mask[350:500, 380:420] = 0
    
    shadow_mask = np.zeros((h, w), dtype=np.float32)
    # Simulate a shadow cast by the table leg
    shadow_mask[350:500, 420:460] = 0.8
    
    print("1. Softening binary floor mask (Object Preservation)...")
    soft_mask = simulate_guided_filter(bg_image, binary_mask)
    
    print("2. Compositing layers (BG + Shadowed Tile * Alpha)...")
    result = composite_layers(bg_image, tile_layer, soft_mask, shadow_mask)
    
    print("   [SUCCESS] Layers composited.")
    print(f"   Result shape: {result.shape}, dtype: {result.dtype}")

if __name__ == "__main__":
    test_compositing()
