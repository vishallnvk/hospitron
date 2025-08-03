"""
Configuration for hospital management system
"""

# DynamoDB table names
USERS_TABLE_NAME = "hospitron_users"
PATIENTS_TABLE_NAME = "hospitron_patients"
APPOINTMENTS_TABLE_NAME = "hospitron_appointments"
MEDICAL_RECORDS_TABLE_NAME = "hospitron_medical_records"
PRESCRIPTIONS_TABLE_NAME = "hospitron_prescriptions"
LAB_TESTS_TABLE_NAME = "hospitron_lab_tests"
LAB_RESULTS_TABLE_NAME = "hospitron_lab_results"
INVENTORY_TABLE_NAME = "hospitron_inventory"

# Retry configuration
DEFAULT_RETRY_MAX_ATTEMPTS = 3
DEFAULT_RETRY_INITIAL_WAIT = 1.0

# Validation patterns
EMAIL_REGEX_PATTERN = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
PHONE_REGEX_PATTERN = r"^\+?1?-?\d{3}-?\d{3}-?\d{4}$"
MRN_PATTERN = r"^MRN-\d{8}$"  # Medical Record Number format
APPOINTMENT_ID_PATTERN = r"^APT-\d{10}$"

# Field configurations
IMMUTABLE_FIELDS = ["user_id", "patient_id", "mrn", "created_at"]
INDEXED_FIELDS = ["role", "email", "mrn", "doctor_id", "patient_id", "appointment_date"]
REQUIRED_FIELDS = ["email", "role"]

# Valid hospital roles (must match RoleBasedAuth.VALID_ROLES)
VALID_HOSPITAL_ROLES = ["Admin", "Doctor", "Nurse", "Receptionist", "Lab Staff", "Pharmacist", "Patient"]

# Pagination defaults
DEFAULT_PAGINATION_LIMIT = 50
MAX_PAGINATION_LIMIT = 100

# Auto-registration configuration for new users
AUTO_REGISTRATION_ENABLED = True
DEFAULT_AUTO_REGISTRATION_ROLE = "Patient"  # New users default to Patient role
DEFAULT_AUTO_REGISTRATION_GROUP = "Patient"
AUTO_REGISTRATION_AUTH_PROVIDER = "Cognito"

# Cognito group to role mapping
COGNITO_GROUP_ROLE_MAPPING = {
    "Admin": "Admin",
    "Doctor": "Doctor",
    "Nurse": "Nurse", 
    "Receptionist": "Receptionist",
    "Lab Staff": "Lab Staff",
    "Pharmacist": "Pharmacist",
    "Patient": "Patient"
}

# Role to Cognito group mapping (reverse)
ROLE_TO_COGNITO_GROUP_MAPPING = {v: k for k, v in COGNITO_GROUP_ROLE_MAPPING.items()}

# Logging configuration for auth flow
AUTH_FLOW_LOGGING_ENABLED = True

# Medical record configurations
MEDICAL_RECORD_RETENTION_YEARS = 7
PRESCRIPTION_EXPIRY_DAYS = 365
LAB_RESULT_RETENTION_YEARS = 5

# Appointment configurations
APPOINTMENT_SLOT_DURATION_MINUTES = 30
MAX_ADVANCE_BOOKING_DAYS = 90
MIN_ADVANCE_BOOKING_HOURS = 2
APPOINTMENT_REMINDER_HOURS = 24

# Hospital operation hours
HOSPITAL_OPEN_HOUR = 8  # 8 AM
HOSPITAL_CLOSE_HOUR = 20  # 8 PM
HOSPITAL_WORKING_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

# Emergency and priority configurations
EMERGENCY_ROLES = ["Doctor", "Nurse", "Admin"]  # Roles that can handle emergencies
PRIORITY_LEVELS = ["Low", "Normal", "High", "Critical", "Emergency"]

