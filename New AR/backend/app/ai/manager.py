import logging
import time
from typing import Dict, List, Type
from app.core.interfaces import AIModuleInterface

logger = logging.getLogger(__name__)

class ModelManager:
    """
    Central registry and lifecycle manager for all AI Models.
    Responsible for loading, unloading, warmup, and monitoring.
    """
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ModelManager, cls).__new__(cls)
            cls._instance._registry: Dict[str, AIModuleInterface] = {}
        return cls._instance

    async def register_model(self, name: str, module: AIModuleInterface):
        """Register a model without loading it into memory."""
        if name in self._registry:
            logger.warning(f"Model {name} is already registered.")
            return
            
        await module.initialize()
        self._registry[name] = module
        logger.info(f"Registered AI Module: {name}")

    async def get_model(self, name: str) -> AIModuleInterface:
        """Fetch a model, loading and warming it up if necessary."""
        if name not in self._registry:
            raise ValueError(f"Model {name} is not registered.")
            
        module = self._registry[name]
        is_healthy = await module.health_check()
        
        if not is_healthy:
            logger.info(f"Loading weights for {name}...")
            start_t = time.time()
            await module.load()
            load_t = time.time() - start_t
            logger.info(f"Warming up {name}...")
            await module.warmup()
            warm_t = time.time() - (start_t + load_t)
            logger.info(f"Model {name} loaded in {load_t:.2f}s, warmup in {warm_t:.2f}s.")
            
        return module
        
    async def cleanup_all(self):
        """Free temporary caches for all loaded models."""
        for name, module in self._registry.items():
            if await module.health_check():
                await module.cleanup()
                
    async def shutdown_all(self):
        """Completely unload all models."""
        for name, module in self._registry.items():
            if await module.health_check():
                logger.info(f"Shutting down {name}...")
                await module.shutdown()
                
    def get_registered_models(self) -> List[str]:
        return list(self._registry.keys())
