import logging
import sys

def setup_logging(log_level: str = "INFO") -> None:
    """Configure structured logging for the application."""
    
    # Define log format
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Get the root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter(log_format))
    logger.addHandler(console_handler)

    # In a real production environment, you might add a FileHandler here 
    # or rely on Docker/orchestration for log aggregation.
    
    # Reduce noise from some chatty libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