# Patient data access configurations
PATIENT_DATA_ACCESS_ROLES = ["Admin", "Doctor", "Nurse", "Receptionist", "Lab Staff", "Pharmacist"]
FULL_PATIENT_ACCESS_ROLES = ["Admin", "Doctor", "Nurse"]
LIMITED_PATIENT_ACCESS_ROLES = ["Receptionist", "Lab Staff", "Pharmacist"]

# Medical specializations
MEDICAL_SPECIALIZATIONS = [
    "General Medicine",
    "Cardiology", 
    "Neurology",
    "Orthopedics",
    "Pediatrics",
    "Gynecology",
    "Dermatology",
    "Psychiatry",
    "Radiology",
    "Pathology",
    "Emergency Medicine",
    "Internal Medicine",
    "Surgery"
]

# Lab test types
LAB_TEST_TYPES = [
    "Blood Test",
    "Urine Test", 
    "X-Ray",
    "CT Scan",
    "MRI",
    "ECG",
    "Echo",
    "Ultrasound",
    "Biopsy",
    "Culture Test"
]

# Prescription status
PRESCRIPTION_STATUS = ["Active", "Completed", "Cancelled", "Expired"]

# Appointment status
APPOINTMENT_STATUS = ["Scheduled", "Confirmed", "In Progress", "Completed", "Cancelled", "No Show"]

# Medical record types
MEDICAL_RECORD_TYPES = ["Consultation", "Diagnosis", "Treatment", "Surgery", "Emergency", "Follow-up"]

# Inventory categories
INVENTORY_CATEGORIES = ["Medication", "Medical Equipment", "Supplies", "Surgical Instruments"]

# Patient status
PATIENT_STATUS = ["Active", "Inactive", "Admitted", "Discharged", "Transferred"]

# Billing configurations
CURRENCY = "USD"
TAX_RATE = 0.08  # 8% tax
CONSULTATION_BASE_FEE = 150.00
EMERGENCY_CONSULTATION_MULTIPLIER = 2.0

# Data validation configurations
MIN_NAME_LENGTH = 2
MAX_NAME_LENGTH = 100
MIN_AGE = 0
MAX_AGE = 150
MAX_DESCRIPTION_LENGTH = 1000
MAX_NOTES_LENGTH = 2000

# File upload configurations
MAX_FILE_SIZE_MB = 10
ALLOWED_FILE_TYPES = ["pdf", "jpg", "jpeg", "png", "doc", "docx"]
MEDICAL_RECORD_FILE_PREFIX = "medical_records/"
LAB_RESULT_FILE_PREFIX = "lab_results/"

# Notification configurations
SEND_APPOINTMENT_REMINDERS = True
SEND_LAB_RESULT_NOTIFICATIONS = True
NOTIFICATION_METHODS = ["email", "sms"]  # Future: add in-app notifications

# Security configurations
REQUIRE_MFA_FOR_ROLES = ["Admin", "Doctor"]  # Roles requiring multi-factor authentication
SESSION_TIMEOUT_MINUTES = 60
MAX_LOGIN_ATTEMPTS = 5
ACCOUNT_LOCKOUT_MINUTES = 30

# Audit logging
AUDIT_LOGGING_ENABLED = True
AUDIT_SENSITIVE_OPERATIONS = [
    "patient_data_access",
    "medical_record_creation",
    "medical_record_modification", 
    "prescription_creation",
    "lab_result_access",
    "user_role_change"
]

# Data privacy configurations
PATIENT_DATA_ENCRYPTION_ENABLED = True
PII_FIELDS = ["ssn", "phone", "address", "insurance_number"]
HIPAA_COMPLIANCE_ENABLED = True

# Integration configurations
EXTERNAL_LAB_INTEGRATION_ENABLED = False
PHARMACY_INTEGRATION_ENABLED = False
INSURANCE_VERIFICATION_ENABLED = False

# Error handling
DEFAULT_ERROR_MESSAGE = "An error occurred while processing your request."
PATIENT_NOT_FOUND_MESSAGE = "Patient not found or access denied."
APPOINTMENT_NOT_FOUND_MESSAGE = "Appointment not found."
UNAUTHORIZED_ACCESS_MESSAGE = "You are not authorized to perform this action."
