from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum

from helpers.common_helper.data_type_utils import DataTypeUtils


class Gender(Enum):
    MALE = "Male"
    FEMALE = "Female"
    OTHER = "Other"
    PREFER_NOT_TO_SAY = "Prefer not to say"


class BloodGroup(Enum):
    A_POSITIVE = "A+"
    A_NEGATIVE = "A-"
    B_POSITIVE = "B+"
    B_NEGATIVE = "B-"
    AB_POSITIVE = "AB+"
    AB_NEGATIVE = "AB-"
    O_POSITIVE = "O+"
    O_NEGATIVE = "O-"
    UNKNOWN = "Unknown"


class MaritalStatus(Enum):
    SINGLE = "Single"
    MARRIED = "Married"
    DIVORCED = "Divorced"
    WIDOWED = "Widowed"
    SEPARATED = "Separated"
    OTHER = "Other"


class EmergencyContactRelationship(Enum):
    SPOUSE = "Spouse"
    PARENT = "Parent"
    CHILD = "Child"
    SIBLING = "Sibling"
    FRIEND = "Friend"
    GUARDIAN = "Guardian"
    OTHER = "Other"


@dataclass
class Address:
    """Address information for patients and contacts"""
    street_address: str
    city: str
    state: str
    postal_code: str
    country: str = "United States"
    address_type: Optional[str] = "Home"  # Home, Work, Billing, etc.
    
    def __post_init__(self):
        # Validate required fields
        if not self.street_address or not self.city or not self.state:
            raise ValueError("Street address, city, and state are required")
        
        # Sanitize data
        self.street_address = DataTypeUtils.safe_string_conversion(self.street_address)
        self.city = DataTypeUtils.safe_string_conversion(self.city)
        self.state = DataTypeUtils.safe_string_conversion(self.state)
        self.postal_code = DataTypeUtils.safe_string_conversion(self.postal_code)
        self.country = DataTypeUtils.safe_string_conversion(self.country)


@dataclass
class InsuranceInformation:
    """Insurance information for patients"""
    insurance_provider: str
    policy_number: str
    group_number: Optional[str] = None
    subscriber_name: Optional[str] = None
    subscriber_relationship: Optional[str] = None
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None
    copay_amount: Optional[float] = None
    deductible_amount: Optional[float] = None
    is_primary: bool = True
    
    def __post_init__(self):
        if not self.insurance_provider or not self.policy_number:
            raise ValueError("Insurance provider and policy number are required")
        
        # Sanitize data
        self.insurance_provider = DataTypeUtils.safe_string_conversion(self.insurance_provider)
        self.policy_number = DataTypeUtils.safe_string_conversion(self.policy_number)
        if self.group_number:
            self.group_number = DataTypeUtils.safe_string_conversion(self.group_number)
        if self.subscriber_name:
            self.subscriber_name = DataTypeUtils.safe_string_conversion(self.subscriber_name)


@dataclass
class EmergencyContact:
    """Emergency contact information"""
    name: str
    relationship: EmergencyContactRelationship
    phone_number: str
    email: Optional[str] = None
    address: Optional[Address] = None
    is_primary: bool = False
    
    def __post_init__(self):
        if not self.name or not self.phone_number:
            raise ValueError("Name and phone number are required for emergency contact")
        
        # Sanitize data
        self.name = DataTypeUtils.safe_string_conversion(self.name)
        self.phone_number = DataTypeUtils.safe_string_conversion(self.phone_number)
        if self.email:
            self.email = DataTypeUtils.safe_string_conversion(self.email)


@dataclass
class MedicalAllergy:
    """Medical allergy information"""
    allergen: str
    reaction: str
    severity: str  # Mild, Moderate, Severe
    date_identified: Optional[date] = None
    notes: Optional[str] = None
    
    def __post_init__(self):
        if not self.allergen or not self.reaction:
            raise ValueError("Allergen and reaction are required")
        
        # Sanitize data
        self.allergen = DataTypeUtils.safe_string_conversion(self.allergen)
        self.reaction = DataTypeUtils.safe_string_conversion(self.reaction)
        self.severity = DataTypeUtils.safe_string_conversion(self.severity)
        if self.notes:
            self.notes = DataTypeUtils.safe_string_conversion(self.notes)


