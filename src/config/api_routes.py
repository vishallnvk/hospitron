"""
API Routes Configuration for Hospital Management System
Defines all API endpoints and their mappings to processors.
"""

# API Routes Configuration
API_ROUTES = [
    # Health check
    {
        'path': '/health',
        'methods': ['GET'],
        'processor': 'user_processor',
        'operation': 'health_check',
        'description': 'System health check'
    },
    
    # User Management
    {
        'path': '/user/profile',
        'methods': ['GET'],
        'processor': 'user_processor',
        'operation': 'get_current_user',
        'description': 'Get current user profile'
    },
    {
        'path': '/user/profile',
        'methods': ['PUT'],
        'processor': 'user_processor',
        'operation': 'update_user_profile',
        'description': 'Update user profile'
    },
    
    # Doctor Management
    {
        'path': '/doctors',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_doctors',
        'description': 'Get list of doctors'
    },
    {
        'path': '/doctors/{doctor_id}',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_doctor',
        'description': 'Get doctor details by ID'
    },
    {
        'path': '/doctors/{doctor_id}',
        'methods': ['PUT'],
        'processor': 'doctor_processor',
        'operation': 'update_doctor',
        'description': 'Update doctor information'
    },
    {
        'path': '/doctors',
        'methods': ['POST'],
        'processor': 'doctor_processor',
        'operation': 'create_doctor',
        'description': 'Create new doctor'
    },
    {
        'path': '/doctors/{doctor_id}/schedule',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_doctor_schedule',
        'description': 'Get doctor schedule'
    },
    {
        'path': '/doctors/{doctor_id}/schedule',
        'methods': ['PUT'],
        'processor': 'doctor_processor',
        'operation': 'update_doctor_schedule',
        'description': 'Update doctor schedule'
    },
    {
        'path': '/doctors/{doctor_id}/availability',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_doctor_availability',
        'description': 'Get doctor availability'
    },
    
    # Appointment Management
    {
        'path': '/appointments',
        'methods': ['GET'],
        'processor': 'appointment_processor',
        'operation': 'get_appointments',
        'description': 'Get appointments list'
    },
    {
        'path': '/appointments',
        'methods': ['POST'],
        'processor': 'appointment_processor',
        'operation': 'create_appointment',
        'description': 'Create new appointment'
    },
    {
        'path': '/appointments/{appointment_id}',
        'methods': ['GET'],
        'processor': 'appointment_processor',
        'operation': 'get_appointment',
        'description': 'Get appointment details'
    },
    {
        'path': '/appointments/{appointment_id}',
        'methods': ['PUT'],
        'processor': 'appointment_processor',
        'operation': 'update_appointment',
        'description': 'Update appointment'
    },
    {
        'path': '/appointments/{appointment_id}',
        'methods': ['DELETE'],
        'processor': 'appointment_processor',
        'operation': 'cancel_appointment',
        'description': 'Cancel appointment'
    },
    {
        'path': '/appointments/{appointment_id}/status',
        'methods': ['PUT'],
        'processor': 'appointment_processor',
        'operation': 'update_appointment_status',
        'description': 'Update appointment status'
    },
    {
        'path': '/appointments/doctor/{doctor_id}',
        'methods': ['GET'],
        'processor': 'appointment_processor',
        'operation': 'get_doctor_appointments',
        'description': 'Get appointments for a specific doctor'
    },
    {
        'path': '/appointments/patient/{patient_id}',
        'methods': ['GET'],
        'processor': 'appointment_processor',
        'operation': 'get_patient_appointments',
        'description': 'Get appointments for a specific patient'
    },
    {
        'path': '/appointments/today',
        'methods': ['GET'],
        'processor': 'appointment_processor',
        'operation': 'get_today_appointments',
        'description': 'Get today\'s appointments'
    },
    {
        'path': '/appointments/upcoming',
        'methods': ['GET'],
        'processor': 'appointment_processor',
        'operation': 'get_upcoming_appointments',
        'description': 'Get upcoming appointments'
    },
    
    # Patient Management (limited for doctor features)
    {
        'path': '/patients',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_patients',
        'description': 'Get patients list (for doctors)'
    },
    {
        'path': '/patients/{patient_id}',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_patient',
        'description': 'Get patient details'
    },
    {
        'path': '/patients',
        'methods': ['POST'],
        'processor': 'doctor_processor',
        'operation': 'create_patient',
        'description': 'Create new patient'
    },
    {
        'path': '/patients/{patient_id}',
        'methods': ['PUT'],
        'processor': 'doctor_processor',
        'operation': 'update_patient',
        'description': 'Update patient information'
    },
    {
        'path': '/patients/{patient_id}/history',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_patient_history',
        'description': 'Get patient medical history'
    },
    {
        'path': '/patients/{patient_id}/notes',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_patient_notes',
        'description': 'Get patient clinical notes'
    },
    {
        'path': '/patients/{patient_id}/notes',
        'methods': ['POST'],
        'processor': 'doctor_processor',
        'operation': 'add_patient_note',
        'description': 'Add clinical note for patient'
    },
    {
        'path': '/patients/{patient_id}/prescriptions',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_patient_prescriptions',
        'description': 'Get patient prescriptions'
    },
    {
        'path': '/patients/{patient_id}/prescriptions',
        'methods': ['POST'],
        'processor': 'doctor_processor',
        'operation': 'add_prescription',
        'description': 'Add prescription for patient'
    },
    
    # Dashboard and Analytics
    {
        'path': '/dashboard/stats',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_dashboard_stats',
        'description': 'Get dashboard statistics'
    },
    {
        'path': '/dashboard/recent-activity',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'get_recent_activity',
        'description': 'Get recent activity'
    },
    
    # Search endpoints
    {
        'path': '/search/patients',
        'methods': ['GET'],
        'processor': 'doctor_processor',
        'operation': 'search_patients',
        'description': 'Search patients'
    },
    {
        'path': '/search/appointments',
        'methods': ['GET'],
        'processor': 'appointment_processor',
        'operation': 'search_appointments',
        'description': 'Search appointments'
    }
]

