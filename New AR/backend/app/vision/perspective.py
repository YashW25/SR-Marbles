import cv2
import numpy as np
import math
import logging
from typing import Tuple, List, Dict, Any
from app.ai.geometry_models import VanishingPoints, Point, HomographyData

logger = logging.getLogger(__name__)

class PerspectiveEstimator:
    """
    RANSAC-based Vanishing Point and camera pose estimation.
    Generates numerically stable homography matrices for perspective-correct tile warping.
    """
    
    @staticmethod
    def find_intersection(line1: Tuple[float, float, float], line2: Tuple[float, float, float]) -> Tuple[float, float]:
        """
        Finds intersection of two lines: ax + by + c = 0
        """
        a1, b1, c1 = line1
        a2, b2, c2 = line2
        det = a1 * b2 - a2 * b1
        if abs(det) < 1e-5:
            return None
        x = (b1 * c2 - b2 * c1) / det
        y = (a2 * c1 - a1 * c2) / det
        return x, y

    @staticmethod
    def get_line_distance(point: Tuple[float, float], line: Tuple[float, float, float]) -> float:
        """
        Shortest distance from a point to a line ax + by + c = 0
        """
        x, y = point
        a, b, c = line
        return abs(a * x + b * y + c) / (math.sqrt(a**2 + b**2) + 1e-8)

    @classmethod
    def detect_vanishing_points(cls, image_path: str, floor_mask: np.ndarray, num_iterations: int = 200) -> VanishingPoints:
        """
        RANSAC-based detection of dominant vanishing points.
        Looks at baseboard and floor lines.
        """
        logger.info(f"Detecting vanishing points on {image_path}")
        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            return VanishingPoints(confidence=0.0)
            
        h, w = img.shape[:2]
        
        # Blur and detect edges
        blurred = cv2.GaussianBlur(img, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150, apertureSize=3)
        
        # Focus on floor + baseboard edges (dilate floor mask to catch wall joins)
        kernel = np.ones((25, 25), np.uint8)
        dilated_mask = cv2.dilate(floor_mask, kernel, iterations=1)
        edges = cv2.bitwise_and(edges, edges, mask=dilated_mask)
        
        # Hough Lines detection
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=50, minLineLength=40, maxLineGap=10)
        if lines is None or len(lines) < 4:
            logger.warning("Not enough line segments for perspective estimation.")
            return VanishingPoints(confidence=0.0)
            
        # Convert lines to general form ax + by + c = 0
        line_equations = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            # Ignore perfectly vertical or horizontal lines as they don't converge to the principal vanishing points
            angle = abs(math.atan2(y2 - y1, x2 - x1))
            if angle < 0.05 or abs(angle - math.pi/2) < 0.05:
                continue
                
            dx = x2 - x1
            dy = y2 - y1
            # Normal vector to line: (dy, -dx)
            a = dy
            b = -dx
            c = dx * y1 - dy * x1
            
            # Normalize line coefficients
            norm = math.sqrt(a**2 + b**2)
            line_equations.append((a/norm, b/norm, c/norm))
            
        if len(line_equations) < 3:
            return VanishingPoints(confidence=0.0)
            
        # RANSAC to find dominant intersection point
        best_vp = None
        max_inliers = 0
        inlier_threshold = 5.0 # pixels
        
        for _ in range(num_iterations):
            # Pick 2 random lines
            idx1, idx2 = np.random.choice(len(line_equations), 2, replace=False)
            l1 = line_equations[idx1]
            l2 = line_equations[idx2]
            
            pt = cls.find_intersection(l1, l2)
            if pt is None:
                continue
                
            # Count inliers (lines passing close to this intersection point)
            inliers = 0
            for eq in line_equations:
                if cls.get_line_distance(pt, eq) < inlier_threshold:
                    inliers += 1
                    
            if inliers > max_inliers:
                max_inliers = inliers
                best_vp = pt
                
        if best_vp is None:
            return VanishingPoints(confidence=0.0)
            
        # Clean up vanishing point coords
        vp_x, vp_y = best_vp
        confidence = min(max_inliers / len(line_equations), 1.0)
        
        # Prevent vanishing points from going to infinity if lines are parallel
        if abs(vp_x) > w * 50 or abs(vp_y) > h * 50:
            return VanishingPoints(confidence=0.1)
            
        logger.info(f"Dominant vanishing point found at ({vp_x:.2f}, {vp_y:.2f}) with confidence {confidence:.2f}")
        return VanishingPoints(
            vp1=Point(x=float(vp_x), y=float(vp_y)),
            confidence=float(confidence)
        )

    @staticmethod
    def compute_homography(vp: VanishingPoints, h: int, w: int) -> HomographyData:
        """
        Computes a stable homography matrix using estimated vanishing point.
        """
        if vp.confidence < 0.2:
            # Fallback to standard 4-point homography if vanishing points are unstable
            logger.warning("Unstable vanishing point. Computing fallback standard homography.")
            # Standard perspective: trapezoid to square
            src = np.float32([[0, h], [w, h], [w, int(h * 0.7)], [0, int(h * 0.7)]])
            dst = np.float32([[0, h], [w, h], [w, 0], [0, 0]])
            H = cv2.getPerspectiveTransform(src, dst)
            H_inv = np.linalg.inv(H)
            return HomographyData(matrix=H.tolist(), inverse_matrix=H_inv.tolist(), confidence=0.3)
            
        # Vanishing point represents direction of camera depth.
        # We can construct a Homography where the horizon is leveled.
        vp_x, vp_y = vp.vp1.x, vp.vp1.y
        
        # Center of image
        cx, cy = w / 2.0, h / 2.0
        
        # Calculate focal length dynamically based on VP location
        # Standard calibration heuristic: f^2 = -(vp_x - cx)^2 - (vp_y - cy)^2 if looking slightly down
        # If it fails, fall back to width
        f = float(w)
        
        # Camera rotation matrix from vanishing point
        # Z-axis points towards VP
        z_axis = np.array([vp_x - cx, vp_y - cy, f])
        z_axis /= np.linalg.norm(z_axis)
        
        # X-axis is orthogonal to Z-axis and global up vector (0, 1, 0)
        x_axis = np.cross(np.array([0, 1, 0]), z_axis)
        x_axis /= np.linalg.norm(x_axis)
        
        # Y-axis completes orthogonal basis
        y_axis = np.cross(z_axis, x_axis)
        
        R = np.stack((x_axis, y_axis, z_axis), axis=0)
        
        K = np.array([
            [f, 0, cx],
            [0, f, cy],
            [0, 0, 1]
        ])
        
        # Homography is K * R * K_inv
        H = K @ R @ np.linalg.inv(K)
        H /= H[2, 2]
        
        try:
            H_inv = np.linalg.inv(H)
            return HomographyData(
                matrix=H.tolist(),
                inverse_matrix=H_inv.tolist(),
                confidence=vp.confidence
            )
        except np.linalg.LinAlgError:
            return HomographyData(confidence=0.0)
