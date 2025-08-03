"""
Processor Registry for Hospital Management System
Manages and routes requests to appropriate processors.
"""

from typing import Dict, Any, Optional
from helpers.common_helper.logger_helper import LoggerHelper


class ProcessorRegistry:
    """
    Registry for managing sync processors.
    Routes requests to appropriate processors based on operation type.
    """
    
    def __init__(self):
        """Initialize the processor registry"""
        self.logger = LoggerHelper.get_logger(self.__class__.__name__)
        self.processors = {}
        self._register_processors()
    
    def _register_processors(self):
        """Register all available processors"""
        try:
            from sync_processors.user_processor import UserProcessor
            from sync_processors.doctor_processor import DoctorProcessor
            from sync_processors.appointment_processor import AppointmentProcessor
            
            # Register processors
            self.processors["user_processor"] = UserProcessor()
            self.processors["doctor_processor"] = DoctorProcessor()
            self.processors["appointment_processor"] = AppointmentProcessor()
            
            self.logger.info(f"Registered {len(self.processors)} processors")
            
        except Exception as e:
            self.logger.error(f"Error registering processors: {str(e)}")
            raise
    
    def get_processor(self, processor_name: str):
        """
        Get a processor by name
        
        Args:
            processor_name: Name of the processor
            
        Returns:
            Processor instance or None if not found
        """
        return self.processors.get(processor_name)
    
    def process_request(self, processor_name: str, operation: str, data: Dict[str, Any], 
                      context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process a request using the specified processor
        
        Args:
            processor_name: Name of the processor to use
            operation: Operation to perform
            data: Request data
            context: Optional request context
            
        Returns:
            Response dictionary
        """
        try:
            processor = self.get_processor(processor_name)
            if not processor:
                return {
                    "success": False,
                    "error": f"Processor '{processor_name}' not found"
                }
            
            return processor.process_request(operation, data, context)
            
        except Exception as e:
            self.logger.error(f"Error processing request: {str(e)}")
            return {
                "success": False,
                "error": f"Error processing request: {str(e)}"
            }
    
    def get_available_processors(self) -> Dict[str, Any]:
        """
        Get list of available processors and their operations
        
        Returns:
            Dictionary of processors and their supported operations
        """
        result = {}
        for name, processor in self.processors.items():
            result[name] = {
                "processor_name": processor.get_processor_name(),
                "supported_operations": processor.get_supported_operations()
            }
        return result
    
    def validate_request(self, processor_name: str, operation: str) -> bool:
        """
        Validate if a processor supports an operation
        
        Args:
            processor_name: Name of the processor
            operation: Operation to validate
            
        Returns:
            True if operation is supported
        """
        processor = self.get_processor(processor_name)
        if not processor:
            return False
        
        return processor.validate_operation(operation)


# Global registry instance
_registry_instance = None


def get_registry() -> ProcessorRegistry:
    """
    Get the global processor registry instance
    
    Returns:
        ProcessorRegistry instance
    """
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = ProcessorRegistry()
    return _registry_instance
