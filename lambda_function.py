"""
AWS Lambda function entry point for Hospitron Hospital Management System.
This module serves as the entry point for the Lambda function that handles
all API requests for the hospital management system.
"""

import sys
import os
import json
from typing import Any, Dict

# Add the src directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from handlers.api_gateway_handler import lambda_handler as api_handler


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda function handler for Hospitron.
    Routes all API Gateway requests to the appropriate handler.
    
    Args:
        event: AWS Lambda event object
        context: AWS Lambda context object
        
    Returns:
        Dict containing the HTTP response
    """
    try:
        # Route all requests to the API gateway handler
        return api_handler(event, context)
    
    except Exception as e:
        # Log the error and return a generic error response
        print(f"Unhandled error in lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key',
                'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS'
            },
            'body': json.dumps({
                'error': 'Internal server error',
                'message': 'An unexpected error occurred'
            })
        }
