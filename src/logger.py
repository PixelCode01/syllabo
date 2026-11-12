"""Simple logger for the Syllabo application"""

import logging
import os
import sys
from typing import Optional

class SyllaboLogger:
    """Simple logger wrapper for consistent logging across the application"""
    
    def __init__(self, name: str, level: Optional[str] = None):
        self.logger = logging.getLogger(name)
        
        # Warnings and errors only by default, so log lines don't get mixed
        # into the program's output. SYLLABO_LOG_LEVEL=INFO (or DEBUG) shows more.
        level = level or os.environ.get("SYLLABO_LOG_LEVEL", "WARNING")
        log_level = getattr(logging, level.upper(), logging.WARNING)
        self.logger.setLevel(log_level)
        
        # Create handler if none exists; stderr keeps stdout clean for
        # output that's piped or redirected (exports, quiz --print)
        if not self.logger.handlers:
            handler = logging.StreamHandler(sys.stderr)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
    
    def info(self, message: str):
        """Log info message"""
        self.logger.info(message)
    
    def error(self, message: str):
        """Log error message"""
        self.logger.error(message)
    
    def warning(self, message: str):
        """Log warning message"""
        self.logger.warning(message)
    
    def debug(self, message: str):
        """Log debug message"""
        self.logger.debug(message)