# Route validation configuration
ROUTE_PERMISSIONS = {
    # Admin routes (future use)
    'admin_routes': [
        '/doctors',  # POST - create doctor
        '/users',    # Management routes
    ],
    
    # Doctor routes
    'doctor_routes': [
        '/patients',
        '/appointments',
        '/dashboard',
        '/search'
    ],
    
    # Common routes (all authenticated users)
    'common_routes': [
        '/health',
        '/user/profile'
    ]
}

# HTTP method configurations
HTTP_METHODS = {
    'GET': 'Read operation',
    'POST': 'Create operation',
    'PUT': 'Update operation',
    'DELETE': 'Delete operation',
    'PATCH': 'Partial update operation'
}

# Response format configurations
RESPONSE_FORMATS = {
    'success': {
        'status': 'success',
        'data': {},
        'message': ''
    },
    'error': {
        'status': 'error',
        'error': '',
        'code': ''
    }
}


def get_route_by_path_and_method(path: str, method: str) -> dict:
    """
    Get route configuration by path and method
    
    Args:
        path: Request path
        method: HTTP method
        
    Returns:
        Route configuration or None
    """
    for route in API_ROUTES:
        if route['path'] == path and method in route['methods']:
            return route
    return None


def get_routes_by_processor(processor_name: str) -> list:
    """
    Get all routes for a specific processor
    
    Args:
        processor_name: Name of the processor
        
    Returns:
        List of routes
    """
    return [route for route in API_ROUTES if route['processor'] == processor_name]


def validate_route_permissions(path: str, user_role: str) -> bool:
    """
    Validate if user role has access to the route
    
    Args:
        path: Request path
        user_role: User role
        
    Returns:
        True if access allowed
    """
    # For now, allow doctor role to access all routes except admin
    if user_role == 'doctor':
        return not any(path.startswith(admin_path) for admin_path in ROUTE_PERMISSIONS['admin_routes'])
    
    # Allow common routes for all users
    return any(path.startswith(common_path) for common_path in ROUTE_PERMISSIONS['common_routes'])
