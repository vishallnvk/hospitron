"""
Appointment Processor for Hospital Management System
Handles appointment-related operations and business logic.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, date

from sync_processors.base_processor import BaseProcessor
from helpers.app_logic_helpers.appointment_helper import AppointmentHelper
from helpers.common_helper.auth_context import get_current_user_context


class AppointmentProcessor(BaseProcessor):
    """
    Processor for appointment-related operations.
    Handles CRUD operations, scheduling, and appointment management.
    """
    
    def __init__(self):
        """Initialize the appointment processor"""
        super().__init__()
        self.appointment_helper = AppointmentHelper()
    
    def get_processor_name(self) -> str:
        """Get the name of this processor"""
        return "appointment_processor"
    
    def get_supported_operations(self) -> List[str]:
        """Get list of operations this processor supports"""
        return [
            "create_appointment",
            "get_appointment",
            "update_appointment",
            "cancel_appointment",
            "get_doctor_appointments",
            "get_patient_appointments",
            "get_daily_appointments",
            "get_available_time_slots"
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
            if operation == "create_appointment":
                response = self._create_appointment(data, user_id)
            elif operation == "get_appointment":
                response = self._get_appointment(data)
            elif operation == "update_appointment":
                response = self._update_appointment(data, user_id)
            elif operation == "cancel_appointment":
                response = self._cancel_appointment(data, user_id)
            elif operation == "get_doctor_appointments":
                response = self._get_doctor_appointments(data)
            elif operation == "get_patient_appointments":
                response = self._get_patient_appointments(data)
            elif operation == "get_daily_appointments":
                response = self._get_daily_appointments(data)
            elif operation == "get_available_time_slots":
                response = self._get_available_time_slots(data)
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
    
    def _create_appointment(self, data: Dict[str, Any], created_by: str) -> Dict[str, Any]:
        """Create a new appointment"""
        return self.appointment_helper.create_appointment(data, created_by=created_by)
    
    def _get_appointment(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get an appointment by ID"""
        appointment_id = data.get('appointment_id')
        if not appointment_id:
            return {"success": False, "error": "appointment_id is required"}
        
        appointment = self.appointment_helper.get_appointment_by_id(appointment_id)
        if appointment:
            return {"success": True, "appointment": appointment}
        else:
            return {"success": False, "error": "Appointment not found"}
    
    def _update_appointment(self, data: Dict[str, Any], updated_by: str) -> Dict[str, Any]:
        """Update an appointment"""
        appointment_id = data.get('appointment_id')
        if not appointment_id:
            return {"success": False, "error": "appointment_id is required"}
        
        updates = {k: v for k, v in data.items() if k != 'appointment_id'}
        return self.appointment_helper.update_appointment(appointment_id, updates, updated_by=updated_by)
    
    def _cancel_appointment(self, data: Dict[str, Any], cancelled_by: str) -> Dict[str, Any]:
        """Cancel an appointment"""
        appointment_id = data.get('appointment_id')
        if not appointment_id:
            return {"success": False, "error": "appointment_id is required"}
        
        cancellation_reason = data.get('cancellation_reason', 'Cancelled by user')
        
        return self.appointment_helper.cancel_appointment(
            appointment_id=appointment_id,
            cancellation_reason=cancellation_reason,
            cancelled_by=cancelled_by
        )
    
    def _get_doctor_appointments(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get appointments for a doctor"""
        doctor_id = data.get('doctor_id')
        if not doctor_id:
            return {"success": False, "error": "doctor_id is required"}
        
        date_from = None
        date_to = None
        
        if data.get('date_from'):
            date_from = datetime.fromisoformat(data['date_from']).date()
        if data.get('date_to'):
            date_to = datetime.fromisoformat(data['date_to']).date()
        
        status_filter = data.get('status_filter')
        
        return self.appointment_helper.get_doctor_appointments(
            doctor_id=doctor_id,
            date_from=date_from,
            date_to=date_to,
            status_filter=status_filter
        )
    
    def _get_patient_appointments(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get appointments for a patient"""
        patient_id = data.get('patient_id')
        if not patient_id:
            return {"success": False, "error": "patient_id is required"}
        
        status_filter = data.get('status_filter')
        
        return self.appointment_helper.get_patient_appointments(
            patient_id=patient_id,
            status_filter=status_filter
        )
    
    def _get_daily_appointments(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get all appointments for a specific date"""
        target_date_str = data.get('target_date')
        if not target_date_str:
            return {"success": False, "error": "target_date is required"}
        
        target_date = datetime.fromisoformat(target_date_str).date()
        doctor_id = data.get('doctor_id')  # Optional filter
        
        return self.appointment_helper.get_daily_appointments(
            target_date=target_date,
            doctor_id=doctor_id
        )
    
    def _get_available_time_slots(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get available time slots for a doctor on a specific date"""
        doctor_id = data.get('doctor_id')
        if not doctor_id:
            return {"success": False, "error": "doctor_id is required"}
        
        target_date_str = data.get('target_date')
        if not target_date_str:
            return {"success": False, "error": "target_date is required"}
        
        target_date = datetime.fromisoformat(target_date_str).date()
        slot_duration = data.get('slot_duration', 30)
        
        return self.appointment_helper.get_available_time_slots(
            doctor_id=doctor_id,
            target_date=target_date,
            slot_duration=slot_duration
        )
