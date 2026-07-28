import os
import cv2
import time
import math
import numpy as np
import logging
from typing import Dict, Any, Tuple, List

from app.models.scene import Scene
from app.services.storage import resolve_local_path
from app.ai.geometry_models import (
    GeometryPackage, PlaneEquation, CameraPose, 
    VanishingPoints, Point, HomographyData, TilePolygon, ScaleEstimation, DepthData
)
from app.vision.perspective import PerspectiveEstimator

logger = logging.getLogger(__name__)

class GeometryEngine:
    """
    Computes mathematical 3D structures from 2D images and AI outputs.
    - Floor Plane Estimation (RANSAC)
    - Camera Pose Estimation
    - Vanishing Point Detection
    - Homography (Bird's Eye View)
    - Scale Estimation
    """
    def __init__(self):
        pass

    def estimate_floor_plane(self, depth_map: np.ndarray, floor_mask: np.ndarray, focal_length: float = 1000.0) -> PlaneEquation:
        """
        Estimates the 3D plane of the floor using RANSAC on unprojected depth points.
        """
        # Ensure mask and depth map are same size
        h, w = depth_map.shape
        if floor_mask.shape != (h, w):
            floor_mask = cv2.resize(floor_mask, (w, h), interpolation=cv2.INTER_NEAREST)
            
        y_idx, x_idx = np.where(floor_mask > 0)
        
        if len(y_idx) < 100:
            logger.warning("Not enough floor pixels to estimate plane.")
            return PlaneEquation(confidence=0.0)
            
        # Downsample for speed
        if len(y_idx) > 10000:
            indices = np.random.choice(len(y_idx), 10000, replace=False)
            y_idx, x_idx = y_idx[indices], x_idx[indices]
            
        z = depth_map[y_idx, x_idx]
        
        # Simple pinhole camera unprojection
        cx, cy = w / 2.0, h / 2.0
        x = (x_idx - cx) * z / focal_length
        y = (y_idx - cy) * z / focal_length
        
        points = np.stack((x, y, z), axis=1)
        
        # Fit plane using SVD (least squares) as a fast approximation
        # For a robust production engine, you'd use Open3D RANSAC here.
        # Plane eq: ax + by + cz + d = 0
        centroid = np.mean(points, axis=0)
        centered = points - centroid
        
        # Covariance matrix
        cov = np.dot(centered.T, centered)
        # Eigen decomposition
        eigenvalues, eigenvectors = np.linalg.eigh(cov)
        
        # Normal is the eigenvector corresponding to the smallest eigenvalue
        normal = eigenvectors[:, 0]
        
        # Ensure normal points "up" (y-axis is usually down in images, so normal_y < 0 or > 0 depending on convention)
        if normal[1] > 0:
            normal = -normal
            
        d = -np.dot(normal, centroid)
        
        return PlaneEquation(
            normal_x=float(normal[0]),
            normal_y=float(normal[1]),
            normal_z=float(normal[2]),
            intercept=float(d),
            confidence=0.85 # Heuristic
        )

    def estimate_camera_pose(self, plane: PlaneEquation, h: int, w: int) -> CameraPose:
        """
        Estimates camera pitch, roll, and yaw relative to the floor plane normal.
        """
        if plane.confidence == 0:
            return CameraPose(confidence=0.0)
            
        normal = np.array([plane.normal_x, plane.normal_y, plane.normal_z])
        # Up vector in world space
        up = np.array([0, -1, 0])
        
        # Pitch is angle between normal and up-vector projected on yz-plane
        pitch_rad = math.atan2(normal[2], -normal[1])
        pitch_deg = math.degrees(pitch_rad)
        
        # Roll is angle on xy-plane
        roll_rad = math.atan2(normal[0], -normal[1])
        roll_deg = math.degrees(roll_rad)
        
        return CameraPose(
            pitch_degrees=float(pitch_deg),
            roll_degrees=float(roll_deg),
            yaw_degrees=0.0, # Yaw is arbitrary from single image
            fov_degrees=60.0, # Assumption
            confidence=plane.confidence
        )

    def detect_vanishing_points(self, image_path: str, floor_mask: np.ndarray) -> VanishingPoints:
        """
        Detects vanishing points using Hough transform on Canny edges.
        """
        path = resolve_local_path(image_path)
        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
        
        # Focus edges mostly on the floor region
        edges = cv2.Canny(img, 50, 150, apertureSize=3)
        h, w = edges.shape
        if floor_mask.shape != (h, w):
            floor_mask = cv2.resize(floor_mask, (w, h), interpolation=cv2.INTER_NEAREST)
        
        # Dilate floor mask slightly to catch baseboards
        kernel = np.ones((15, 15), np.uint8)
        dilated_mask = cv2.dilate(floor_mask, kernel, iterations=1)
        edges = cv2.bitwise_and(edges, edges, mask=dilated_mask)
        
        lines = cv2.HoughLines(edges, 1, np.pi / 180, 100)
        
        if lines is None or len(lines) < 2:
            return VanishingPoints(confidence=0.0)
            
        # Simplified VP detection (just take first two dominant intersecting lines as a heuristic)
        # Production would cluster lines into mutually orthogonal sets.
        rho1, theta1 = lines[0][0]
        rho2, theta2 = lines[1][0]
        
        a1, b1 = np.cos(theta1), np.sin(theta1)
        a2, b2 = np.cos(theta2), np.sin(theta2)
        
        det = a1 * b2 - a2 * b1
        if abs(det) < 1e-6: # Parallel lines
            return VanishingPoints(confidence=0.1)
            
        x = (b2 * rho1 - b1 * rho2) / det
        y = (a1 * rho2 - a2 * rho1) / det
        
        return VanishingPoints(
            vp1=Point(x=float(x), y=float(y)),
            confidence=0.5
        )

    def compute_homography(self, plane: PlaneEquation, pose: CameraPose, h: int, w: int) -> HomographyData:
        """
        Computes a homography matrix that warps the image into a Bird's Eye View (BEV).
        """
        if plane.confidence == 0:
            return HomographyData(confidence=0.0)
            
        # We simulate a camera looking straight down at the plane
        pitch = math.radians(pose.pitch_degrees)
        
        # Simplified homography using pitch
        # Focal length guess
        f = w
        cx, cy = w/2, h/2
        
        K = np.array([
            [f, 0, cx],
            [0, f, cy],
            [0, 0, 1]
        ])
        
        # Rotation around X axis by -pitch
        Rx = np.array([
            [1, 0, 0],
            [0, math.cos(-pitch), -math.sin(-pitch)],
            [0, math.sin(-pitch), math.cos(-pitch)]
        ])
        
        H = K @ Rx @ np.linalg.inv(K)
        H = H / H[2, 2]
        
        try:
            H_inv = np.linalg.inv(H)
            return HomographyData(
                matrix=H.tolist(),
                inverse_matrix=H_inv.tolist(),
                confidence=0.8
            )
        except np.linalg.LinAlgError:
            return HomographyData(confidence=0.0)

    def extract_placement_polygon(self, floor_mask: np.ndarray) -> TilePolygon:
        """
        Extracts the convex hull or simplified contour of the floor mask for tile placement.
        """
        contours, _ = cv2.findContours(floor_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return TilePolygon(confidence=0.0)
            
        # Find largest contour
        largest = max(contours, key=cv2.contourArea)
        
        # Simplify contour
        epsilon = 0.01 * cv2.arcLength(largest, True)
        approx = cv2.approxPolyDP(largest, epsilon, True)
        
        vertices = [Point(x=float(pt[0][0]), y=float(pt[0][1])) for pt in approx]
        
        area = float(cv2.contourArea(approx))
        
        return TilePolygon(
            vertices=vertices,
            safe_area=area * 0.9, # Heuristic inset
            occluded_area=0.0,
            confidence=0.9
        )

    def infer_geometry(self, scene, base_dir: str, analysis=None):
        """
        Orchestrates all geometry computations and returns the GeometryPackage.
        """
        start_t = time.time()
        
        # Load Floor Mask
        floor_mask = None
        if scene.ai_results and "floor_mask_path" in scene.ai_results:
            floor_path = resolve_local_path(scene.ai_results["floor_mask_path"])
            if floor_path:
                floor_mask = cv2.imread(floor_path, cv2.IMREAD_GRAYSCALE)
            
        if floor_mask is not None:
            h, w = floor_mask.shape[:2]
        else:
            h, w = 640, 640
            floor_mask = np.ones((h, w), dtype=np.uint8) * 255
            
        # Load Depth Map
        depth_path = None
        if hasattr(scene, 'geometry') and hasattr(scene.geometry, 'depth'):
            depth_path = scene.geometry.depth.depth_map_path
            
        if depth_path:
            depth_map = np.load(resolve_local_path(depth_path))
        else:
            depth_map = np.ones((h, w), dtype=np.float32) * 2000.0 # Flat 2 meters depth
        
        plane = self.estimate_floor_plane(depth_map, floor_mask)
        pose = self.estimate_camera_pose(plane, h, w)
        
        # Use new PerspectiveEstimator for robust RANSAC VP detection and stable Homography
        from app.services.storage import resolve_local_path
        img_local_path = resolve_local_path(scene.original_image_path)
        vps = PerspectiveEstimator.detect_vanishing_points(img_local_path, floor_mask)
        homo = PerspectiveEstimator.compute_homography(vps, h, w)
        
        poly = self.extract_placement_polygon(floor_mask)
        scale = ScaleEstimation(relative_scale=1.0, tile_scaling_factor=1.0, confidence=0.5)
        
        pkg = GeometryPackage(
            depth=scene.geometry.depth if hasattr(scene, 'geometry') else DepthData(),
            floor_plane=plane,
            camera_pose=pose,
            vanishing_points=vps,
            homography=homo,
            placement_polygon=poly,
            scale=scale,
            metadata={
                "generation_time_ms": (time.time() - start_t) * 1000
            }
        )
        
        # Draw Visualizations
        vis_dir = os.path.join(base_dir, "analysis", "geometry")
        if homo.matrix:
            # Warp floor mask to BEV
            H_np = np.array(homo.matrix)
            bev = cv2.warpPerspective(floor_mask, H_np, (w, h))
            cv2.imwrite(os.path.join(vis_dir, "bev_floor.png"), bev)
            
        return pkg
