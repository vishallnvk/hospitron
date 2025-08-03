"""
Base processor for Hospital Management System
Provides the foundation for all sync processors.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from helpers.common_helper.logger_helper import LoggerHelper


class BaseProcessor(ABC):
    """
    Abstract base class for all sync processors.
    Defines the interface and common functionality for processors.
    """
    
    def __init__(self):
        """Initialize the base processor"""
        self.logger = LoggerHelper.get_logger(self.__class__.__name__)
    
    @abstractmethod
    def get_processor_name(self) -> str:
        """
        Get the name of this processor
        
        Returns:
            Processor name string
        """
        pass
    
    @abstractmethod
    def get_supported_operations(self) -> List[str]:
        """
        Get list of operations this processor supports
        
        Returns:
            List of operation names
        """
        pass
    
    @abstractmethod
    def process_request(self, operation: str, data: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process a request for the given operation
        
        Args:
            operation: Operation to perform
            data: Request data
            context: Optional request context (auth, user info, etc.)
            
        Returns:
            Response dictionary
            
        Raises:
            ValueError: If operation is not supported
            Exception: For processing errors
        """
        pass
    
    def validate_operation(self, operation: str) -> bool:
        """
        Validate if this processor supports the given operation
        
        Args:
            operation: Operation to validate
            
        Returns:
            True if operation is supported
        """
        return operation in self.get_supported_operations()
    
    def log_request(self, operation: str, data: Dict[str, Any], context: Optional[Dict[str, Any]] = None):
        """
        Log incoming request for debugging/monitoring
        
        Args:
            operation: Operation being performed
            data: Request data
            context: Optional request context
        """
        user_id = context.get('user_id', 'unknown') if context else 'unknown'
        self.logger.info(f"Processing {operation} request from user {user_id}")
        self.logger.debug(f"Request data keys: {list(data.keys()) if data else 'None'}")
    
    def log_response(self, operation: str, response: Dict[str, Any], success: bool = True):
        """
        Log response for debugging/monitoring
        
        Args:
            operation: Operation that was performed
            response: Response data
            success: Whether the operation was successful
        """
        status = "SUCCESS" if success else "ERROR"
        self.logger.info(f"Completed {operation} request with status: {status}")
        if not success and 'error' in response:
            self.logger.error(f"Error in {operation}: {response.get('error')}")
