import logging
import sys
from app.config import settings

def setup_logging():
    # Set logging level based on debug setting
    level = logging.DEBUG if settings.debug else logging.INFO
    
    # Define format
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Configure root logger
    logging.basicConfig(
        level=level,
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Set specific levels for noisy libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    
    logger = logging.getLogger("rag-chatbot")
    logger.info(f"Logging initialized in {'DEBUG' if settings.debug else 'INFO'} mode")
    
    return logger

logger = setup_logging()
