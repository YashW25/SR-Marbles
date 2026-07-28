import time
import os
import psutil
from contextlib import contextmanager

class BenchmarkManager:
    """Provides tools to measure execution times and system resource usage."""
    
    @staticmethod
    def get_memory_usage_mb() -> float:
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / (1024 * 1024)
        
    @staticmethod
    def get_cpu_usage_percent() -> float:
        return psutil.cpu_percent(interval=None)

@contextmanager
def measure_time():
    """
    Context manager to measure execution time.
    Usage:
        with measure_time() as timer:
            # do work
        print(timer.elapsed_ms)
    """
    class Timer:
        elapsed_ms: float = 0.0
        
    timer = Timer()
    start_time = time.perf_counter()
    try:
        yield timer
    finally:
        end_time = time.perf_counter()
        timer.elapsed_ms = (end_time - start_time) * 1000.0
