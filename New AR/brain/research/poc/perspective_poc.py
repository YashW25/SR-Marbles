import cv2
import numpy as np

def generate_mock_depth_map(shape):
    """Generate a dummy depth map simulating a flat floor."""
    h, w = shape[:2]
    # Simulate floor depth increasing from bottom to top
    y_coords = np.linspace(0, 1, h).reshape(-1, 1)
    depth = np.repeat(y_coords, w, axis=1)
    # Add some noise
    depth += np.random.normal(0, 0.02, (h, w))
    return np.clip(depth, 0, 1).astype(np.float32)

def extract_perspective_from_depth(depth_map, floor_mask, img_shape):
    """
    Simulates computing a homography from depth + mask using RANSAC.
    """
    from sklearn.linear_model import RANSACRegressor
    
    h, w = img_shape[:2]
    
    # 1. Extract floor pixels
    ys, xs = np.where(floor_mask > 0)
    if len(ys) < 100:
        return None
        
    depths = depth_map[ys, xs]
    
    # 2. Fit plane (Depth = a*x + b*y + c)
    coords = np.column_stack([xs/w, ys/h])
    ransac = RANSACRegressor(residual_threshold=0.05)
    ransac.fit(coords, depths)
    
    print(f"   Plane equation: z = {ransac.estimator_.coef_[0]:.3f}x + {ransac.estimator_.coef_[1]:.3f}y + {ransac.estimator_.intercept_:.3f}")
    print(f"   RANSAC Inliers: {ransac.inlier_mask_.mean()*100:.1f}%")
    
    # 3. Simulate getting Homography (using predefined corners for POC)
    src_pts = np.float32([[0,0], [1,0], [1,1], [0,1]])
    dst_pts = np.float32([
        [0.2*w, 0.8*h], [0.8*w, 0.8*h], 
        [0.6*w, 0.4*h], [0.4*w, 0.4*h]
    ])
    
    H, _ = cv2.findHomography(src_pts, dst_pts)
    return H

def test_perspective():
    """Run perspective POC."""
    print("--- Running Perspective Estimation POC ---")
    
    img_shape = (600, 800, 3)
    
    print("1. Generating simulated depth map...")
    depth_map = generate_mock_depth_map(img_shape)
    
    print("2. Generating simulated floor mask...")
    floor_mask = np.zeros(img_shape[:2], dtype=np.uint8)
    floor_mask[300:, 200:600] = 1
    
    print("3. Estimating perspective Homography...")
    H = extract_perspective_from_depth(depth_map, floor_mask, img_shape)
    
    if H is not None:
        print("   [SUCCESS] Homography matrix computed:")
        print(np.round(H, 3))
    else:
        print("   [FAIL] Could not compute homography.")

if __name__ == "__main__":
    test_perspective()
