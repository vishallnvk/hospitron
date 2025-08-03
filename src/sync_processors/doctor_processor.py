"""
Doctor Processor for Hospital Management System
Handles doctor-related operations and business logic.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, date

from sync_processors.base_processor import BaseProcessor
from helpers.app_logic_helpers.doctor_helper import DoctorHelper
from helpers.common_helper.auth_context import get_current_user_context


class DoctorProcessor(BaseProcessor):
    """
    Processor for doctor-related operations.
    Handles CRUD operations, scheduling, and doctor management.
    """
    
    def __init__(self):
        """Initialize the doctor processor"""
        super().__init__()
        self.doctor_helper = DoctorHelper()
    
    def get_processor_name(self) -> str:
        """Get the name of this processor"""
        return "doctor_processor"
    
    def get_supported_operations(self) -> List[str]:
        """Get list of operations this processor supports"""
        return [
            "create_doctor",
            "get_doctor",
            "update_doctor",
            "delete_doctor",
            "list_doctors",
            "search_doctors",
            "get_doctor_schedule",
            "update_working_hours",
            "get_doctors_by_specialization",
            "get_doctor_statistics"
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
            
            # Get user context for authorization
            user_context = get_current_user_context() if context else None
            user_id = user_context.get('user_id', 'system') if user_context else 'system'
            
            # Route to appropriate handler
            if operation == "create_doctor":
                response = self._create_doctor(data, user_id)
            elif operation == "get_doctor":
                response = self._get_doctor(data)
            elif operation == "update_doctor":
                response = self._update_doctor(data, user_id)
            elif operation == "delete_doctor":
                response = self._delete_doctor(data, user_id)
            elif operation == "list_doctors":
                response = self._list_doctors(data)
            elif operation == "search_doctors":
                response = self._search_doctors(data)
            elif operation == "get_doctor_schedule":
                response = self._get_doctor_schedule(data)
            elif operation == "update_working_hours":
                response = self._update_working_hours(data, user_id)
            elif operation == "get_doctors_by_specialization":
                response = self._get_doctors_by_specialization(data)
            elif operation == "get_doctor_statistics":
                response = self._get_doctor_statistics(data)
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
    
    def _create_doctor(self, data: Dict[str, Any], created_by: str) -> Dict[str, Any]:
        """Create a new doctor"""
        return self.doctor_helper.create_doctor(data, created_by=created_by)
    
    def _get_doctor(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get a doctor by ID"""
        doctor_id = data.get('doctor_id')
        if not doctor_id:
            return {"success": False, "error": "doctor_id is required"}
        
        doctor = self.doctor_helper.get_doctor_by_id(doctor_id)
        if doctor:
            return {"success": True, "doctor": doctor}
        else:
            return {"success": False, "error": "Doctor not found"}
    
    def _update_doctor(self, data: Dict[str, Any], updated_by: str) -> Dict[str, Any]:
        """Update a doctor"""
        doctor_id = data.get('doctor_id')
        if not doctor_id:
            return {"success": False, "error": "doctor_id is required"}
        
        updates = {k: v for k, v in data.items() if k != 'doctor_id'}
        return self.doctor_helper.update_doctor(doctor_id, updates, updated_by=updated_by)
    
    def _delete_doctor(self, data: Dict[str, Any], deleted_by: str) -> Dict[str, Any]:
        """Delete a doctor"""
        doctor_id = data.get('doctor_id')
        if not doctor_id:
            return {"success": False, "error": "doctor_id is required"}
        
        return self.doctor_helper.delete_doctor(doctor_id, deleted_by=deleted_by)
    
    def _list_doctors(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """List doctors with optional filtering"""
        filters = data.get('filters')
        page = data.get('page', 1)
        page_size = data.get('page_size', 20)
        
        return self.doctor_helper.list_doctors(filters=filters, page=page, page_size=page_size)
    
    def _search_doctors(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Search doctors"""
        search_term = data.get('search_term')
        if not search_term:
            return {"success": False, "error": "search_term is required"}
        
        search_fields = data.get('search_fields')
        page = data.get('page', 1)
        page_size = data.get('page_size', 20)
        
        return self.doctor_helper.search_doctors(
            search_term=search_term,
            search_fields=search_fields,
            page=page,
            page_size=page_size
        )
    
    def _get_doctor_schedule(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get doctor's schedule"""
        doctor_id = data.get('doctor_id')
        if not doctor_id:
            return {"success": False, "error": "doctor_id is required"}
        
        date_from = None
        date_to = None
        
        if data.get('date_from'):
            date_from = datetime.fromisoformat(data['date_from']).date()
        if data.get('date_to'):
            date_to = datetime.fromisoformat(data['date_to']).date()
        
        return self.doctor_helper.get_doctor_schedule(
            doctor_id=doctor_id,
            date_from=date_from,
            date_to=date_to
        )
    
    def _update_working_hours(self, data: Dict[str, Any], updated_by: str) -> Dict[str, Any]:
        """Update doctor's working hours"""
        doctor_id = data.get('doctor_id')
        if not doctor_id:
            return {"success": False, "error": "doctor_id is required"}
        
        working_hours = data.get('working_hours')
        if not working_hours:
            return {"success": False, "error": "working_hours is required"}
        
        return self.doctor_helper.update_doctor_working_hours(
            doctor_id=doctor_id,
            working_hours=working_hours,
            updated_by=updated_by
        )
    
    def _get_doctors_by_specialization(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get doctors by specialization"""
        specialization = data.get('specialization')
        if not specialization:
            return {"success": False, "error": "specialization is required"}
        
        active_only = data.get('active_only', True)
        
        doctors = self.doctor_helper.get_doctors_by_specialization(
            specialization=specialization,
            active_only=active_only
        )
        
        return {
            "success": True,
            "doctors": doctors,
            "specialization": specialization,
            "count": len(doctors)
        }
    
    def _get_doctor_statistics(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get doctor statistics"""
        doctor_id = data.get('doctor_id')
        if not doctor_id:
            return {"success": False, "error": "doctor_id is required"}
        
        date_from = None
        date_to = None
        
        if data.get('date_from'):
            date_from = datetime.fromisoformat(data['date_from']).date()
        if data.get('date_to'):
            date_to = datetime.fromisoformat(data['date_to']).date()
        
        return self.doctor_helper.get_doctor_statistics(
            doctor_id=doctor_id,
            date_from=date_from,
            date_to=date_to
        )
