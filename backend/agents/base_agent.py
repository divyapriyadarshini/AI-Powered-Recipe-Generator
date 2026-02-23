"""
Base Agent Class
Abstract base class for all agents in the system
"""

from abc import ABC, abstractmethod
from utils.logger import setup_logger

class BaseAgent(ABC):
    """Abstract base class for all agents"""
    
    def __init__(self, name):
        """
        Initialize base agent
        
        Args:
            name (str): Agent name for logging
        """
        self.name = name
        self.logger = setup_logger(f'agent.{name}')
        self.logger.info(f"🤖 Initializing {name} agent")
    
    @abstractmethod
    def process(self, *args, **kwargs):
        """
        Process agent's main task
        Must be implemented by subclasses
        """
        pass
    
    def log_info(self, message):
        """Log info message"""
        self.logger.info(f"[{self.name}] {message}")
    
    def log_debug(self, message):
        """Log debug message"""
        self.logger.debug(f"[{self.name}] {message}")
    
    def log_error(self, message, exc_info=False):
        """Log error message"""
        self.logger.error(f"[{self.name}] {message}", exc_info=exc_info)
    
    def log_warning(self, message):
        """Log warning message"""
        self.logger.warning(f"[{self.name}] {message}")