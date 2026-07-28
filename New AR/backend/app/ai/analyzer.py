import os
import cv2
import time
import numpy as np
import networkx as nx
import logging
from typing import Dict, Any

from app.models.scene import Scene, SceneState
from app.ai.manager import ModelManager
from app.ai.modules.yolo_module import YoloModule
from app.ai.modules.segformer_module import SegformerModule
from app.ai.modules.classification_module import ClassificationModule
from app.ai.modules.depth_module import DepthModule
from app.ai.models import AnalysisResult, SceneGraphNode, SceneGraphEdge
from app.services.storage import to_static_url

from app.vision.floor_detector import FloorDetector
from app.vision.object_detector import ObjectDetector
from app.vision.edge_refiner import EdgeRefiner

logger = logging.getLogger(__name__)

class SceneAnalyzer:
    """
    Orchestrates AI modules using ModelManager, merges their outputs, generates the scene graph, 
    and saves physical mask files.
    """
    def __init__(self):
        self.manager = ModelManager()
        self.initialized = False
        
    async def initialize_all(self):
        if not self.initialized:
            logger.info("Registering AI Models with Manager...")
            await self.manager.register_model("yolo", YoloModule())
            await self.manager.register_model("segformer", SegformerModule())
            await self.manager.register_model("clip", ClassificationModule())
            await self.manager.register_model("depth", DepthModule())
            self.initialized = True
            
    async def analyze_scene(self, scene: Scene, base_dir: str) -> AnalysisResult:
        """
        Executes all AI modules on the scene, calculates occlusions, saves masks,
        and builds the final analysis result.
        """
        await self.initialize_all()
        start_t = time.time()
        
        # Ensure directories
        masks_dir = os.path.join(base_dir, "analysis", "segmentation")
        inst_dir = os.path.join(masks_dir, "instances")
        intermediate_dir = os.path.join(base_dir, "analysis", "intermediate")
        os.makedirs(masks_dir, exist_ok=True)
        os.makedirs(inst_dir, exist_ok=True)
        os.makedirs(intermediate_dir, exist_ok=True)
        
        # 1. Run YOLO
        yolo_mod = await self.manager.get_model("yolo")
        y_out = await yolo_mod.predict(scene, base_dir)
        yolo_instances = y_out["yolo_instances"]
        scene.benchmarks.ai_metrics["yolo"] = await yolo_mod.benchmark()
        
        # 2. Run Segformer
        seg_mod = await self.manager.get_model("segformer")
        s_out = await seg_mod.predict(scene, base_dir)
        seg_masks = s_out["segformer_masks"]
        scene.benchmarks.ai_metrics["segformer"] = await seg_mod.benchmark()
        
        # 3. Run Classification
        clip_mod = await self.manager.get_model("clip")
        c_out = await clip_mod.predict(scene, base_dir)
        classification = c_out["scene_classification"]
        scene.benchmarks.ai_metrics["clip"] = await clip_mod.benchmark()

        # 4. Run Depth Anywhere
        depth_mod = await self.manager.get_model("depth")
        d_out = await depth_mod.predict(scene, base_dir)
        depth_map = d_out["depth_map"]
        scene.benchmarks.ai_metrics["depth"] = await depth_mod.benchmark()
        
        # 5. Generate Analysis & Graph
        analysis = AnalysisResult(classification=classification)
        graph = nx.DiGraph()
        
        # Generate precise occlusion mask using ObjectDetector
        from app.services.storage import resolve_local_path
        img_local_path = resolve_local_path(scene.working_image_path)
        h, w = seg_masks["floor"].shape[:2]
        
        obj_detector = ObjectDetector()
        occlusion_mask = obj_detector.generate_occlusion_mask(img_local_path, yolo_instances, h, w)
        
        # Save occlusion mask for caching/debugging
        occlusion_path = os.path.join(intermediate_dir, "occlusion_mask.png")
        cv2.imwrite(occlusion_path, occlusion_mask)
        
        # Generate clean hybrid floor mask using FloorDetector
        floor_detector = FloorDetector()
        cleaned_floor = floor_detector.detect_floor(
            original_image_path=img_local_path,
            segformer_floor_mask=seg_masks["floor"],
            depth_map=depth_map,
            exclusion_mask=occlusion_mask
        )

        # Save structural masks
        floor_path = os.path.join(masks_dir, "floor.png")
        cv2.imwrite(floor_path, cleaned_floor)
        analysis.floor_mask_path = to_static_url(floor_path)
        
        wall_path = os.path.join(masks_dir, "walls.png")
        cv2.imwrite(wall_path, seg_masks["wall"])
        analysis.wall_mask_path = to_static_url(wall_path)
        
        ceiling_path = os.path.join(masks_dir, "ceiling.png")
        cv2.imwrite(ceiling_path, seg_masks["ceiling"])
        analysis.ceiling_mask_path = to_static_url(ceiling_path)
        
        # Walkable area calculation
        total_floor_area = np.sum(seg_masks["floor"] > 0)
        occluded_area = 0
        floor_mask_bool = seg_masks["floor"] > 0
        
        graph.add_node("floor", label="floor")
        graph.add_node("wall", label="wall")
        
        # Create an overlay map
        from app.services.storage import resolve_local_path
        path = resolve_local_path(scene.working_image_path)
        overlay_img = cv2.imread(path)
        
        for item in yolo_instances:
            inst = item["instance"]
            mask = item["mask"] # Numpy array from YOLO
            
            # Save instance mask
            mask_img = (mask * 255).astype(np.uint8)
            inst_path = os.path.join(inst_dir, f"{inst.id}_{inst.label}.png")
            cv2.imwrite(inst_path, mask_img)
            inst.mask_path = to_static_url(inst_path)
            
            # Draw on overlay
            color = np.random.randint(0, 255, (3,)).tolist()
            overlay_img[mask > 0] = overlay_img[mask > 0] * 0.5 + np.array(color) * 0.5
            
            # Check Occlusion with Floor
            mask_bool = mask > 0
            overlap = np.logical_and(mask_bool, floor_mask_bool)
            overlap_area = np.sum(overlap)
            
            graph.add_node(inst.id, label=inst.label)
            
            if overlap_area > 0 and (overlap_area / inst.area) > 0.1:
                inst.is_occluder = True
                occluded_area += overlap_area
                graph.add_edge(inst.id, "floor", relationship="On")
            else:
                graph.add_edge(inst.id, "wall", relationship="Near")
                
            analysis.instances.append(inst)
            
        cv2.imwrite(os.path.join(intermediate_dir, "final_overlay.png"), overlay_img)
            
        if total_floor_area > 0:
            analysis.walkable_area_ratio = (total_floor_area - occluded_area) / total_floor_area
        else:
            analysis.walkable_area_ratio = 0.0
            
        # Compile Scene Graph
        for n, data in graph.nodes(data=True):
            analysis.scene_graph.nodes.append(SceneGraphNode(id=n, label=data.get("label", n)))
        for u, v, data in graph.edges(data=True):
            analysis.scene_graph.edges.append(SceneGraphEdge(source=u, target=v, relationship=data.get("relationship", "Unknown")))
            
        # Cleanup memory immediately after run to satisfy resource management requirements
        await self.manager.cleanup_all()
        
        scene.benchmarks.ai_metrics["pipeline_total_time"] = time.time() - start_t
        return analysis
