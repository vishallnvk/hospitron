from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Set
from datetime import datetime, date, time
from enum import Enum

from helpers.common_helper.data_type_utils import DataTypeUtils


class DoctorStatus(Enum):
    ACTIVE = "Active"
    INACTIVE = "Inactive"
    ON_LEAVE = "On Leave"
    SUSPENDED = "Suspended"
    RETIRED = "Retired"


class Specialization(Enum):
    GENERAL_MEDICINE = "General Medicine"
    CARDIOLOGY = "Cardiology"
    NEUROLOGY = "Neurology"
    ORTHOPEDICS = "Orthopedics"
    PEDIATRICS = "Pediatrics"
    GYNECOLOGY = "Gynecology"
    PSYCHIATRY = "Psychiatry"
    DERMATOLOGY = "Dermatology"
    ONCOLOGY = "Oncology"
    RADIOLOGY = "Radiology"
    ANESTHESIOLOGY = "Anesthesiology"
    SURGERY = "Surgery"
    EMERGENCY_MEDICINE = "Emergency Medicine"
    INTERNAL_MEDICINE = "Internal Medicine"
    FAMILY_MEDICINE = "Family Medicine"
    OPHTHALMOLOGY = "Ophthalmology"
    ENT = "ENT (Ear, Nose, Throat)"
    UROLOGY = "Urology"
    GASTROENTEROLOGY = "Gastroenterology"
    ENDOCRINOLOGY = "Endocrinology"
    PULMONOLOGY = "Pulmonology"
    NEPHROLOGY = "Nephrology"
    INFECTIOUS_DISEASE = "Infectious Disease"
    PATHOLOGY = "Pathology"
    PLASTIC_SURGERY = "Plastic Surgery"


class DayOfWeek(Enum):
    MONDAY = "Monday"
    TUESDAY = "Tuesday"
    WEDNESDAY = "Wednesday"
    THURSDAY = "Thursday"
    FRIDAY = "Friday"
    SATURDAY = "Saturday"
    SUNDAY = "Sunday"


@dataclass
class WorkingHours:
    """Working hours for a specific day"""
    day: DayOfWeek
    start_time: time
    end_time: time
    is_available: bool = True
    
    def __post_init__(self):
        if self.start_time >= self.end_time:
            raise ValueError("Start time must be before end time")


@dataclass
class Qualification:
    """Educational qualification or certification"""
    degree: str
    institution: str
    year_obtained: int
    is_verified: bool = False
    
    def __post_init__(self):
        if not self.degree or not self.institution:
            raise ValueError("Degree and institution are required")
        
        # Sanitize data
        self.degree = DataTypeUtils.safe_string_conversion(self.degree)
        self.institution = DataTypeUtils.safe_string_conversion(self.institution)
        
        # Validate year
        current_year = datetime.now().year
        if self.year_obtained < 1950 or self.year_obtained > current_year:
            raise ValueError(f"Year obtained must be between 1950 and {current_year}")


@dataclass
class Experience:
    """Professional experience"""
    organization: str
    position: str
    start_date: date
    end_date: Optional[date] = None  # None means current position
    description: Optional[str] = None
    
    def __post_init__(self):
        if not self.organization or not self.position:
            raise ValueError("Organization and position are required")
        
        # Sanitize data
        self.organization = DataTypeUtils.safe_string_conversion(self.organization)
        self.position = DataTypeUtils.safe_string_conversion(self.position)
        if self.description:
            self.description = DataTypeUtils.safe_string_conversion(self.description)
        
        # Validate dates
        if self.end_date and self.start_date >= self.end_date:
            raise ValueError("Start date must be before end date")
    
    @property
    def is_current_position(self) -> bool:
        """Check if this is a current position"""
        return self.end_date is None
    
    @property
    def duration_years(self) -> float:
        """Calculate duration in years"""
        end = self.end_date or date.today()
        delta = end - self.start_date
        return round(delta.days / 365.25, 1)


