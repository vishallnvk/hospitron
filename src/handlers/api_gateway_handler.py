"""
API Gateway Lambda Handler for Hospital Management System
Main entry point for all HTTP requests through API Gateway.
"""

import json
import os
from typing import Dict, Any
from helpers.common_helper.logger_helper import LoggerHelper
from helpers.common_helper.http_response_handler import create_cors_response
from helpers.common_helper.auth_context import set_request_context
from helpers.common_helper.database_operation_wrapper import handle_database_operation
from sync_processor_registry.bootstrap import initialize_processors
from config.api_routes import API_ROUTES


# Initialize logger
logger = LoggerHelper.get_logger(__name__)

# Initialize processors
try:
    processor_registry = initialize_processors()
    logger.info("Processor registry initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize processors: {str(e)}")
    processor_registry = None


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for API Gateway requests
    
    Args:
        event: API Gateway event
        context: Lambda context
        
    Returns:
        HTTP response
    """
    try:
        # Log incoming request
        method = event.get('httpMethod', 'UNKNOWN')
        path = event.get('path', '/')
        logger.info(f"Handling {method} request to {path}")
        
        # Set request context
        set_request_context(event, context)
        
        # Handle preflight CORS requests
        if method == 'OPTIONS':
            return create_cors_response(200, {'message': 'OK'})
        
        # Check if processors are initialized
        if not processor_registry:
            return create_cors_response(500, {
                'error': 'Service temporarily unavailable - processors not initialized'
            })
        
        # Find matching route
        route_config = find_route(path, method)
        if not route_config:
            return create_cors_response(404, {
                'error': f'Route not found: {method} {path}'
            })
        
        # Extract request data
        request_data = extract_request_data(event)
        
        # Process request
        response_data = handle_database_operation(
            lambda: process_api_request(route_config, request_data, event)
        )
        
        # Return success response
        return create_cors_response(200, response_data)
        
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        return create_cors_response(400, {'error': str(e)})
    
    except PermissionError as e:
        logger.error(f"Permission error: {str(e)}")
        return create_cors_response(403, {'error': 'Access denied'})
    
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return create_cors_response(500, {'error': 'Internal server error'})


def find_route(path: str, method: str) -> Dict[str, Any]:
    """
    Find matching route configuration
    
    Args:
        path: Request path
        method: HTTP method
        
    Returns:
        Route configuration or None
    """
    # Normalize path
    path = path.rstrip('/')
    if not path:
        path = '/'
    
    # Find exact match first
    for route in API_ROUTES:
        if route['path'] == path and method in route.get('methods', []):
            return route
    
    # Find pattern matches (simple parameter matching)
    for route in API_ROUTES:
        if match_route_pattern(route['path'], path) and method in route.get('methods', []):
            return route
    
    return None


def match_route_pattern(pattern: str, path: str) -> bool:
    """
    Check if path matches route pattern
    
    Args:
        pattern: Route pattern (e.g., '/doctors/{doctor_id}')
        path: Actual path
        
    Returns:
        True if path matches pattern
    """
    pattern_parts = pattern.strip('/').split('/')
    path_parts = path.strip('/').split('/')
    
    if len(pattern_parts) != len(path_parts):
        return False
    
    for pattern_part, path_part in zip(pattern_parts, path_parts):
        if pattern_part.startswith('{') and pattern_part.endswith('}'):
            # Parameter placeholder - matches any value
            continue
        elif pattern_part != path_part:
            return False
    
    return True


def extract_request_data(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract request data from API Gateway event
    
    Args:
        event: API Gateway event
        
    Returns:
        Combined request data
    """
    data = {}
    
    # Add path parameters
    path_params = event.get('pathParameters') or {}
    data.update(path_params)
    
    # Add query parameters
    query_params = event.get('queryStringParameters') or {}
    data.update(query_params)
    
    # Add body data
    body = event.get('body')
    if body:
        try:
            body_data = json.loads(body)
            if isinstance(body_data, dict):
                data.update(body_data)
        except json.JSONDecodeError:
            logger.warning("Failed to parse request body as JSON")
    
    return data


def extract_path_parameters(path: str, pattern: str) -> Dict[str, str]:
    """
    Extract path parameters from URL
    
    Args:
        path: Actual path
        pattern: Route pattern
        
    Returns:
        Dictionary of path parameters
    """
    params = {}
    pattern_parts = pattern.strip('/').split('/')
    path_parts = path.strip('/').split('/')
    
    for pattern_part, path_part in zip(pattern_parts, path_parts):
        if pattern_part.startswith('{') and pattern_part.endswith('}'):
            param_name = pattern_part[1:-1]  # Remove { and }
            params[param_name] = path_part
    
    return params


def process_api_request(route_config: Dict[str, Any], request_data: Dict[str, Any], 
                       event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process API request using the appropriate processor
    
    Args:
        route_config: Route configuration
        request_data: Combined request data
        event: Original API Gateway event
        
    Returns:
        Response data
    """
    processor_name = route_config.get('processor')
    operation = route_config.get('operation')
    
    if not processor_name or not operation:
        raise ValueError("Route configuration missing processor or operation")
    
    # Extract path parameters if needed
    path = event.get('path', '/')
    pattern = route_config.get('path', '/')
    path_params = extract_path_parameters(path, pattern)
    request_data.update(path_params)
    
    # Get auth context from event
    auth_context = None
    if event.get('requestContext', {}).get('authorizer'):
        auth_context = event['requestContext']['authorizer']
    
    # Process request through registry
    return processor_registry.process_request(
        processor_name=processor_name,
        operation=operation,
        data=request_data,
        context=auth_context
    )


# Health check endpoint
def health_check() -> Dict[str, Any]:
    """
    Health check endpoint
    
    Returns:
        Health status
    """
    return {
        'status': 'healthy',
        'service': 'hospitron-api',
        'processors_initialized': processor_registry is not None
    }
