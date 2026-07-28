import logging
from fastapi import BackgroundTasks
from typing import Callable, Any

logger = logging.getLogger(__name__)

class JobManager:
    """
    Simple abstraction for enqueuing background tasks using FastAPI BackgroundTasks.
    For Phase 1, we just provide the foundation to register tasks.
    """
    
    @staticmethod
    def enqueue(background_tasks: BackgroundTasks, func: Callable, *args: Any, **kwargs: Any):
        """
        Safely wrap a background task with error logging.
        """
        async def wrapper():
            try:
                if getattr(func, "is_coroutine", False) or __import__("asyncio").iscoroutinefunction(func):
                    await func(*args, **kwargs)
                else:
                    func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Background task failed: {func.__name__} - {e}", exc_info=True)
                # In Phase 2+, we would add retry logic here using a persistent queue.

        background_tasks.add_task(wrapper)
        logger.debug(f"Enqueued background task: {func.__name__}")
