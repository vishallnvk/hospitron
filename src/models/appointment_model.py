from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime, date, time, timedelta
from enum import Enum

from helpers.common_helper.data_type_utils import DataTypeUtils


class AppointmentStatus(Enum):
    SCHEDULED = "Scheduled"
    CONFIRMED = "Confirmed"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"
    NO_SHOW = "No Show"
    RESCHEDULED = "Rescheduled"


class AppointmentType(Enum):
    REGULAR_CONSULTATION = "Regular Consultation"
    FOLLOW_UP = "Follow Up"
    EMERGENCY = "Emergency"
    ROUTINE_CHECKUP = "Routine Checkup"
    SPECIALIST_CONSULTATION = "Specialist Consultation"
    DIAGNOSTIC = "Diagnostic"
    PROCEDURE = "Procedure"
    VACCINATION = "Vaccination"
    THERAPY = "Therapy"
    TELEMEDICINE = "Telemedicine"


class AppointmentPriority(Enum):
    LOW = "Low"
    NORMAL = "Normal"
    HIGH = "High"
    URGENT = "Urgent"
    EMERGENCY = "Emergency"


@dataclass
class AppointmentReminder:
    """Reminder settings for appointments"""
    reminder_type: str  # SMS, Email, Push
    reminder_time_minutes: int  # Minutes before appointment
    is_sent: bool = False
    sent_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.reminder_time_minutes < 0:
            raise ValueError("Reminder time cannot be negative")
        
        self.reminder_type = DataTypeUtils.safe_string_conversion(self.reminder_type)


@dataclass
class AppointmentNotes:
    """Notes and observations for appointments"""
    chief_complaint: Optional[str] = None
    symptoms: List[str] = field(default_factory=list)
    diagnosis: Optional[str] = None
    treatment_plan: Optional[str] = None
    prescribed_medications: List[str] = field(default_factory=list)
    follow_up_instructions: Optional[str] = None
    doctor_notes: Optional[str] = None
    
    def __post_init__(self):
        # Sanitize string fields
        if self.chief_complaint:
            self.chief_complaint = DataTypeUtils.safe_string_conversion(self.chief_complaint)
        if self.diagnosis:
            self.diagnosis = DataTypeUtils.safe_string_conversion(self.diagnosis)
        if self.treatment_plan:
            self.treatment_plan = DataTypeUtils.safe_string_conversion(self.treatment_plan)
        if self.follow_up_instructions:
            self.follow_up_instructions = DataTypeUtils.safe_string_conversion(self.follow_up_instructions)
        if self.doctor_notes:
            self.doctor_notes = DataTypeUtils.safe_string_conversion(self.doctor_notes)
        
        # Sanitize lists
        if self.symptoms:
            self.symptoms = [DataTypeUtils.safe_string_conversion(symptom) 
                           for symptom in self.symptoms if symptom]
        
        if self.prescribed_medications:
            self.prescribed_medications = [DataTypeUtils.safe_string_conversion(med) 
                                         for med in self.prescribed_medications if med]


