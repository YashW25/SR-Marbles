from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple
from app.models.scene import Scene

class AIModuleInterface(ABC):
    """
    Standard interface that every AI model plugin must implement.
    Conforms to Phase 3 Model Manager requirements.
    """
    
    @abstractmethod
    async def initialize(self) -> bool:
        """Set up class variables and prepare for loading."""
        pass
        
    @abstractmethod
    async def load(self) -> bool:
        """Load model weights into memory/GPU."""
        pass
        
    @abstractmethod
    async def warmup(self) -> bool:
        """Execute a dummy inference to warm up the GPU/cache."""
        pass
        
    @abstractmethod
    async def predict(self, scene: Scene, base_dir: str) -> Dict[str, Any]:
        """
        Run inference. Responsible for saving intermediate artifacts 
        (preprocessed, raw prediction, confidence map, overlay, final mask) 
        to base_dir and returning structured outputs.
        """
        pass
        
    @abstractmethod
    async def validate(self, scene: Scene) -> bool:
        """Validate if the scene is compatible with this module."""
        pass
        
    @abstractmethod
    async def benchmark(self) -> Dict[str, float]:
        """Return benchmark metrics (load time, warmup time, inference time)."""
        pass
        
    @abstractmethod
    async def health_check(self) -> bool:
        """Verify the model is loaded and responding."""
        pass
        
    @abstractmethod
    async def cleanup(self) -> None:
        """Free temporary inference memory (e.g., clear GPU cache)."""
        pass
        
    @abstractmethod
    async def shutdown(self) -> None:
        """Completely unload the model from memory."""
        pass
        
    @abstractmethod
    def get_metadata(self) -> Dict[str, Any]:
        """Return module info (e.g., name, version, device, parameters)."""
        pass
