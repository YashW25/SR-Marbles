import logging
from typing import List
from app.models.scene import Scene, SceneState
from app.core.interfaces import AIModuleInterface
from app.services.image_validator import ImageValidator
from app.services.metadata import MetadataExtractor
from app.services.image_processor import ImageProcessor
from app.services.cache_manager import CacheManager
from app.services.benchmark import measure_time
from app.core.exceptions import DomainException

logger = logging.getLogger(__name__)

class PipelineManager:
    """
    Orchestrates the entire scene processing flow.
    """
    def __init__(self, ai_modules: List[AIModuleInterface] = None):
        self.ai_modules = ai_modules or []
        
    async def process_new_upload(self, scene: Scene, file_bytes: bytes) -> Scene:
        """
        Executes the initial pipeline: Validation -> Metadata -> Preprocessing -> Cache.
        Does NOT run AI modules.
        """
        logger.info(f"Starting pipeline for Scene {scene.id}")
        
        try:
            # 1. Validation
            with measure_time() as t:
                ImageValidator.validate_quality(file_bytes)
            scene.benchmarks.validation_time_ms = t.elapsed_ms
            scene.transition_state(SceneState.VALIDATED, "Image passed quality checks.")
            
            # 2. Metadata Extraction
            with measure_time() as t:
                metadata = MetadataExtractor.extract(file_bytes)
                scene.metadata = metadata
            scene.benchmarks.metadata_time_ms = t.elapsed_ms
            scene.transition_state(SceneState.METADATA_READY, "Extracted metadata.")
            
            # 3. Preprocessing (Normalization)
            with measure_time() as t:
                working_bytes = ImageProcessor.preprocess(file_bytes)
                working_url = await CacheManager.save_working_image(scene.id, working_bytes)
                scene.working_image_path = working_url
            scene.benchmarks.preprocessing_time_ms = t.elapsed_ms
            scene.transition_state(SceneState.PREPROCESSED, "Image normalized to RGB and resized.")
            
            # 4. Cache
            await CacheManager.save_scene(scene)
            scene.transition_state(SceneState.CACHED, "Scene persisted to storage.")
            
            # (Phase 4 will enqueue AI jobs here)
            scene.transition_state(SceneState.AI_READY, "Ready for AI inference.")
            
            return scene
            
        except DomainException as e:
            logger.error(f"Pipeline failed for {scene.id}: {e.message}")
            scene.add_error(f"{e.code}: {e.message}")
            await CacheManager.save_scene(scene)
            raise e
        except Exception as e:
            logger.exception(f"Unexpected pipeline failure for {scene.id}")
            scene.add_error(f"INTERNAL_ERROR: {str(e)}")
            await CacheManager.save_scene(scene)
            raise e

    async def execute_ai_modules(self, scene: Scene):
        """
        Executes AI modules via SceneAnalyzer and mathematical structures via GeometryEngine.
        This provides the foundational data for rendering.
        """
        try:
            from app.ai.analyzer import SceneAnalyzer
            from app.ai.geometry_engine import GeometryEngine
            from app.services.storage import resolve_local_path
            
            base_dir = resolve_local_path(f"/static/scene_cache/{scene.id}")
            
            # 1. AI Analysis (YOLO, Segformer, CLIP)
            with measure_time() as t_analyzer:
                analyzer = SceneAnalyzer()
                analysis = await analyzer.analyze_scene(scene, base_dir)
                
            # Populate basic ai_results dictionary
            if not scene.ai_results:
                scene.ai_results = {}
                
            scene.ai_results["floor_mask_path"] = analysis.floor_mask_path
            scene.ai_results["wall_mask_path"] = analysis.wall_mask_path
            scene.ai_results["ceiling_mask_path"] = analysis.ceiling_mask_path
            
            # 2. Geometry Inference
            with measure_time() as t_geom:
                geometry_engine = GeometryEngine()
                geom_pkg = geometry_engine.infer_geometry(scene, base_dir, analysis)
                scene.ai_results["geometry"] = geom_pkg.dict()
                
            logger.info(f"AI Analyzer executed in {t_analyzer.elapsed_ms}ms")
            logger.info(f"Geometry Engine executed in {t_geom.elapsed_ms}ms")
            
            scene.transition_state(SceneState.COMPLETED, "AI processing finished.")
            await CacheManager.save_scene(scene)
            
        except Exception as e:
            logger.exception(f"Unexpected pipeline failure for {scene.id}")
            scene.add_error(f"AI_PIPELINE_FAILED: {str(e)}")
            scene.transition_state(SceneState.FAILED, "AI processing failed.")
            await CacheManager.save_scene(scene)
