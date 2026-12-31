import logging
from logging.handlers import RotatingFileHandler
import os
import sys
from config.settings import settings

# Create logs directory if it doesn't exist
os.makedirs(os.path.join(settings.BASE_DIR, "logs"), exist_ok=True)

def setup_logger(name: str) -> logging.Logger:
    """Creates and returns a configured logger instance."""
    logger = logging.getLogger(name)
    
    # Avoid duplicate handlers if logger already exists
    if logger.handlers:
        return logger
        
    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
    
    # Formatter for log messages
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - [%(levelname)s] - %(message)s'
    )
    
    # Safe UTF-8 Console Handler
    import io
    safe_stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace') if hasattr(sys.stdout, 'buffer') else sys.stdout
    console_handler = logging.StreamHandler(safe_stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Determine the file based on the logger name
    filename = "app.log"  # Default is app.log
    name_lower = name.lower()
    
    # Map logs to specific categories
    if "user" in name_lower or "memory" in name_lower or "db" in name_lower:
        filename = "user.log"
    elif "activity" in name_lower or "workflow" in name_lower or "agent" in name_lower:
        filename = "activity.log"
    elif "access" in name_lower or "admin" in name_lower or "server" in name_lower:
        filename = "access.log"
    elif "error" in name_lower:
        filename = "error.log"
    # Legacy fallbacks mapped to app.log for neatness
    elif any(k in name_lower for k in ["voice", "wake", "ai", "core", "security", "mobile"]):
        filename = "app.log"

    from logging.handlers import TimedRotatingFileHandler

    class SafeTimedRotatingFileHandler(TimedRotatingFileHandler):
        def doRollover(self):
            try:
                super().doRollover()
            except (PermissionError, OSError):
                pass
    
    # File Handler - using SafeTimedRotatingFileHandler (Daily rotate at midnight, keep 7 days)
    log_file = os.path.join(settings.BASE_DIR, "logs", filename)
    file_handler = SafeTimedRotatingFileHandler(log_file, when="midnight", interval=1, backupCount=7, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Add error specific file handler for all loggers
    error_file = os.path.join(settings.BASE_DIR, "logs", "error.log")
    error_handler = SafeTimedRotatingFileHandler(error_file, when="midnight", interval=1, backupCount=7, encoding='utf-8')
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)
    
    return logger

# Create a default logger for quick imports
logger = setup_logger("ugi_core")
