"""
Authorization helper for role-based access control in hospital management system.
Provides comprehensive access control for healthcare-specific roles and operations.
"""

import functools
from typing import Dict, List, Callable, Any, Optional, Union, Set

from helpers.common_helper.logger_helper import LoggerHelper
from helpers.common_helper.auth_context import AuthContext, AuthContextService

logger = LoggerHelper(__name__).get_logger()

class AuthorizationError(Exception):
    """Exception raised for authorization failures."""
    pass

class RoleBasedAuth:
    """
    Hospital management role-based authorization system.
    Provides decorators and utilities for enforcing healthcare-specific access control.
    """
    
    # Hospital role hierarchy (higher roles include permissions of lower roles)
    ROLE_HIERARCHY = {
        "Admin": {"Doctor", "Nurse", "Receptionist", "Lab Staff", "Pharmacist", "Patient"},
        "Doctor": {"Patient"},  # Doctors can access patient data
        "Nurse": {"Patient"},   # Nurses can access patient data
        "Receptionist": {"Patient"},  # Receptionists need basic patient access
        "Lab Staff": {"Patient"},     # Lab staff need patient access for results
        "Pharmacist": {"Patient"},    # Pharmacists need patient access for prescriptions
        "Patient": set(),       # Patients have no inherited permissions
    }
    
    # Standard role definitions for hospital management
    VALID_ROLES = {"Admin", "Doctor", "Nurse", "Receptionist", "Lab Staff", "Pharmacist", "Patient"}
    
    # Role-specific permissions mapping
    ROLE_PERMISSIONS = {
        "Admin": {
            "manage_users", "view_all_patients", "modify_system_settings",
            "generate_reports", "manage_departments", "view_audit_logs"
        },
        "Doctor": {
            "view_patient_records", "modify_patient_records", "prescribe_medication",
            "order_lab_tests", "view_lab_results", "schedule_appointments",
            "admit_discharge_patients", "create_diagnosis"
        },
        "Nurse": {
            "view_patient_records", "modify_patient_records", "administer_medication",
            "record_vitals", "update_treatment_progress", "view_lab_results"
        },
        "Receptionist": {
            "register_patients", "schedule_appointments", "generate_bills",
            "collect_payments", "manage_appointment_queue"
        },
        "Lab Staff": {
            "view_lab_requests", "update_lab_results", "mark_samples_collected",
            "generate_lab_reports"
        },
        "Pharmacist": {
            "view_prescriptions", "dispense_medication", "manage_inventory",
            "update_stock_levels", "generate_pharmacy_bills"
        },
        "Patient": {
            "view_own_records", "book_appointments", "view_prescriptions",
            "download_reports", "make_payments"
        }
    }
    
    @classmethod
    def validate_role(cls, role: str) -> bool:
        """
        Validates if a role is recognized by the hospital management system.
        
        Args:
            role: Role name to validate
            
        Returns:
            Boolean indicating if role is valid
        """
        return role in cls.VALID_ROLES
    
    @classmethod
    def has_permission(cls, user_role: str, required_role: str) -> bool:
        """
        Check if a user with the given role has permissions of the required role.
        
        Args:
            user_role: The role of the user
            required_role: The role required for the operation
            
        Returns:
            Boolean indicating if the user has necessary permission
        """
        # Same role always has permission
        if user_role == required_role:
            return True
            
        # Check role hierarchy
        if user_role in cls.ROLE_HIERARCHY:
            if required_role in cls.ROLE_HIERARCHY[user_role]:
                return True
                
        return False
    
    @classmethod
    def has_specific_permission(cls, user_role: str, permission: str) -> bool:
        """
        Check if a user role has a specific permission.
        
        Args:
            user_role: The role of the user
            permission: The specific permission to check
            
        Returns:
            Boolean indicating if the user has the specific permission
        """
        if user_role not in cls.ROLE_PERMISSIONS:
            return False
            
        return permission in cls.ROLE_PERMISSIONS[user_role]
    
    @classmethod
    def get_user_permissions(cls, role: str) -> Set[str]:
        """
        Get all permissions/roles a user with the given role has.
        
        Args:
            role: The role of the user
            
        Returns:
            Set of all roles the user inherits permissions from
        """
        permissions = {role}  # User always has their own role
        
        # Add inherited permissions
        if role in cls.ROLE_HIERARCHY:
            permissions.update(cls.ROLE_HIERARCHY[role])
            
        return permissions
    
    @classmethod
    def get_specific_permissions(cls, role: str) -> Set[str]:
        """
        Get all specific permissions for a role.
        
        Args:
            role: The role to get permissions for
            
        Returns:
            Set of specific permissions for the role
        """
        return cls.ROLE_PERMISSIONS.get(role, set())
    
    @classmethod
    def can_access_patient_data(cls, user_role: str, patient_id: str = None, user_id: str = None) -> bool:
        """
        Check if a user can access patient data.
        
        Args:
            user_role: The role of the user
            patient_id: ID of the patient whose data is being accessed
            user_id: ID of the user making the request
            
        Returns:
            Boolean indicating if access is allowed
        """
        # Admin, Doctor, Nurse, Lab Staff, Pharmacist can access all patient data
        if user_role in ["Admin", "Doctor", "Nurse", "Lab Staff", "Pharmacist"]:
            return True
            
        # Receptionist can access basic patient data for appointments and billing
        if user_role == "Receptionist":
            return True
            
        # Patients can only access their own data
        if user_role == "Patient" and patient_id and user_id:
            return patient_id == user_id
            
        return False
    
    @staticmethod
    def require_role(required_roles: Union[str, List[str]]):
        """
        Decorator to enforce role-based access control on functions.
        Works with the AuthContext POJO for hospital management.
        
        Args:
            required_roles: Single role or list of roles that are allowed to access
            
        Returns:
            Decorated function that checks role before execution
        
        Example:
        ```
        @RoleBasedAuth.require_role("Doctor")
        def prescribe_medication(payload):
            # Only doctors can prescribe medication
            pass
        
        @RoleBasedAuth.require_role(["Doctor", "Nurse"])
        def access_patient_records(payload):
            # Both doctors and nurses can access patient records
            pass
        ```
        """
        # Convert single role to list for unified handling
        if isinstance(required_roles, str):
            required_roles = [required_roles]
            
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                # Get auth context from payload
                auth_context = None
                
                # Check kwargs for auth_context or payload with auth_context
                if 'auth_context' in kwargs:
                    auth_context = kwargs['auth_context']
                elif 'payload' in kwargs and isinstance(kwargs['payload'], dict):
                    auth_context = AuthContext.from_payload(kwargs['payload'])
                
                # If not found in kwargs, try to find in args
                if auth_context is None:
                    for arg in args:
                        if isinstance(arg, AuthContext):
                            auth_context = arg
                            break
                        elif isinstance(arg, dict):
                            extracted = AuthContext.from_payload(arg)
                            if extracted.is_authenticated():
                                auth_context = extracted
                                break
                
                # If we couldn't find a context or role, we can't authorize
                if auth_context is None or not auth_context.is_authenticated():
                    logger.error("Authorization failed: No authenticated user found")
                    raise AuthorizationError("Authentication required for this operation")
                
                if auth_context.role is None:
                    logger.error("Authorization failed: No user role found")
                    raise AuthorizationError("User role required for authorization")
                
                # Check if the user's role is in the list of required roles
                for role in required_roles:
                    if auth_context.has_permission(role):
                        logger.info(f"Access granted: User {auth_context.user_id} with role {auth_context.role} accessing function requiring {required_roles}")
                        return func(*args, **kwargs)
                        
                logger.warning(f"Authorization failed: User {auth_context.user_id} with role {auth_context.role} attempted to access function requiring roles {required_roles}")
                raise AuthorizationError(f"Access denied: {auth_context.role} role does not have required permissions")
                
            return wrapper
        return decorator
    
    @staticmethod
    def require_permission(required_permissions: Union[str, List[str]]):
        """
        Decorator to enforce permission-based access control on functions.
        
        Args:
            required_permissions: Single permission or list of permissions required
            
        Returns:
            Decorated function that checks permissions before execution
        """
        if isinstance(required_permissions, str):
            required_permissions = [required_permissions]
            
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                auth_context = None
                
                # Extract auth context similar to require_role
                if 'auth_context' in kwargs:
                    auth_context = kwargs['auth_context']
                elif 'payload' in kwargs and isinstance(kwargs['payload'], dict):
                    auth_context = AuthContext.from_payload(kwargs['payload'])
                
                if auth_context is None:
                    for arg in args:
                        if isinstance(arg, AuthContext):
                            auth_context = arg
                            break
                        elif isinstance(arg, dict):
                            extracted = AuthContext.from_payload(arg)
                            if extracted.is_authenticated():
                                auth_context = extracted
                                break
                
                if auth_context is None or not auth_context.is_authenticated():
                    raise AuthorizationError("Authentication required for this operation")
                
                # Check if user has any of the required permissions
                user_permissions = RoleBasedAuth.get_specific_permissions(auth_context.role)
                for permission in required_permissions:
                    if permission in user_permissions:
                        return func(*args, **kwargs)
                
                raise AuthorizationError(f"Access denied: Missing required permissions {required_permissions}")
                
            return wrapper
        return decorator

# Convenience aliases
require_role = RoleBasedAuth.require_role
require_permission = RoleBasedAuth.require_permission
validate_role = RoleBasedAuth.validate_role

# Expose helper functions from AuthContextService for convenience
get_authenticated_user = AuthContextService.get_authenticated_user
get_authenticated_user_id = AuthContextService.get_authenticated_user_id
get_authenticated_user_role = AuthContextService.get_authenticated_user_role
ensure_authenticated = AuthContextService.ensure_authenticated
ensure_role = AuthContextService.ensure_role
ensure_patient_data_access = AuthContextService.ensure_patient_data_access
ensure_medical_record_access = AuthContextService.ensure_medical_record_access

# Hospital-specific convenience decorators
def require_doctor(func):
    """Decorator requiring Doctor role."""
    return require_role("Doctor")(func)

def require_medical_staff(func):
    """Decorator requiring Doctor or Nurse role."""
    return require_role(["Doctor", "Nurse"])(func)

def require_admin(func):
    """Decorator requiring Admin role."""
    return require_role("Admin")(func)

def require_patient_access(func):
    """Decorator for functions that need patient data access."""
    return require_role(["Admin", "Doctor", "Nurse", "Receptionist", "Lab Staff", "Pharmacist"])(func)
