"""
Structured logging for JARVIS
Provides colored, timestamped logs for better debugging
"""
import logging
import sys
from datetime import datetime
from typing import Optional


class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors and emojis"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'
    }
    
    EMOJIS = {
        'DEBUG': '🔍',
        'INFO': '✓',
        'WARNING': '⚠️',
        'ERROR': '❌',
        'CRITICAL': '🚨'
    }
    
    def format(self, record):
        # Add color
        color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        emoji = self.EMOJIS.get(record.levelname, '')
        
        # Format timestamp
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
        
        # Format message
        log_message = f"{color}{emoji} [{timestamp}] [{record.levelname}] {record.getMessage()}{self.COLORS['RESET']}"
        
        # Add exception info if present
        if record.exc_info:
            log_message += f"\n{self.formatException(record.exc_info)}"
        
        return log_message


class JarvisLogger:
    """JARVIS logger with component-specific logging"""
    
    def __init__(self, name: str, level: int = logging.INFO):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        
        # Remove existing handlers
        self.logger.handlers.clear()
        
        # Console handler with colored output
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(ColoredFormatter())
        self.logger.addHandler(console_handler)
        
        # Prevent propagation to root logger
        self.logger.propagate = False
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self.logger.debug(self._format_message(message, kwargs))
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self.logger.info(self._format_message(message, kwargs))
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self.logger.warning(self._format_message(message, kwargs))
    
    def error(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log error message"""
        msg = self._format_message(message, kwargs)
        if error:
            msg += f" | Error: {str(error)}"
        self.logger.error(msg)
    
    def critical(self, message: str, **kwargs):
        """Log critical message"""
        self.logger.critical(self._format_message(message, kwargs))
    
    def _format_message(self, message: str, context: dict) -> str:
        """Format message with optional context"""
        if not context:
            return message
        
        context_str = " | ".join([f"{k}={v}" for k, v in context.items()])
        return f"{message} | {context_str}"


# Create logger instances for different components
api_logger = JarvisLogger("JARVIS.API")
orchestrator_logger = JarvisLogger("JARVIS.ORCHESTRATOR")
agent_logger = JarvisLogger("JARVIS.AGENT")
memory_logger = JarvisLogger("JARVIS.MEMORY")
llm_logger = JarvisLogger("JARVIS.LLM")
critic_logger = JarvisLogger("JARVIS.CRITIC")


def get_logger(component: str) -> JarvisLogger:
    """Get logger for specific component"""
    loggers = {
        "api": api_logger,
        "orchestrator": orchestrator_logger,
        "agent": agent_logger,
        "memory": memory_logger,
        "llm": llm_logger,
        "critic": critic_logger
    }
    return loggers.get(component.lower(), JarvisLogger(f"JARVIS.{component.upper()}"))