@dataclass
class Patient:
    """
    Comprehensive Patient model for hospital management system.
    Represents all patient information including demographics, medical history, and administrative data.
    """
    
    # Primary identifiers
    patient_id: str
    hospital_id: str  # Internal hospital patient ID
    
    # Basic demographics
    first_name: str
    last_name: str
    date_of_birth: date
    gender: Gender
    
    # Contact information
    phone_number: str
    email: Optional[str] = None
    address: Optional[Address] = None
    
    # Medical information
    blood_group: BloodGroup = BloodGroup.UNKNOWN
    allergies: List[MedicalAllergy] = field(default_factory=list)
    medical_conditions: List[str] = field(default_factory=list)  # Chronic conditions
    current_medications: List[str] = field(default_factory=list)
    
    # Personal information
    marital_status: MaritalStatus = MaritalStatus.SINGLE
    occupation: Optional[str] = None
    nationality: Optional[str] = None
    language_preference: str = "English"
    
    # Emergency contacts
    emergency_contacts: List[EmergencyContact] = field(default_factory=list)
    
    # Insurance information
    insurance_information: List[InsuranceInformation] = field(default_factory=list)
    
    # Administrative data
    registration_date: datetime = field(default_factory=datetime.now)
    last_visit_date: Optional[datetime] = None
    is_active: bool = True
    notes: Optional[str] = None
    
    # System fields
    created_by: str = "system"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Additional identifiers
    ssn_last_four: Optional[str] = None  # Only store last 4 digits for security
    driver_license: Optional[str] = None
    
    def __post_init__(self):
        # Validate required fields
        if not self.patient_id or not self.hospital_id:
            raise ValueError("Patient ID and Hospital ID are required")
        
        if not self.first_name or not self.last_name:
            raise ValueError("First name and last name are required")
        
        if not self.phone_number:
            raise ValueError("Phone number is required")
        
        # Validate age (should be reasonable)
        today = date.today()
        age = today.year - self.date_of_birth.year
        if self.date_of_birth > today:
            raise ValueError("Date of birth cannot be in the future")
        if age > 150:
            raise ValueError("Invalid date of birth - age cannot exceed 150 years")
        
        # Sanitize string fields
        self.patient_id = DataTypeUtils.safe_string_conversion(self.patient_id)
        self.hospital_id = DataTypeUtils.safe_string_conversion(self.hospital_id)
        self.first_name = DataTypeUtils.safe_string_conversion(self.first_name).title()
        self.last_name = DataTypeUtils.safe_string_conversion(self.last_name).title()
        self.phone_number = DataTypeUtils.safe_string_conversion(self.phone_number)
        
        if self.email:
            self.email = DataTypeUtils.safe_string_conversion(self.email).lower()
        
        if self.occupation:
            self.occupation = DataTypeUtils.safe_string_conversion(self.occupation)
        
        if self.nationality:
            self.nationality = DataTypeUtils.safe_string_conversion(self.nationality)
        
        if self.notes:
            self.notes = DataTypeUtils.safe_string_conversion(self.notes)
        
        if self.ssn_last_four:
            self.ssn_last_four = DataTypeUtils.safe_string_conversion(self.ssn_last_four)
            if len(self.ssn_last_four) != 4 or not self.ssn_last_four.isdigit():
                raise ValueError("SSN last four must be exactly 4 digits")
        
        # Sanitize lists
        if self.medical_conditions:
            self.medical_conditions = [DataTypeUtils.safe_string_conversion(condition) 
                                     for condition in self.medical_conditions if condition]
        
        if self.current_medications:
            self.current_medications = [DataTypeUtils.safe_string_conversion(medication) 
                                      for medication in self.current_medications if medication]
    
    @property
    def full_name(self) -> str:
        """Get patient's full name"""
        return f"{self.first_name} {self.last_name}"
    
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
    def primary_emergency_contact(self) -> Optional[EmergencyContact]:
        """Get primary emergency contact"""
        for contact in self.emergency_contacts:
            if contact.is_primary:
                return contact
        return self.emergency_contacts[0] if self.emergency_contacts else None
    
    @property
    def primary_insurance(self) -> Optional[InsuranceInformation]:
        """Get primary insurance information"""
        for insurance in self.insurance_information:
            if insurance.is_primary:
                return insurance
        return self.insurance_information[0] if self.insurance_information else None
    
    def add_allergy(self, allergen: str, reaction: str, severity: str, notes: Optional[str] = None):
        """Add a new allergy to patient's record"""
        allergy = MedicalAllergy(
            allergen=allergen,
            reaction=reaction,
            severity=severity,
            date_identified=date.today(),
            notes=notes
        )
        self.allergies.append(allergy)
        self.updated_at = datetime.now()
    
    def add_emergency_contact(self, name: str, relationship: EmergencyContactRelationship, 
                            phone_number: str, email: Optional[str] = None, 
                            is_primary: bool = False):
        """Add emergency contact to patient"""
        contact = EmergencyContact(
            name=name,
            relationship=relationship,
            phone_number=phone_number,
            email=email,
            is_primary=is_primary
        )
        
        # If this is set as primary, make sure no other contact is primary
        if is_primary:
            for existing_contact in self.emergency_contacts:
                existing_contact.is_primary = False
        
        self.emergency_contacts.append(contact)
        self.updated_at = datetime.now()
    
    def update_last_visit(self):
        """Update the last visit date to now"""
        self.last_visit_date = datetime.now()
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert patient object to dictionary for database storage"""
        return {
            'patient_id': self.patient_id,
            'hospital_id': self.hospital_id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.full_name,
            'date_of_birth': self.date_of_birth.isoformat(),
            'age': self.age,
            'gender': self.gender.value,
            'phone_number': self.phone_number,
            'email': self.email,
            'address': self.address.__dict__ if self.address else None,
            'blood_group': self.blood_group.value,
            'allergies': [allergy.__dict__ for allergy in self.allergies],
            'medical_conditions': self.medical_conditions,
            'current_medications': self.current_medications,
            'marital_status': self.marital_status.value,
            'occupation': self.occupation,
            'nationality': self.nationality,
            'language_preference': self.language_preference,
            'emergency_contacts': [contact.__dict__ for contact in self.emergency_contacts],
            'insurance_information': [insurance.__dict__ for insurance in self.insurance_information],
            'registration_date': self.registration_date.isoformat(),
            'last_visit_date': self.last_visit_date.isoformat() if self.last_visit_date else None,
            'is_active': self.is_active,
            'notes': self.notes,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'ssn_last_four': self.ssn_last_four,
            'driver_license': self.driver_license,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Patient':
        """Create Patient object from dictionary"""
        # Convert date strings back to date/datetime objects
        if 'date_of_birth' in data and isinstance(data['date_of_birth'], str):
            data['date_of_birth'] = datetime.fromisoformat(data['date_of_birth']).date()
        
        if 'registration_date' in data and isinstance(data['registration_date'], str):
            data['registration_date'] = datetime.fromisoformat(data['registration_date'])
        
        if 'last_visit_date' in data and data['last_visit_date'] and isinstance(data['last_visit_date'], str):
            data['last_visit_date'] = datetime.fromisoformat(data['last_visit_date'])
        
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        
        if 'updated_at' in data and isinstance(data['updated_at'], str):
            data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        
        # Convert enums
        if 'gender' in data and isinstance(data['gender'], str):
            data['gender'] = Gender(data['gender'])
        
        if 'blood_group' in data and isinstance(data['blood_group'], str):
            data['blood_group'] = BloodGroup(data['blood_group'])
        
        if 'marital_status' in data and isinstance(data['marital_status'], str):
            data['marital_status'] = MaritalStatus(data['marital_status'])
        
        # Convert complex objects
        if 'address' in data and data['address']:
            data['address'] = Address(**data['address'])
        
        if 'allergies' in data and data['allergies']:
            data['allergies'] = [MedicalAllergy(**allergy) for allergy in data['allergies']]
        
        if 'emergency_contacts' in data and data['emergency_contacts']:
            contacts = []
            for contact_data in data['emergency_contacts']:
                if 'relationship' in contact_data and isinstance(contact_data['relationship'], str):
                    contact_data['relationship'] = EmergencyContactRelationship(contact_data['relationship'])
                if 'address' in contact_data and contact_data['address']:
                    contact_data['address'] = Address(**contact_data['address'])
                contacts.append(EmergencyContact(**contact_data))
            data['emergency_contacts'] = contacts
        
        if 'insurance_information' in data and data['insurance_information']:
            insurances = []
            for insurance_data in data['insurance_information']:
                if 'effective_date' in insurance_data and insurance_data['effective_date']:
                    insurance_data['effective_date'] = datetime.fromisoformat(insurance_data['effective_date']).date()
                if 'expiry_date' in insurance_data and insurance_data['expiry_date']:
                    insurance_data['expiry_date'] = datetime.fromisoformat(insurance_data['expiry_date']).date()
                insurances.append(InsuranceInformation(**insurance_data))
            data['insurance_information'] = insurances
        
        # Remove computed fields that shouldn't be passed to constructor
        computed_fields = ['full_name', 'age']
        for field in computed_fields:
            data.pop(field, None)
        
        return cls(**data)
    
    def __str__(self) -> str:
        return f"Patient({self.patient_id} - {self.full_name}, Age: {self.age}, ID: {self.hospital_id})"
    
    def __repr__(self) -> str:
        return self.__str__()
