"""
Bootstrap module for Hospital Management System processor registry
Initializes and configures the processor registry.
"""

from sync_processor_registry.processor_registry import get_registry
from helpers.common_helper.logger_helper import LoggerHelper


def initialize_processors():
    """
    Initialize all processors in the registry
    
    Returns:
        ProcessorRegistry: The initialized registry
    """
    logger = LoggerHelper.get_logger(__name__)
    
    try:
        logger.info("Initializing processor registry...")
        registry = get_registry()
        
        # Get available processors for logging
        processors = registry.get_available_processors()
        logger.info(f"Successfully initialized {len(processors)} processors:")
        
        for processor_name, processor_info in processors.items():
            operations = processor_info.get('supported_operations', [])
            logger.info(f"  - {processor_name}: {len(operations)} operations")
        
        return registry
        
    except Exception as e:
        logger.error(f"Failed to initialize processor registry: {str(e)}")
        raise


def get_initialized_registry():
    """
    Get the initialized processor registry
    
    Returns:
        ProcessorRegistry: The registry instance
    """
    return get_registry()