@dataclass
class Doctor:
    """
    Comprehensive Doctor model for hospital management system.
    Represents all doctor information including professional details, schedules, and qualifications.
    """
    
    # Primary identifiers
    doctor_id: str
    employee_id: str  # Hospital employee ID
    medical_license_number: str
    
    # Basic information
    first_name: str
    last_name: str
    date_of_birth: date
    gender: str
    
    # Contact information
    phone_number: str
    email: str
    address: Optional[str] = None
    
    # Professional information
    primary_specialization: Specialization
    secondary_specializations: List[Specialization] = field(default_factory=list)
    department: str = "General"
    
    # Qualifications and experience
    qualifications: List[Qualification] = field(default_factory=list)
    experience: List[Experience] = field(default_factory=list)
    years_of_experience: int = 0
    
    # Schedule and availability
    working_hours: List[WorkingHours] = field(default_factory=list)
    consultation_fee: Optional[float] = None
    consultation_duration_minutes: int = 30  # Default 30 minutes per consultation
    
    # Professional details
    languages_spoken: List[str] = field(default_factory=lambda: ["English"])
    about: Optional[str] = None  # Professional summary
    
    # Status and administrative
    status: DoctorStatus = DoctorStatus.ACTIVE
    hire_date: Optional[date] = None
    termination_date: Optional[date] = None
    
    # System fields
    created_by: str = "system"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Additional fields
    room_number: Optional[str] = None
    extension_number: Optional[str] = None
    is_available_for_emergency: bool = False
    max_patients_per_day: int = 20
    
    def __post_init__(self):
        # Validate required fields
        if not self.doctor_id or not self.employee_id or not self.medical_license_number:
            raise ValueError("Doctor ID, Employee ID, and Medical License Number are required")
        
        if not self.first_name or not self.last_name:
            raise ValueError("First name and last name are required")
        
        if not self.phone_number or not self.email:
            raise ValueError("Phone number and email are required")
        
        # Validate age (doctors should be at least 22 and less than 80)
        today = date.today()
        age = today.year - self.date_of_birth.year
        if self.date_of_birth > today:
            raise ValueError("Date of birth cannot be in the future")
        if age < 22 or age > 80:
            raise ValueError("Doctor age must be between 22 and 80 years")
        
        # Sanitize string fields
        self.doctor_id = DataTypeUtils.safe_string_conversion(self.doctor_id)
        self.employee_id = DataTypeUtils.safe_string_conversion(self.employee_id)
        self.medical_license_number = DataTypeUtils.safe_string_conversion(self.medical_license_number)
        self.first_name = DataTypeUtils.safe_string_conversion(self.first_name).title()
        self.last_name = DataTypeUtils.safe_string_conversion(self.last_name).title()
        self.phone_number = DataTypeUtils.safe_string_conversion(self.phone_number)
        self.email = DataTypeUtils.safe_string_conversion(self.email).lower()
        self.gender = DataTypeUtils.safe_string_conversion(self.gender)
        self.department = DataTypeUtils.safe_string_conversion(self.department)
        
        if self.address:
            self.address = DataTypeUtils.safe_string_conversion(self.address)
        
        if self.about:
            self.about = DataTypeUtils.safe_string_conversion(self.about)
        
        if self.room_number:
            self.room_number = DataTypeUtils.safe_string_conversion(self.room_number)
        
        if self.extension_number:
            self.extension_number = DataTypeUtils.safe_string_conversion(self.extension_number)
        
        # Sanitize lists
        if self.languages_spoken:
            self.languages_spoken = [DataTypeUtils.safe_string_conversion(lang) 
                                   for lang in self.languages_spoken if lang]
        
        # Validate consultation settings
        if self.consultation_duration_minutes < 15 or self.consultation_duration_minutes > 120:
            raise ValueError("Consultation duration must be between 15 and 120 minutes")
        
        if self.max_patients_per_day < 1 or self.max_patients_per_day > 50:
            raise ValueError("Max patients per day must be between 1 and 50")
    
    @property
    def full_name(self) -> str:
        """Get doctor's full name"""
        return f"Dr. {self.first_name} {self.last_name}"
    
    @property
    def age(self) -> int:
        """Calculate and return current age"""
        today = date.today()
        age = today.year - self.date_of_birth.year
        
        # Adjust if birthday hasn't occurred this year
        if today.month < self.date_of_birth.month or \
           (today.month == self.date_of_birth.month and today.day < self.date_of_birth.day):
            age -= 1
        
        return age
    
    @property
    def all_specializations(self) -> List[Specialization]:
        """Get all specializations (primary + secondary)"""
        specializations = [self.primary_specialization]
        specializations.extend(self.secondary_specializations)
        return specializations
    
    @property
    def is_active(self) -> bool:
        """Check if doctor is currently active"""
        return self.status == DoctorStatus.ACTIVE
    
    @property
    def total_experience_years(self) -> int:
        """Calculate total years of experience from experience records"""
        if not self.experience:
            return self.years_of_experience
        
        total_years = 0
        for exp in self.experience:
            total_years += exp.duration_years
        
        return max(int(total_years), self.years_of_experience)
    
    def add_qualification(self, degree: str, institution: str, year_obtained: int, is_verified: bool = False):
        """Add a new qualification"""
        qualification = Qualification(
            degree=degree,
            institution=institution,
            year_obtained=year_obtained,
            is_verified=is_verified
        )
        self.qualifications.append(qualification)
        self.updated_at = datetime.now()
    
    def add_experience(self, organization: str, position: str, start_date: date, 
                      end_date: Optional[date] = None, description: Optional[str] = None):
        """Add professional experience"""
        experience = Experience(
            organization=organization,
            position=position,
            start_date=start_date,
            end_date=end_date,
            description=description
        )
        self.experience.append(experience)
        self.updated_at = datetime.now()
    
    def set_working_hours(self, day: DayOfWeek, start_time: time, end_time: time, is_available: bool = True):
        """Set working hours for a specific day"""
        # Remove existing schedule for this day
        self.working_hours = [wh for wh in self.working_hours if wh.day != day]
        
        # Add new schedule
        working_hour = WorkingHours(
            day=day,
            start_time=start_time,
            end_time=end_time,
            is_available=is_available
        )
        self.working_hours.append(working_hour)
        self.updated_at = datetime.now()
    
    def get_working_hours_for_day(self, day: DayOfWeek) -> Optional[WorkingHours]:
        """Get working hours for a specific day"""
        for wh in self.working_hours:
            if wh.day == day:
                return wh
        return None
    
    def is_available_on_day(self, day: DayOfWeek) -> bool:
        """Check if doctor is available on a specific day"""
        working_hour = self.get_working_hours_for_day(day)
        return working_hour is not None and working_hour.is_available
    
    def add_secondary_specialization(self, specialization: Specialization):
        """Add a secondary specialization"""
        if specialization not in self.secondary_specializations and specialization != self.primary_specialization:
            self.secondary_specializations.append(specialization)
            self.updated_at = datetime.now()
    
    def remove_secondary_specialization(self, specialization: Specialization):
        """Remove a secondary specialization"""
        if specialization in self.secondary_specializations:
            self.secondary_specializations.remove(specialization)
            self.updated_at = datetime.now()
    
    def update_status(self, status: DoctorStatus):
        """Update doctor's status"""
        self.status = status
        if status in [DoctorStatus.RETIRED, DoctorStatus.SUSPENDED] and not self.termination_date:
            self.termination_date = date.today()
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert doctor object to dictionary for database storage"""
        return {
            'doctor_id': self.doctor_id,
            'employee_id': self.employee_id,
            'medical_license_number': self.medical_license_number,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.full_name,
            'date_of_birth': self.date_of_birth.isoformat(),
            'age': self.age,
            'gender': self.gender,
            'phone_number': self.phone_number,
            'email': self.email,
            'address': self.address,
            'primary_specialization': self.primary_specialization.value,
            'secondary_specializations': [spec.value for spec in self.secondary_specializations],
            'all_specializations': [spec.value for spec in self.all_specializations],
            'department': self.department,
            'qualifications': [qual.__dict__ for qual in self.qualifications],
            'experience': [
                {
                    **exp.__dict__,
                    'start_date': exp.start_date.isoformat(),
                    'end_date': exp.end_date.isoformat() if exp.end_date else None,
                    'is_current_position': exp.is_current_position,
                    'duration_years': exp.duration_years
                } for exp in self.experience
            ],
            'years_of_experience': self.years_of_experience,
            'total_experience_years': self.total_experience_years,
            'working_hours': [
                {
                    'day': wh.day.value,
                    'start_time': wh.start_time.isoformat(),
                    'end_time': wh.end_time.isoformat(),
                    'is_available': wh.is_available
                } for wh in self.working_hours
            ],
            'consultation_fee': self.consultation_fee,
            'consultation_duration_minutes': self.consultation_duration_minutes,
            'languages_spoken': self.languages_spoken,
            'about': self.about,
            'status': self.status.value,
            'is_active': self.is_active,
            'hire_date': self.hire_date.isoformat() if self.hire_date else None,
            'termination_date': self.termination_date.isoformat() if self.termination_date else None,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'room_number': self.room_number,
            'extension_number': self.extension_number,
            'is_available_for_emergency': self.is_available_for_emergency,
            'max_patients_per_day': self.max_patients_per_day,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Doctor':
        """Create Doctor object from dictionary"""
        # Convert date strings back to date/datetime objects
        if 'date_of_birth' in data and isinstance(data['date_of_birth'], str):
            data['date_of_birth'] = datetime.fromisoformat(data['date_of_birth']).date()
        
        if 'hire_date' in data and data['hire_date'] and isinstance(data['hire_date'], str):
            data['hire_date'] = datetime.fromisoformat(data['hire_date']).date()
        
        if 'termination_date' in data and data['termination_date'] and isinstance(data['termination_date'], str):
            data['termination_date'] = datetime.fromisoformat(data['termination_date']).date()
        
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        
        if 'updated_at' in data and isinstance(data['updated_at'], str):
            data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        
        # Convert enums
        if 'primary_specialization' in data and isinstance(data['primary_specialization'], str):
            data['primary_specialization'] = Specialization(data['primary_specialization'])
        
        if 'secondary_specializations' in data and data['secondary_specializations']:
            data['secondary_specializations'] = [
                Specialization(spec) for spec in data['secondary_specializations']
            ]
        
        if 'status' in data and isinstance(data['status'], str):
            data['status'] = DoctorStatus(data['status'])
        
        # Convert complex objects
        if 'qualifications' in data and data['qualifications']:
            data['qualifications'] = [Qualification(**qual) for qual in data['qualifications']]
        
        if 'experience' in data and data['experience']:
            experiences = []
            for exp_data in data['experience']:
                if 'start_date' in exp_data and isinstance(exp_data['start_date'], str):
                    exp_data['start_date'] = datetime.fromisoformat(exp_data['start_date']).date()
                if 'end_date' in exp_data and exp_data['end_date'] and isinstance(exp_data['end_date'], str):
                    exp_data['end_date'] = datetime.fromisoformat(exp_data['end_date']).date()
                # Remove computed fields
                exp_data.pop('is_current_position', None)
                exp_data.pop('duration_years', None)
                experiences.append(Experience(**exp_data))
            data['experience'] = experiences
        
        if 'working_hours' in data and data['working_hours']:
            working_hours = []
            for wh_data in data['working_hours']:
                if 'day' in wh_data and isinstance(wh_data['day'], str):
                    wh_data['day'] = DayOfWeek(wh_data['day'])
                if 'start_time' in wh_data and isinstance(wh_data['start_time'], str):
                    wh_data['start_time'] = datetime.fromisoformat(wh_data['start_time']).time()
                if 'end_time' in wh_data and isinstance(wh_data['end_time'], str):
                    wh_data['end_time'] = datetime.fromisoformat(wh_data['end_time']).time()
                working_hours.append(WorkingHours(**wh_data))
            data['working_hours'] = working_hours
        
        # Remove computed fields that shouldn't be passed to constructor
        computed_fields = ['full_name', 'age', 'all_specializations', 'is_active', 'total_experience_years']
        for field in computed_fields:
            data.pop(field, None)
        
        return cls(**data)
    
    def __str__(self) -> str:
        return f"Doctor({self.doctor_id} - {self.full_name}, {self.primary_specialization.value}, {self.department})"
    
    def __repr__(self) -> str:
        return self.__str__()