@dataclass
class Appointment:
    """
    Comprehensive Appointment model for hospital management system.
    Represents all appointment information including scheduling, patient-doctor mapping, and clinical data.
    """
    
    # Primary identifiers
    appointment_id: str
    
    # Patient and doctor information
    patient_id: str
    doctor_id: str
    
    # Scheduling information
    appointment_date: date
    appointment_time: time
    duration_minutes: int = 30
    
    # Appointment details
    appointment_type: AppointmentType
    status: AppointmentStatus = AppointmentStatus.SCHEDULED
    priority: AppointmentPriority = AppointmentPriority.NORMAL
    
    # Location and logistics
    room_number: Optional[str] = None
    department: Optional[str] = None
    
    # Clinical information
    reason_for_visit: Optional[str] = None
    notes: Optional[AppointmentNotes] = None
    
    # Administrative information
    consultation_fee: Optional[float] = None
    is_paid: bool = False
    payment_method: Optional[str] = None
    
    # Reminders and notifications
    reminders: List[AppointmentReminder] = field(default_factory=list)
    
    # Rescheduling and cancellation
    original_appointment_id: Optional[str] = None  # If rescheduled from another appointment
    reschedule_reason: Optional[str] = None
    cancellation_reason: Optional[str] = None
    cancelled_by: Optional[str] = None
    
    # Check-in information
    checked_in_at: Optional[datetime] = None
    check_in_method: Optional[str] = None  # Front desk, Self-service kiosk, Mobile app
    
    # Timeline tracking
    scheduled_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # System fields
    created_by: str = "system"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Additional metadata
    is_follow_up: bool = False
    parent_appointment_id: Optional[str] = None  # Reference to original appointment if this is a follow-up
    next_follow_up_date: Optional[date] = None
    
    def __post_init__(self):
        # Validate required fields
        if not self.appointment_id or not self.patient_id or not self.doctor_id:
            raise ValueError("Appointment ID, Patient ID, and Doctor ID are required")
        
        # Validate appointment date and time
        if self.appointment_date < date.today():
            # Allow past dates for completed appointments
            if self.status not in [AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW]:
                raise ValueError("Appointment date cannot be in the past for future appointments")
        
        # Validate duration
        if self.duration_minutes < 15 or self.duration_minutes > 240:
            raise ValueError("Appointment duration must be between 15 and 240 minutes")
        
        # Sanitize string fields
        self.appointment_id = DataTypeUtils.safe_string_conversion(self.appointment_id)
        self.patient_id = DataTypeUtils.safe_string_conversion(self.patient_id)
        self.doctor_id = DataTypeUtils.safe_string_conversion(self.doctor_id)
        
        if self.room_number:
            self.room_number = DataTypeUtils.safe_string_conversion(self.room_number)
        
        if self.department:
            self.department = DataTypeUtils.safe_string_conversion(self.department)
        
        if self.reason_for_visit:
            self.reason_for_visit = DataTypeUtils.safe_string_conversion(self.reason_for_visit)
        
        if self.payment_method:
            self.payment_method = DataTypeUtils.safe_string_conversion(self.payment_method)
        
        if self.reschedule_reason:
            self.reschedule_reason = DataTypeUtils.safe_string_conversion(self.reschedule_reason)
        
        if self.cancellation_reason:
            self.cancellation_reason = DataTypeUtils.safe_string_conversion(self.cancellation_reason)
        
        if self.cancelled_by:
            self.cancelled_by = DataTypeUtils.safe_string_conversion(self.cancelled_by)
        
        if self.check_in_method:
            self.check_in_method = DataTypeUtils.safe_string_conversion(self.check_in_method)
        
        if self.original_appointment_id:
            self.original_appointment_id = DataTypeUtils.safe_string_conversion(self.original_appointment_id)
        
        if self.parent_appointment_id:
            self.parent_appointment_id = DataTypeUtils.safe_string_conversion(self.parent_appointment_id)
        
        # Initialize notes if None
        if self.notes is None:
            self.notes = AppointmentNotes()
        
        # Validate consultation fee
        if self.consultation_fee is not None and self.consultation_fee < 0:
            raise ValueError("Consultation fee cannot be negative")
    
    @property
    def appointment_datetime(self) -> datetime:
        """Get appointment as datetime object"""
        return datetime.combine(self.appointment_date, self.appointment_time)
    
    @property
    def end_time(self) -> time:
        """Calculate appointment end time"""
        end_datetime = self.appointment_datetime + timedelta(minutes=self.duration_minutes)
        return end_datetime.time()
    
    @property
    def end_datetime(self) -> datetime:
        """Get appointment end as datetime object"""
        return self.appointment_datetime + timedelta(minutes=self.duration_minutes)
    
    @property
    def is_completed(self) -> bool:
        """Check if appointment is completed"""
        return self.status == AppointmentStatus.COMPLETED
    
    @property
    def is_active(self) -> bool:
        """Check if appointment is currently active (in progress)"""
        return self.status == AppointmentStatus.IN_PROGRESS
    
    @property
    def is_upcoming(self) -> bool:
        """Check if appointment is upcoming"""
        return (self.status in [AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED] and 
                self.appointment_datetime > datetime.now())
    
    @property
    def is_overdue(self) -> bool:
        """Check if appointment is overdue (past appointment time but not completed/cancelled)"""
        return (self.status in [AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED] and 
                self.appointment_datetime < datetime.now())
    
    @property
    def duration_hours(self) -> float:
        """Get duration in hours"""
        return self.duration_minutes / 60.0
    
    @property
    def time_until_appointment(self) -> Optional[timedelta]:
        """Get time until appointment (None if in the past)"""
        now = datetime.now()
        if self.appointment_datetime > now:
            return self.appointment_datetime - now
        return None
    
    def add_reminder(self, reminder_type: str, reminder_time_minutes: int):
        """Add a reminder for the appointment"""
        reminder = AppointmentReminder(
            reminder_type=reminder_type,
            reminder_time_minutes=reminder_time_minutes
        )
        self.reminders.append(reminder)
        self.updated_at = datetime.now()
    
    def check_in(self, method: str = "Front desk"):
        """Check in the patient for the appointment"""
        if self.status not in [AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED]:
            raise ValueError(f"Cannot check in appointment with status: {self.status.value}")
        
        self.checked_in_at = datetime.now()
        self.check_in_method = method
        self.status = AppointmentStatus.CONFIRMED
        self.updated_at = datetime.now()
    
    def start_appointment(self):
        """Start the appointment"""
        if self.status != AppointmentStatus.CONFIRMED:
            raise ValueError(f"Cannot start appointment with status: {self.status.value}")
        
        self.started_at = datetime.now()
        self.status = AppointmentStatus.IN_PROGRESS
        self.updated_at = datetime.now()
    
    def complete_appointment(self, doctor_notes: Optional[str] = None):
        """Complete the appointment"""
        if self.status != AppointmentStatus.IN_PROGRESS:
            raise ValueError(f"Cannot complete appointment with status: {self.status.value}")
        
        self.completed_at = datetime.now()
        self.status = AppointmentStatus.COMPLETED
        
        if doctor_notes and self.notes:
            self.notes.doctor_notes = doctor_notes
        
        self.updated_at = datetime.now()
    
    def cancel_appointment(self, reason: str, cancelled_by: str):
        """Cancel the appointment"""
        if self.status in [AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED]:
            raise ValueError(f"Cannot cancel appointment with status: {self.status.value}")
        
        self.status = AppointmentStatus.CANCELLED
        self.cancellation_reason = reason
        self.cancelled_by = cancelled_by
        self.updated_at = datetime.now()
    
    def reschedule_appointment(self, new_date: date, new_time: time, reason: Optional[str] = None):
        """Reschedule the appointment"""
        if self.status in [AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED]:
            raise ValueError(f"Cannot reschedule appointment with status: {self.status.value}")
        
        # Store original information
        self.status = AppointmentStatus.RESCHEDULED
        if reason:
            self.reschedule_reason = reason
        
        self.updated_at = datetime.now()
        
        # Note: In a real implementation, you'd create a new appointment record
        # and link it back to this one via original_appointment_id
    
    def mark_no_show(self):
        """Mark appointment as no-show"""
        if self.status not in [AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED]:
            raise ValueError(f"Cannot mark as no-show for appointment with status: {self.status.value}")
        
        self.status = AppointmentStatus.NO_SHOW
        self.updated_at = datetime.now()
    
    def add_clinical_notes(self, chief_complaint: Optional[str] = None, 
                          diagnosis: Optional[str] = None,
                          treatment_plan: Optional[str] = None,
                          prescribed_medications: Optional[List[str]] = None,
                          doctor_notes: Optional[str] = None):
        """Add or update clinical notes"""
        if not self.notes:
            self.notes = AppointmentNotes()
        
        if chief_complaint:
            self.notes.chief_complaint = chief_complaint
        if diagnosis:
            self.notes.diagnosis = diagnosis
        if treatment_plan:
            self.notes.treatment_plan = treatment_plan
        if prescribed_medications:
            self.notes.prescribed_medications = prescribed_medications
        if doctor_notes:
            self.notes.doctor_notes = doctor_notes
        
        self.updated_at = datetime.now()
    
    def schedule_follow_up(self, follow_up_date: date):
        """Schedule a follow-up appointment"""
        self.next_follow_up_date = follow_up_date
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert appointment object to dictionary for database storage"""
        return {
            'appointment_id': self.appointment_id,
            'patient_id': self.patient_id,
            'doctor_id': self.doctor_id,
            'appointment_date': self.appointment_date.isoformat(),
            'appointment_time': self.appointment_time.isoformat(),
            'appointment_datetime': self.appointment_datetime.isoformat(),
            'duration_minutes': self.duration_minutes,
            'duration_hours': self.duration_hours,
            'end_time': self.end_time.isoformat(),
            'end_datetime': self.end_datetime.isoformat(),
            'appointment_type': self.appointment_type.value,
            'status': self.status.value,
            'priority': self.priority.value,
            'room_number': self.room_number,
            'department': self.department,
            'reason_for_visit': self.reason_for_visit,
            'notes': self.notes.__dict__ if self.notes else None,
            'consultation_fee': self.consultation_fee,
            'is_paid': self.is_paid,
            'payment_method': self.payment_method,
            'reminders': [reminder.__dict__ for reminder in self.reminders],
            'original_appointment_id': self.original_appointment_id,
            'reschedule_reason': self.reschedule_reason,
            'cancellation_reason': self.cancellation_reason,
            'cancelled_by': self.cancelled_by,
            'checked_in_at': self.checked_in_at.isoformat() if self.checked_in_at else None,
            'check_in_method': self.check_in_method,
            'scheduled_at': self.scheduled_at.isoformat(),
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'is_follow_up': self.is_follow_up,
            'parent_appointment_id': self.parent_appointment_id,
            'next_follow_up_date': self.next_follow_up_date.isoformat() if self.next_follow_up_date else None,
            # Computed properties
            'is_completed': self.is_completed,
            'is_active': self.is_active,
            'is_upcoming': self.is_upcoming,
            'is_overdue': self.is_overdue,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Appointment':
        """Create Appointment object from dictionary"""
        # Convert date and time strings back to objects
        if 'appointment_date' in data and isinstance(data['appointment_date'], str):
            data['appointment_date'] = datetime.fromisoformat(data['appointment_date']).date()
        
        if 'appointment_time' in data and isinstance(data['appointment_time'], str):
            data['appointment_time'] = datetime.fromisoformat(data['appointment_time']).time()
        
        if 'next_follow_up_date' in data and data['next_follow_up_date'] and isinstance(data['next_follow_up_date'], str):
            data['next_follow_up_date'] = datetime.fromisoformat(data['next_follow_up_date']).date()
        
        # Convert datetime strings
        datetime_fields = ['scheduled_at', 'started_at', 'completed_at', 'created_at', 'updated_at', 'checked_in_at']
        for field in datetime_fields:
            if field in data and data[field] and isinstance(data[field], str):
                data[field] = datetime.fromisoformat(data[field])
        
        # Convert enums
        if 'appointment_type' in data and isinstance(data['appointment_type'], str):
            data['appointment_type'] = AppointmentType(data['appointment_type'])
        
        if 'status' in data and isinstance(data['status'], str):
            data['status'] = AppointmentStatus(data['status'])
        
        if 'priority' in data and isinstance(data['priority'], str):
            data['priority'] = AppointmentPriority(data['priority'])
        
        # Convert complex objects
        if 'notes' in data and data['notes']:
            data['notes'] = AppointmentNotes(**data['notes'])
        
        if 'reminders' in data and data['reminders']:
            data['reminders'] = [AppointmentReminder(**reminder) for reminder in data['reminders']]
        
        # Remove computed fields that shouldn't be passed to constructor
        computed_fields = ['appointment_datetime', 'duration_hours', 'end_time', 'end_datetime', 
                          'is_completed', 'is_active', 'is_upcoming', 'is_overdue']
        for field in computed_fields:
            data.pop(field, None)
        
        return cls(**data)
    
    def __str__(self) -> str:
        return f"Appointment({self.appointment_id} - {self.appointment_datetime}, Patient: {self.patient_id}, Doctor: {self.doctor_id}, Status: {self.status.value})"
    
    def __repr__(self) -> str:
        return self.__str__()
