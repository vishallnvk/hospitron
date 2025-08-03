"""
Doctor Helper for Hospital Management System
Provides business logic and data access operations for doctor management.
"""

import uuid
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date, time, timedelta
from dataclasses import asdict

from helpers.common_helper.logger_helper import LoggerHelper
from helpers.common_helper.database_operation_wrapper import database_operation_wrapper
from helpers.aws_service_helpers.dynamodb_helper import DynamoDBHelper
from helpers.aws_service_helpers.rds_helper import RDSHelper, DatabaseConfig
from models.doctor_model import Doctor, DoctorStatus, Specialization, DayOfWeek, WorkingHours, Qualification, Experience
from models.appointment_model import Appointment, AppointmentStatus
from config.hospital_config import HospitalConfig


class DoctorHelper:
    """
    Helper class for doctor-related business operations.
    Handles CRUD operations, schedule management, and business logic.
    """
    
    def __init__(self, dynamodb_helper: Optional[DynamoDBHelper] = None, rds_helper: Optional[RDSHelper] = None):
        """
        Initialize doctor helper with database connections
        
        Args:
            dynamodb_helper: DynamoDB helper instance
            rds_helper: RDS helper instance (optional, for relational data)
        """
        self.dynamodb_helper = dynamodb_helper or DynamoDBHelper()
        self.rds_helper = rds_helper
        self.logger = LoggerHelper.get_logger(__name__)
        self.hospital_config = HospitalConfig()
        
        # Table configuration
        self.doctors_table = self.hospital_config.DOCTORS_TABLE_NAME
        self.appointments_table = self.hospital_config.APPOINTMENTS_TABLE_NAME
    
    @database_operation_wrapper
    def create_doctor(self, doctor_data: Dict[str, Any], created_by: str = "system") -> Dict[str, Any]:
        """
        Create a new doctor record
        
        Args:
            doctor_data: Doctor information dictionary
            created_by: User who created the record
            
        Returns:
            Created doctor data with success status
            
        Raises:
            ValueError: If required data is missing or invalid
        """
        try:
            # Generate unique doctor ID if not provided
            if 'doctor_id' not in doctor_data or not doctor_data['doctor_id']:
                doctor_data['doctor_id'] = f"DOC-{uuid.uuid4().hex[:8].upper()}"
            
            # Set system fields
            doctor_data['created_by'] = created_by
            doctor_data['created_at'] = datetime.now()
            doctor_data['updated_at'] = datetime.now()
            
            # Create doctor object for validation
            doctor = Doctor(**doctor_data)
            
            # Check for duplicate medical license number
            if self._is_medical_license_duplicate(doctor.medical_license_number, doctor.doctor_id):
                raise ValueError(f"Medical license number {doctor.medical_license_number} already exists")
            
            # Check for duplicate employee ID
            if self._is_employee_id_duplicate(doctor.employee_id, doctor.doctor_id):
                raise ValueError(f"Employee ID {doctor.employee_id} already exists")
            
            # Convert to dictionary for storage
            doctor_dict = doctor.to_dict()
            
            # Store in DynamoDB
            self.dynamodb_helper.put_item(self.doctors_table, doctor_dict)
            
            self.logger.info(f"Created doctor: {doctor.doctor_id} - {doctor.full_name}")
            
            return {
                "success": True,
                "message": "Doctor created successfully",
                "doctor": doctor_dict,
                "doctor_id": doctor.doctor_id
            }
            
        except Exception as e:
            self.logger.error(f"Error creating doctor: {str(e)}")
            raise ValueError(f"Failed to create doctor: {str(e)}")
    
    @database_operation_wrapper
    def get_doctor_by_id(self, doctor_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a doctor by ID
        
        Args:
            doctor_id: Doctor's unique identifier
            
        Returns:
            Doctor data dictionary or None if not found
        """
        try:
            result = self.dynamodb_helper.get_item(
                self.doctors_table,
                key={"doctor_id": doctor_id}
            )
            
            if result:
                self.logger.debug(f"Retrieved doctor: {doctor_id}")
                return result
            else:
                self.logger.warning(f"Doctor not found: {doctor_id}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error retrieving doctor {doctor_id}: {str(e)}")
            raise ValueError(f"Failed to retrieve doctor: {str(e)}")
    
    @database_operation_wrapper
    def update_doctor(self, doctor_id: str, updates: Dict[str, Any], updated_by: str = "system") -> Dict[str, Any]:
        """
        Update an existing doctor record
        
        Args:
            doctor_id: Doctor's unique identifier
            updates: Dictionary of fields to update
            updated_by: User who updated the record
            
        Returns:
            Updated doctor data with success status
        """
        try:
            # Get existing doctor
            existing_doctor = self.get_doctor_by_id(doctor_id)
            if not existing_doctor:
                raise ValueError(f"Doctor not found: {doctor_id}")
            
            # Merge updates with existing data
            updated_data = {**existing_doctor, **updates}
            updated_data['updated_at'] = datetime.now()
            updated_data['updated_by'] = updated_by
            
            # Validate updated data
            doctor = Doctor.from_dict(updated_data)
            
            # Check for duplicate medical license (if being updated)
            if 'medical_license_number' in updates:
                if self._is_medical_license_duplicate(doctor.medical_license_number, doctor_id):
                    raise ValueError(f"Medical license number {doctor.medical_license_number} already exists")
            
            # Check for duplicate employee ID (if being updated)
            if 'employee_id' in updates:
                if self._is_employee_id_duplicate(doctor.employee_id, doctor_id):
                    raise ValueError(f"Employee ID {doctor.employee_id} already exists")
            
            # Convert to dictionary for storage
            doctor_dict = doctor.to_dict()
            
            # Update in DynamoDB
            self.dynamodb_helper.put_item(self.doctors_table, doctor_dict)
            
            self.logger.info(f"Updated doctor: {doctor_id} - {doctor.full_name}")
            
            return {
                "success": True,
                "message": "Doctor updated successfully",
                "doctor": doctor_dict
            }
            
        except Exception as e:
            self.logger.error(f"Error updating doctor {doctor_id}: {str(e)}")
            raise ValueError(f"Failed to update doctor: {str(e)}")
    
    @database_operation_wrapper
    def delete_doctor(self, doctor_id: str, deleted_by: str = "system") -> Dict[str, Any]:
        """
        Soft delete a doctor (mark as inactive)
        
        Args:
            doctor_id: Doctor's unique identifier
            deleted_by: User who deleted the record
            
        Returns:
            Success status with message
        """
        try:
            # Check if doctor has active appointments
            if self._has_active_appointments(doctor_id):
                raise ValueError("Cannot delete doctor with active appointments")
            
            # Soft delete by updating status
            result = self.update_doctor(
                doctor_id,
                {
                    'status': DoctorStatus.INACTIVE.value,
                    'termination_date': date.today().isoformat(),
                    'deleted_by': deleted_by
                },
                updated_by=deleted_by
            )
            
            self.logger.info(f"Soft deleted doctor: {doctor_id}")
            
            return {
                "success": True,
                "message": "Doctor deleted successfully"
            }
            
        except Exception as e:
            self.logger.error(f"Error deleting doctor {doctor_id}: {str(e)}")
            raise ValueError(f"Failed to delete doctor: {str(e)}")
    
    @database_operation_wrapper
    def list_doctors(self, filters: Optional[Dict[str, Any]] = None, 
                    page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        """
        List doctors with optional filtering and pagination
        
        Args:
            filters: Optional filters (status, department, specialization, etc.)
            page: Page number (1-based)
            page_size: Number of items per page
            
        Returns:
            Paginated list of doctors with metadata
        """
        try:
            # Build filter expression
            filter_expression = None
            expression_attribute_values = {}
            
            if filters:
                filter_conditions = []
                
                if 'status' in filters:
                    filter_conditions.append('#status = :status')
                    expression_attribute_values[':status'] = filters['status']
                
                if 'department' in filters:
                    filter_conditions.append('department = :department')
                    expression_attribute_values[':department'] = filters['department']
                
                if 'primary_specialization' in filters:
                    filter_conditions.append('primary_specialization = :specialization')
                    expression_attribute_values[':specialization'] = filters['primary_specialization']
                
                if 'is_active' in filters:
                    filter_conditions.append('is_active = :is_active')
                    expression_attribute_values[':is_active'] = filters['is_active']
                
                if filter_conditions:
                    filter_expression = ' AND '.join(filter_conditions)
            
            # Scan with pagination
            scan_params = {
                'limit': page_size,
                'filter_expression': filter_expression,
                'expression_attribute_values': expression_attribute_values if expression_attribute_values else None,
                'expression_attribute_names': {'#status': 'status'} if 'status' in (filters or {}) else None
            }
            
            # Handle pagination
            if page > 1:
                # This is a simplified pagination - in production you'd use LastEvaluatedKey
                scan_params['limit'] = page_size * page
            
            results = self.dynamodb_helper.scan_table(self.doctors_table, **scan_params)
            
            # Extract items and apply client-side pagination if needed
            items = results.get('Items', [])
            total_count = len(items)
            
            if page > 1:
                start_idx = (page - 1) * page_size
                end_idx = start_idx + page_size
                items = items[start_idx:end_idx]
            
            # Calculate pagination metadata
            total_pages = (total_count + page_size - 1) // page_size
            
            self.logger.debug(f"Listed {len(items)} doctors (page {page}/{total_pages})")
            
            return {
                "success": True,
                "doctors": items,
                "pagination": {
                    "current_page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_pages": total_pages,
                    "has_next": page < total_pages,
                    "has_previous": page > 1
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error listing doctors: {str(e)}")
            raise ValueError(f"Failed to list doctors: {str(e)}")
    
    @database_operation_wrapper
    def search_doctors(self, search_term: str, search_fields: Optional[List[str]] = None,
                      page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        """
        Search for doctors by name, specialization, or other criteria
        
        Args:
            search_term: Term to search for
            search_fields: Fields to search in (default: name, specialization)
            page: Page number
            page_size: Number of items per page
            
        Returns:
            Search results with pagination
        """
        try:
            search_fields = search_fields or ['full_name', 'primary_specialization', 'department']
            
            # Build search filter expression
            filter_conditions = []
            expression_attribute_values = {':search_term': search_term.lower()}
            
            for field in search_fields:
                filter_conditions.append(f'contains(lower({field}), :search_term)')
            
            filter_expression = ' OR '.join(filter_conditions) if filter_conditions else None
            
            # Scan with search filter
            results = self.dynamodb_helper.scan_table(
                self.doctors_table,
                filter_expression=filter_expression,
                expression_attribute_values=expression_attribute_values,
                limit=page_size * page  # Simplified pagination
            )
            
            items = results.get('Items', [])
            
            # Apply client-side pagination
            if page > 1:
                start_idx = (page - 1) * page_size
                end_idx = start_idx + page_size
                items = items[start_idx:end_idx]
            
            total_count = len(items)
            total_pages = (total_count + page_size - 1) // page_size
            
            self.logger.debug(f"Search found {len(items)} doctors for term: {search_term}")
            
            return {
                "success": True,
                "doctors": items,
                "search_term": search_term,
                "pagination": {
                    "current_page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_pages": total_pages,
                    "has_next": page < total_pages,
                    "has_previous": page > 1
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error searching doctors: {str(e)}")
            raise ValueError(f"Failed to search doctors: {str(e)}")
    
    @database_operation_wrapper
    def get_doctor_schedule(self, doctor_id: str, date_from: Optional[date] = None, 
                           date_to: Optional[date] = None) -> Dict[str, Any]:
        """
        Get doctor's schedule including working hours and appointments
        
        Args:
            doctor_id: Doctor's unique identifier
            date_from: Start date for schedule (default: today)
            date_to: End date for schedule (default: 7 days from start)
            
        Returns:
            Doctor's schedule with working hours and appointments
        """
        try:
            # Get doctor information
            doctor_data = self.get_doctor_by_id(doctor_id)
            if not doctor_data:
                raise ValueError(f"Doctor not found: {doctor_id}")
            
            doctor = Doctor.from_dict(doctor_data)
            
            # Set default date range if not provided
            if not date_from:
                date_from = date.today()
            if not date_to:
                date_to = date_from + timedelta(days=7)
            
            # Get appointments for the date range
            appointments = self._get_doctor_appointments(doctor_id, date_from, date_to)
            
            # Build schedule for each day
            schedule = []
            current_date = date_from
            
            while current_date <= date_to:
                day_of_week = DayOfWeek(current_date.strftime('%A'))
                working_hours = doctor.get_working_hours_for_day(day_of_week)
                
                day_appointments = [
                    apt for apt in appointments 
                    if apt.get('appointment_date') == current_date.isoformat()
                ]
                
                schedule.append({
                    'date': current_date.isoformat(),
                    'day_of_week': day_of_week.value,
                    'is_working_day': working_hours is not None and working_hours.is_available,
                    'working_hours': {
                        'start_time': working_hours.start_time.isoformat() if working_hours else None,
                        'end_time': working_hours.end_time.isoformat() if working_hours else None,
                        'is_available': working_hours.is_available if working_hours else False
                    } if working_hours else None,
                    'appointments': day_appointments,
                    'appointment_count': len(day_appointments)
                })
                
                current_date += timedelta(days=1)
            
            self.logger.debug(f"Retrieved schedule for doctor {doctor_id} from {date_from} to {date_to}")
            
            return {
                "success": True,
                "doctor": {
                    "doctor_id": doctor.doctor_id,
                    "full_name": doctor.full_name,
                    "department": doctor.department,
                    "primary_specialization": doctor.primary_specialization.value
                },
                "schedule": schedule,
                "date_from": date_from.isoformat(),
                "date_to": date_to.isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting doctor schedule: {str(e)}")
            raise ValueError(f"Failed to get doctor schedule: {str(e)}")
    
    @database_operation_wrapper
    def update_doctor_working_hours(self, doctor_id: str, working_hours: List[Dict[str, Any]], 
                                   updated_by: str = "system") -> Dict[str, Any]:
        """
        Update doctor's working hours
        
        Args:
            doctor_id: Doctor's unique identifier
            working_hours: List of working hour dictionaries
            updated_by: User who updated the schedule
            
        Returns:
            Success status with updated working hours
        """
        try:
            # Get existing doctor
            doctor_data = self.get_doctor_by_id(doctor_id)
            if not doctor_data:
                raise ValueError(f"Doctor not found: {doctor_id}")
            
            # Convert working hours to proper format
            formatted_hours = []
            for wh in working_hours:
                working_hour = WorkingHours(
                    day=DayOfWeek(wh['day']),
                    start_time=datetime.fromisoformat(wh['start_time']).time(),
                    end_time=datetime.fromisoformat(wh['end_time']).time(),
                    is_available=wh.get('is_available', True)
                )
                formatted_hours.append(working_hour)
            
            # Update doctor with new working hours
            result = self.update_doctor(
                doctor_id,
                {'working_hours': formatted_hours},
                updated_by=updated_by
            )
            
            self.logger.info(f"Updated working hours for doctor: {doctor_id}")
            
            return {
                "success": True,
                "message": "Working hours updated successfully",
                "working_hours": [wh.__dict__ for wh in formatted_hours]
            }
            
        except Exception as e:
            self.logger.error(f"Error updating doctor working hours: {str(e)}")
            raise ValueError(f"Failed to update working hours: {str(e)}")
    
    def _is_medical_license_duplicate(self, medical_license_number: str, exclude_doctor_id: Optional[str] = None) -> bool:
        """Check if medical license number already exists"""
        try:
            results = self.dynamodb_helper.scan_table(
                self.doctors_table,
                filter_expression="medical_license_number = :license",
                expression_attribute_values={':license': medical_license_number}
            )
            
            items = results.get('Items', [])
            if exclude_doctor_id:
                items = [item for item in items if item.get('doctor_id') != exclude_doctor_id]
            
            return len(items) > 0
            
        except Exception:
            return False
    
    def _is_employee_id_duplicate(self, employee_id: str, exclude_doctor_id: Optional[str] = None) -> bool:
        """Check if employee ID already exists"""
        try:
            results = self.dynamodb_helper.scan_table(
                self.doctors_table,
                filter_expression="employee_id = :emp_id",
                expression_attribute_values={':emp_id': employee_id}
            )
            
            items = results.get('Items', [])
            if exclude_doctor_id:
                items = [item for item in items if item.get('doctor_id') != exclude_doctor_id]
            
            return len(items) > 0
            
        except Exception:
            return False
    
    def _has_active_appointments(self, doctor_id: str) -> bool:
        """Check if doctor has active appointments"""
        try:
            # Check for appointments that are not completed or cancelled
            results = self.dynamodb_helper.scan_table(
                self.appointments_table,
                filter_expression="doctor_id = :doctor_id AND #status NOT IN (:completed, :cancelled)",
                expression_attribute_names={'#status': 'status'},
                expression_attribute_values={
                    ':doctor_id': doctor_id,
                    ':completed': AppointmentStatus.COMPLETED.value,
                    ':cancelled': AppointmentStatus.CANCELLED.value
                }
            )
            
            return len(results.get('Items', [])) > 0
            
        except Exception:
            return False
    
    def _get_doctor_appointments(self, doctor_id: str, date_from: date, date_to: date) -> List[Dict[str, Any]]:
        """Get doctor's appointments for a date range"""
        try:
            results = self.dynamodb_helper.scan_table(
                self.appointments_table,
                filter_expression="doctor_id = :doctor_id AND appointment_date BETWEEN :date_from AND :date_to",
                expression_attribute_values={
                    ':doctor_id': doctor_id,
                    ':date_from': date_from.isoformat(),
                    ':date_to': date_to.isoformat()
                }
            )
            
            return results.get('Items', [])
            
        except Exception as e:
            self.logger.warning(f"Error getting doctor appointments: {str(e)}")
            return []
    
    @database_operation_wrapper
    def get_doctors_by_specialization(self, specialization: str, active_only: bool = True) -> List[Dict[str, Any]]:
        """
        Get doctors by specialization
        
        Args:
            specialization: Specialization to filter by
            active_only: Whether to include only active doctors
            
        Returns:
            List of doctors with the specified specialization
        """
        try:
            filter_conditions = ["primary_specialization = :specialization"]
            expression_attribute_values = {':specialization': specialization}
            
            if active_only:
                filter_conditions.append('is_active = :is_active')
                expression_attribute_values[':is_active'] = True
            
            results = self.dynamodb_helper.scan_table(
                self.doctors_table,
                filter_expression=' AND '.join(filter_conditions),
                expression_attribute_values=expression_attribute_values
            )
            
            doctors = results.get('Items', [])
            self.logger.debug(f"Found {len(doctors)} doctors with specialization: {specialization}")
            
            return doctors
            
        except Exception as e:
            self.logger.error(f"Error getting doctors by specialization: {str(e)}")
            raise ValueError(f"Failed to get doctors by specialization: {str(e)}")
    
    @database_operation_wrapper
    def get_doctor_statistics(self, doctor_id: str, date_from: Optional[date] = None, 
                             date_to: Optional[date] = None) -> Dict[str, Any]:
        """
        Get doctor statistics and metrics
        
        Args:
            doctor_id: Doctor's unique identifier
            date_from: Start date for statistics (default: last 30 days)
            date_to: End date for statistics (default: today)
            
        Returns:
            Dictionary with doctor statistics
        """
        try:
            # Set default date range
            if not date_to:
                date_to = date.today()
            if not date_from:
                date_from = date_to - timedelta(days=30)
            
            # Get doctor information
            doctor_data = self.get_doctor_by_id(doctor_id)
            if not doctor_data:
                raise ValueError(f"Doctor not found: {doctor_id}")
            
            # Get appointments for the period
            appointments = self._get_doctor_appointments(doctor_id, date_from, date_to)
            
            # Calculate statistics
            total_appointments = len(appointments)
            completed_appointments = len([apt for apt in appointments 
                                        if apt.get('status') == AppointmentStatus.COMPLETED.value])
            cancelled_appointments = len([apt for apt in appointments 
                                        if apt.get('status') == AppointmentStatus.CANCELLED.value])
            no_show_appointments = len([apt for apt in appointments 
                                      if apt.get('status') == AppointmentStatus.NO_SHOW.value])
            
            completion_rate = (completed_appointments / total_appointments * 100) if total_appointments > 0 else 0
            
            statistics = {
                "doctor_id": doctor_id,
                "doctor_name": doctor_data.get('full_name'),
                "period": {
                    "from": date_from.isoformat(),
                    "to": date_to.isoformat()
                },
                "appointments": {
                    "total": total_appointments,
                    "completed": completed_appointments,
                    "cancelled": cancelled_appointments,
                    "no_show": no_show_appointments,
                    "completion_rate": round(completion_rate, 2)
                },
                "daily_average": round(total_appointments / ((date_to - date_from).days + 1), 2)
            }
            
            self.logger.debug(f"Generated statistics for doctor: {doctor_id}")
            
            return {
                "success": True,
                "statistics": statistics
            }
            
        except Exception as e:
            self.logger.error(f"Error getting doctor statistics: {str(e)}")
            raise ValueError(f"Failed to get doctor statistics: {str(e)}")
