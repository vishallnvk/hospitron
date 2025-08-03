"""
User Processor for Hospital Management System
Handles user-related operations and business logic.
"""

from typing import Dict, Any, List, Optional

from sync_processors.base_processor import BaseProcessor
from helpers.common_helper.auth_context import get_current_user_context


class UserProcessor(BaseProcessor):
    """
    Processor for user-related operations.
    Handles user management, profiles, and authentication.
    """
    
    def __init__(self):
        """Initialize the user processor"""
        super().__init__()
    
    def get_processor_name(self) -> str:
        """Get the name of this processor"""
        return "user_processor"
    
    def get_supported_operations(self) -> List[str]:
        """Get list of operations this processor supports"""
        return [
            "get_current_user",
            "update_user_profile",
            "get_user_by_id"
        ]
    
    def process_request(self, operation: str, data: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process a request for the given operation
        
        Args:
            operation: Operation to perform
            data: Request data
            context: Optional request context
            
        Returns:
            Response dictionary
        """
        self.log_request(operation, data, context)
        
        try:
            # Validate operation
            if not self.validate_operation(operation):
                return {
                    "success": False,
                    "error": f"Operation '{operation}' is not supported by {self.get_processor_name()}"
                }
            
            # Route to appropriate handler
            if operation == "get_current_user":
                response = self._get_current_user(data, context)
            elif operation == "update_user_profile":
                response = self._update_user_profile(data, context)
            elif operation == "get_user_by_id":
                response = self._get_user_by_id(data)
            else:
                response = {
                    "success": False,
                    "error": f"Handler not implemented for operation: {operation}"
                }
            
            success = response.get('success', False)
            self.log_response(operation, response, success)
            return response
            
        except Exception as e:
            error_response = {
                "success": False,
                "error": str(e)
            }
            self.log_response(operation, error_response, False)
            return error_response
    
    def _get_current_user(self, data: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Get current user information"""
        user_context = get_current_user_context() if context else None
        
        if not user_context:
            return {"success": False, "error": "User context not available"}
        
        return {
            "success": True,
            "user": {
                "user_id": user_context.get('user_id'),
                "email": user_context.get('email'),
                "role": user_context.get('role', 'doctor'),
                "name": user_context.get('name')
            }
        }
    
    def _update_user_profile(self, data: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Update user profile"""
        user_context = get_current_user_context() if context else None
        
        if not user_context:
            return {"success": False, "error": "User context not available"}
        
        # For now, return success (this would integrate with user management system)
        return {
            "success": True,
            "message": "Profile updated successfully"
        }
    
    def _get_user_by_id(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get user by ID"""
        user_id = data.get('user_id')
        if not user_id:
            return {"success": False, "error": "user_id is required"}
        
        # For now, return a mock user (this would integrate with user management system)
        return {
            "success": True,
            "user": {
                "user_id": user_id,
                "role": "doctor",
                "name": "Dr. Smith"
            }
        }
