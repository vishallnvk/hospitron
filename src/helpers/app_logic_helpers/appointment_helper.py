"""
Appointment Helper for Hospital Management System
Provides business logic and data access operations for appointment management.
"""

import uuid
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date, time, timedelta
from dataclasses import asdict

from helpers.common_helper.logger_helper import LoggerHelper
from helpers.common_helper.database_operation_wrapper import database_operation_wrapper
from helpers.aws_service_helpers.dynamodb_helper import DynamoDBHelper
from models.appointment_model import Appointment, AppointmentStatus, AppointmentType
from models.doctor_model import Doctor
from models.patient_model import Patient
from config.hospital_config import HospitalConfig


class AppointmentHelper:
    """
    Helper class for appointment-related business operations.
    Handles CRUD operations, scheduling, and business logic.
    """
    
    def __init__(self, dynamodb_helper: Optional[DynamoDBHelper] = None):
        """
        Initialize appointment helper with database connections
        
        Args:
            dynamodb_helper: DynamoDB helper instance
        """
        self.dynamodb_helper = dynamodb_helper or DynamoDBHelper()
        self.logger = LoggerHelper.get_logger(__name__)
        self.hospital_config = HospitalConfig()
        
        # Table configuration
        self.appointments_table = self.hospital_config.APPOINTMENTS_TABLE_NAME
        self.doctors_table = self.hospital_config.DOCTORS_TABLE_NAME
        self.patients_table = self.hospital_config.PATIENTS_TABLE_NAME
    
    @database_operation_wrapper
    def create_appointment(self, appointment_data: Dict[str, Any], created_by: str = "system") -> Dict[str, Any]:
        """
        Create a new appointment
        
        Args:
            appointment_data: Appointment information dictionary
            created_by: User who created the record
            
        Returns:
            Created appointment data with success status
        """
        try:
            # Generate unique appointment ID if not provided
            if 'appointment_id' not in appointment_data or not appointment_data['appointment_id']:
                appointment_data['appointment_id'] = f"APT-{uuid.uuid4().hex[:8].upper()}"
            
            # Set system fields
            appointment_data['created_by'] = created_by
            appointment_data['created_at'] = datetime.now()
            appointment_data['updated_at'] = datetime.now()
            appointment_data['status'] = appointment_data.get('status', AppointmentStatus.SCHEDULED.value)
            
            # Create appointment object for validation
            appointment = Appointment(**appointment_data)
            
            # Validate doctor exists and is available
            self._validate_doctor_availability(appointment.doctor_id, appointment.appointment_date, appointment.appointment_time)
            
            # Validate patient exists
            self._validate_patient_exists(appointment.patient_id)
            
            # Check for scheduling conflicts
            if self._has_scheduling_conflict(appointment.doctor_id, appointment.appointment_date, appointment.appointment_time, appointment.duration_minutes):
                raise ValueError("Doctor has a scheduling conflict at the requested time")
            
            # Convert to dictionary for storage
            appointment_dict = appointment.to_dict()
            
            # Store in DynamoDB
            self.dynamodb_helper.put_item(self.appointments_table, appointment_dict)
            
            self.logger.info(f"Created appointment: {appointment.appointment_id} for doctor {appointment.doctor_id}")
            
            return {
                "success": True,
                "message": "Appointment created successfully",
                "appointment": appointment_dict,
                "appointment_id": appointment.appointment_id
            }
            
        except Exception as e:
            self.logger.error(f"Error creating appointment: {str(e)}")
            raise ValueError(f"Failed to create appointment: {str(e)}")
    
    @database_operation_wrapper
    def get_appointment_by_id(self, appointment_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve an appointment by ID
        
        Args:
            appointment_id: Appointment's unique identifier
            
        Returns:
            Appointment data dictionary or None if not found
        """
        try:
            result = self.dynamodb_helper.get_item(
                self.appointments_table,
                key={"appointment_id": appointment_id}
            )
            
            if result:
                self.logger.debug(f"Retrieved appointment: {appointment_id}")
                return result
            else:
                self.logger.warning(f"Appointment not found: {appointment_id}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error retrieving appointment {appointment_id}: {str(e)}")
            raise ValueError(f"Failed to retrieve appointment: {str(e)}")
    
    @database_operation_wrapper
    def update_appointment(self, appointment_id: str, updates: Dict[str, Any], updated_by: str = "system") -> Dict[str, Any]:
        """
        Update an existing appointment
        
        Args:
            appointment_id: Appointment's unique identifier
            updates: Dictionary of fields to update
            updated_by: User who updated the record
            
        Returns:
            Updated appointment data with success status
        """
        try:
            # Get existing appointment
            existing_appointment = self.get_appointment_by_id(appointment_id)
            if not existing_appointment:
                raise ValueError(f"Appointment not found: {appointment_id}")
            
            # Merge updates with existing data
            updated_data = {**existing_appointment, **updates}
            updated_data['updated_at'] = datetime.now()
            updated_data['updated_by'] = updated_by
            
            # Validate updated data
            appointment = Appointment.from_dict(updated_data)
            
            # If time/date is being changed, check for conflicts
            if 'appointment_date' in updates or 'appointment_time' in updates or 'duration_minutes' in updates:
                if self._has_scheduling_conflict(
                    appointment.doctor_id, 
                    appointment.appointment_date, 
                    appointment.appointment_time, 
                    appointment.duration_minutes,
                    exclude_appointment_id=appointment_id
                ):
                    raise ValueError("Doctor has a scheduling conflict at the requested time")
            
            # Convert to dictionary for storage
            appointment_dict = appointment.to_dict()
            
            # Update in DynamoDB
            self.dynamodb_helper.put_item(self.appointments_table, appointment_dict)
            
            self.logger.info(f"Updated appointment: {appointment_id}")
            
            return {
                "success": True,
                "message": "Appointment updated successfully",
                "appointment": appointment_dict
            }
            
        except Exception as e:
            self.logger.error(f"Error updating appointment {appointment_id}: {str(e)}")
            raise ValueError(f"Failed to update appointment: {str(e)}")
    
    @database_operation_wrapper
    def cancel_appointment(self, appointment_id: str, cancellation_reason: str, cancelled_by: str = "system") -> Dict[str, Any]:
        """
        Cancel an appointment
        
        Args:
            appointment_id: Appointment's unique identifier
            cancellation_reason: Reason for cancellation
            cancelled_by: User who cancelled the appointment
            
        Returns:
            Success status with message
        """
        try:
            result = self.update_appointment(
                appointment_id,
                {
                    'status': AppointmentStatus.CANCELLED.value,
                    'cancellation_reason': cancellation_reason,
                    'cancelled_by': cancelled_by,
                    'cancelled_at': datetime.now()
                },
                updated_by=cancelled_by
            )
            
            self.logger.info(f"Cancelled appointment: {appointment_id}")
            
            return {
                "success": True,
                "message": "Appointment cancelled successfully"
            }
            
        except Exception as e:
            self.logger.error(f"Error cancelling appointment {appointment_id}: {str(e)}")
            raise ValueError(f"Failed to cancel appointment: {str(e)}")
    
    @database_operation_wrapper
    def get_doctor_appointments(self, doctor_id: str, date_from: Optional[date] = None, 
                               date_to: Optional[date] = None, status_filter: Optional[str] = None) -> Dict[str, Any]:
        """
        Get appointments for a specific doctor
        
        Args:
            doctor_id: Doctor's unique identifier
            date_from: Start date filter
            date_to: End date filter
            status_filter: Status filter
            
        Returns:
            List of doctor's appointments
        """
        try:
            # Build filter expression
            filter_conditions = ["doctor_id = :doctor_id"]
            expression_attribute_values = {':doctor_id': doctor_id}
            
            if date_from and date_to:
                filter_conditions.append("appointment_date BETWEEN :date_from AND :date_to")
                expression_attribute_values[':date_from'] = date_from.isoformat()
                expression_attribute_values[':date_to'] = date_to.isoformat()
            elif date_from:
                filter_conditions.append("appointment_date >= :date_from")
                expression_attribute_values[':date_from'] = date_from.isoformat()
            elif date_to:
                filter_conditions.append("appointment_date <= :date_to")
                expression_attribute_values[':date_to'] = date_to.isoformat()
            
            if status_filter:
                filter_conditions.append("#status = :status")
                expression_attribute_values[':status'] = status_filter
            
            # Scan with filters
            scan_params = {
                'filter_expression': ' AND '.join(filter_conditions),
                'expression_attribute_values': expression_attribute_values
            }
            
            if status_filter:
                scan_params['expression_attribute_names'] = {'#status': 'status'}
            
            results = self.dynamodb_helper.scan_table(self.appointments_table, **scan_params)
            appointments = results.get('Items', [])
            
            # Sort by date and time
            appointments.sort(key=lambda x: (x.get('appointment_date', ''), x.get('appointment_time', '')))
            
            self.logger.debug(f"Retrieved {len(appointments)} appointments for doctor: {doctor_id}")
            
            return {
                "success": True,
                "appointments": appointments,
                "doctor_id": doctor_id,
                "count": len(appointments)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting doctor appointments: {str(e)}")
            raise ValueError(f"Failed to get doctor appointments: {str(e)}")
    
    @database_operation_wrapper
    def get_patient_appointments(self, patient_id: str, status_filter: Optional[str] = None) -> Dict[str, Any]:
        """
        Get appointments for a specific patient
        
        Args:
            patient_id: Patient's unique identifier
            status_filter: Status filter
            
        Returns:
            List of patient's appointments
        """
        try:
            # Build filter expression
            filter_conditions = ["patient_id = :patient_id"]
            expression_attribute_values = {':patient_id': patient_id}
            
            if status_filter:
                filter_conditions.append("#status = :status")
                expression_attribute_values[':status'] = status_filter
            
            # Scan with filters
            scan_params = {
                'filter_expression': ' AND '.join(filter_conditions),
                'expression_attribute_values': expression_attribute_values
            }
            
            if status_filter:
                scan_params['expression_attribute_names'] = {'#status': 'status'}
            
            results = self.dynamodb_helper.scan_table(self.appointments_table, **scan_params)
            appointments = results.get('Items', [])
            
            # Sort by date and time (most recent first)
            appointments.sort(key=lambda x: (x.get('appointment_date', ''), x.get('appointment_time', '')), reverse=True)
            
            self.logger.debug(f"Retrieved {len(appointments)} appointments for patient: {patient_id}")
            
            return {
                "success": True,
                "appointments": appointments,
                "patient_id": patient_id,
                "count": len(appointments)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting patient appointments: {str(e)}")
            raise ValueError(f"Failed to get patient appointments: {str(e)}")
    
    @database_operation_wrapper
    def get_daily_appointments(self, target_date: date, doctor_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get all appointments for a specific date
        
        Args:
            target_date: Date to get appointments for
            doctor_id: Optional doctor filter
            
        Returns:
            List of appointments for the date
        """
        try:
            # Build filter expression
            filter_conditions = ["appointment_date = :target_date"]
            expression_attribute_values = {':target_date': target_date.isoformat()}
            
            if doctor_id:
                filter_conditions.append("doctor_id = :doctor_id")
                expression_attribute_values[':doctor_id'] = doctor_id
            
            results = self.dynamodb_helper.scan_table(
                self.appointments_table,
                filter_expression=' AND '.join(filter_conditions),
                expression_attribute_values=expression_attribute_values
            )
            
            appointments = results.get('Items', [])
            
            # Sort by appointment time
            appointments.sort(key=lambda x: x.get('appointment_time', ''))
            
            self.logger.debug(f"Retrieved {len(appointments)} appointments for date: {target_date}")
            
            return {
                "success": True,
                "appointments": appointments,
                "date": target_date.isoformat(),
                "count": len(appointments)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting daily appointments: {str(e)}")
            raise ValueError(f"Failed to get daily appointments: {str(e)}")
    
    def _validate_doctor_availability(self, doctor_id: str, appointment_date: date, appointment_time: time):
        """Validate that doctor exists and is available"""
        try:
            doctor_result = self.dynamodb_helper.get_item(
                self.doctors_table,
                key={"doctor_id": doctor_id}
            )
            
            if not doctor_result:
                raise ValueError(f"Doctor not found: {doctor_id}")
            
            doctor = Doctor.from_dict(doctor_result)
            
            if not doctor.is_active:
                raise ValueError(f"Doctor is not active: {doctor_id}")
            
            # Check if doctor works on this day
            day_of_week = appointment_date.strftime('%A')
            working_hours = doctor.get_working_hours_for_day(day_of_week)
            
            if not working_hours or not working_hours.is_available:
                raise ValueError(f"Doctor is not available on {day_of_week}")
            
            # Check if appointment time is within working hours
            if not (working_hours.start_time <= appointment_time <= working_hours.end_time):
                raise ValueError(f"Appointment time {appointment_time} is outside working hours ({working_hours.start_time} - {working_hours.end_time})")
                
        except Exception as e:
            if "Doctor not found" in str(e) or "Doctor is not active" in str(e) or "not available" in str(e):
                raise
            else:
                raise ValueError(f"Error validating doctor availability: {str(e)}")
    
    def _validate_patient_exists(self, patient_id: str):
        """Validate that patient exists"""
        try:
            patient_result = self.dynamodb_helper.get_item(
                self.patients_table,
                key={"patient_id": patient_id}
            )
            
            if not patient_result:
                raise ValueError(f"Patient not found: {patient_id}")
                
        except Exception as e:
            if "Patient not found" in str(e):
                raise
            else:
                raise ValueError(f"Error validating patient: {str(e)}")
    
    def _has_scheduling_conflict(self, doctor_id: str, appointment_date: date, appointment_time: time, 
                                duration_minutes: int, exclude_appointment_id: Optional[str] = None) -> bool:
        """Check if there's a scheduling conflict"""
        try:
            # Get existing appointments for the doctor on this date
            filter_conditions = ["doctor_id = :doctor_id", "appointment_date = :appointment_date"]
            expression_attribute_values = {
                ':doctor_id': doctor_id,
                ':appointment_date': appointment_date.isoformat()
            }
            
            # Exclude cancelled appointments from conflict check
            filter_conditions.append("#status <> :cancelled_status")
            expression_attribute_values[':cancelled_status'] = AppointmentStatus.CANCELLED.value
            
            results = self.dynamodb_helper.scan_table(
                self.appointments_table,
                filter_expression=' AND '.join(filter_conditions),
                expression_attribute_values=expression_attribute_values,
                expression_attribute_names={'#status': 'status'}
            )
            
            existing_appointments = results.get('Items', [])
            
            # Remove the appointment being updated from conflict check
            if exclude_appointment_id:
                existing_appointments = [apt for apt in existing_appointments 
                                       if apt.get('appointment_id') != exclude_appointment_id]
            
            # Calculate new appointment time range
            new_start = datetime.combine(appointment_date, appointment_time)
            new_end = new_start + timedelta(minutes=duration_minutes)
            
            # Check for overlaps
            for existing_apt in existing_appointments:
                existing_time = datetime.fromisoformat(existing_apt.get('appointment_time', ''))
                existing_duration = existing_apt.get('duration_minutes', 30)
                
                existing_start = datetime.combine(appointment_date, existing_time.time())
                existing_end = existing_start + timedelta(minutes=existing_duration)
                
                # Check if time ranges overlap
                if (new_start < existing_end) and (new_end > existing_start):
                    return True
            
            return False
            
        except Exception as e:
            self.logger.warning(f"Error checking scheduling conflict: {str(e)}")
            return False
    
    @database_operation_wrapper
    def get_available_time_slots(self, doctor_id: str, target_date: date, slot_duration: int = 30) -> Dict[str, Any]:
        """
        Get available time slots for a doctor on a specific date
        
        Args:
            doctor_id: Doctor's unique identifier
            target_date: Date to check availability
            slot_duration: Duration of each slot in minutes
            
        Returns:
            List of available time slots
        """
        try:
            # Get doctor information
            doctor_result = self.dynamodb_helper.get_item(
                self.doctors_table,
                key={"doctor_id": doctor_id}
            )
            
            if not doctor_result:
                raise ValueError(f"Doctor not found: {doctor_id}")
            
            doctor = Doctor.from_dict(doctor_result)
            
            # Get working hours for the day
            day_of_week = target_date.strftime('%A')
            working_hours = doctor.get_working_hours_for_day(day_of_week)
            
            if not working_hours or not working_hours.is_available:
                return {
                    "success": True,
                    "available_slots": [],
                    "doctor_id": doctor_id,
                    "date": target_date.isoformat(),
                    "message": f"Doctor is not available on {day_of_week}"
                }
            
            # Get existing appointments for the date
            existing_appointments = self.get_doctor_appointments(
                doctor_id, target_date, target_date, 
                status_filter=None  # Consider all non-cancelled appointments
            )
            
            booked_slots = []
            for apt in existing_appointments.get('appointments', []):
                if apt.get('status') != AppointmentStatus.CANCELLED.value:
                    apt_time = datetime.fromisoformat(apt.get('appointment_time', '')).time()
                    apt_duration = apt.get('duration_minutes', 30)
                    
                    apt_start = datetime.combine(target_date, apt_time)
                    apt_end = apt_start + timedelta(minutes=apt_duration)
                    booked_slots.append((apt_start.time(), apt_end.time()))
            
            # Generate available slots
            available_slots = []
            current_time = working_hours.start_time
            end_time = working_hours.end_time
            
            while current_time < end_time:
                slot_start = current_time
                slot_end_dt = datetime.combine(target_date, current_time) + timedelta(minutes=slot_duration)
                slot_end = slot_end_dt.time()
                
                if slot_end > end_time:
                    break
                
                # Check if this slot conflicts with any booked appointments
                slot_available = True
                for booked_start, booked_end in booked_slots:
                    if (slot_start < booked_end) and (slot_end > booked_start):
                        slot_available = False
                        break
                
                if slot_available:
                    available_slots.append({
                        'start_time': slot_start.isoformat(),
                        'end_time': slot_end.isoformat(),
                        'duration_minutes': slot_duration
                    })
                
                # Move to next slot
                current_time = (datetime.combine(target_date, current_time) + timedelta(minutes=slot_duration)).time()
            
            return {
                "success": True,
                "available_slots": available_slots,
                "doctor_id": doctor_id,
                "date": target_date.isoformat(),
                "working_hours": {
                    "start_time": working_hours.start_time.isoformat(),
                    "end_time": working_hours.end_time.isoformat()
                },
                "slot_duration": slot_duration,
                "total_available_slots": len(available_slots)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting available time slots: {str(e)}")
            raise ValueError(f"Failed to get available time slots: {str(e)}")
