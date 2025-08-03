"""
Helper functions for Cognito authentication in hospital management system Lambda functions.
Provides utilities to extract and validate user details from Cognito tokens.
Adapted for healthcare-specific roles and permissions.
"""

import os
import json
import logging
import boto3
from typing import Dict, List, Optional, Union, Tuple
from botocore.exceptions import ClientError

# Configure logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
USER_POOL_ID = os.environ.get('USER_POOL_ID')
USER_POOL_CLIENT_ID = os.environ.get('USER_POOL_CLIENT_ID')
COGNITO_REGION = os.environ.get('COGNITO_REGION')
COGNITO_AUTH_ENABLED = os.environ.get('COGNITO_AUTH_ENABLED', 'false').lower() == 'true'


def get_user_details_from_event(event: Dict) -> Dict:
    """
    Extract user details from API Gateway event after Cognito authorization.
    
    The function extracts claims from the JWT token that was validated by the
    API Gateway Cognito authorizer. These claims include user ID, email, groups,
    and other attributes from the token.
    
    Args:
        event: API Gateway Lambda proxy event
        
    Returns:
        Dictionary containing user details from Cognito claims
    """
    user_details = {
        'user_id': None,
        'email': None,
        'first_name': None,
        'last_name': None,
        'name': None,
        'role': None,
        'groups': [],
        'authenticated': False,
        'claims': {}
    }
    
    # Check if authentication is enabled and authorizer is present
    if not COGNITO_AUTH_ENABLED:
        logger.info("Cognito authentication is disabled")
        return user_details
        
    # Extract claims from event
    try:
        if ('requestContext' in event and 
            'authorizer' in event['requestContext'] and 
            'claims' in event['requestContext']['authorizer']):
            
            claims = event['requestContext']['authorizer']['claims']
            
            # Extract basic user information
            user_details['user_id'] = claims.get('sub')
            user_details['email'] = claims.get('email')
            user_details['authenticated'] = True
            user_details['claims'] = claims
            
            # Extract name information from Cognito claims
            user_details['first_name'] = claims.get('given_name', '')
            user_details['last_name'] = claims.get('family_name', '')
            
            # Compute full name from first and last names
            if user_details['first_name'] or user_details['last_name']:
                user_details['name'] = f"{user_details['first_name']} {user_details['last_name']}".strip()
            else:
                # Fallback to name claim if available
                user_details['name'] = claims.get('name', '')
            
            # Extract groups - could be a string or list depending on number of groups
            groups = claims.get('cognito:groups', '')
            if isinstance(groups, str):
                if groups:  # Non-empty string - single group
                    user_details['groups'] = [item.strip() for item in groups.split(',')]
            else:  # Already a list
                user_details['groups'] = groups
                
            # Set primary role from groups (first valid healthcare role)
            from helpers.common_helper.auth_helper import RoleBasedAuth
            for group in user_details['groups']:
                if RoleBasedAuth.validate_role(group):
                    user_details['role'] = group
                    break
                
            logger.info(f"Extracted user details from token: {user_details['email']} ({user_details['name']}) with role {user_details['role']} and groups {user_details['groups']}")
            
    except Exception as e:
        logger.error(f"Error extracting user details from event: {str(e)}")
        
    return user_details


def validate_user_access(user_details: Dict, required_roles: List[str] = None) -> Tuple[bool, str]:
    """
    Validate if a user has access based on their role membership.
    Adapted for hospital management system roles.
    
    Args:
        user_details: User details dictionary from get_user_details_from_event()
        required_roles: List of roles that have access, if None, authentication is sufficient
        
    Returns:
        Tuple of (access_granted: bool, message: str)
    """
    if not COGNITO_AUTH_ENABLED:
        return True, "Authentication disabled"
        
    if not user_details['authenticated']:
        return False, "User is not authenticated"
    
    # If no specific roles are required, just being authenticated is enough
    if not required_roles:
        return True, "No specific role membership required"
    
    # Check if user has any of the required roles
    user_role = user_details.get('role')
    if not user_role:
        return False, "User has no assigned role"
        
    # Use role hierarchy to check permissions
    from helpers.common_helper.auth_helper import RoleBasedAuth
    for required_role in required_roles:
        if RoleBasedAuth.has_permission(user_role, required_role):
            return True, f"User has required role access: {user_role}"
    
    return False, f"User role {user_role} does not have access to any of required roles: {required_roles}"


def get_additional_user_attributes(user_id: str) -> Optional[Dict]:
    """
    Get additional user attributes directly from Cognito User Pool.
    This is useful when you need attributes not included in the JWT token.
    
    Args:
        user_id: Cognito user ID (sub claim from token)
        
    Returns:
        Dictionary of user attributes or None if not found
    """
    if not USER_POOL_ID or not COGNITO_REGION:
        logger.warning("Missing Cognito configuration for additional attribute retrieval")
        return None
        
    try:
        # Initialize Cognito Identity Provider client
        cognito_client = boto3.client('cognito-idp', region_name=COGNITO_REGION)
        
        # Get user details
        response = cognito_client.admin_get_user(
            UserPoolId=USER_POOL_ID,
            Username=user_id
        )
        
        # Extract user attributes
        user_attributes = {}
        for attr in response.get('UserAttributes', []):
            user_attributes[attr['Name']] = attr['Value']
            
        return {
            'username': response.get('Username'),
            'user_status': response.get('UserStatus'),
            'enabled': response.get('Enabled', False),
            'created_date': response.get('UserCreateDate'),
            'last_modified_date': response.get('UserLastModifiedDate'),
            'attributes': user_attributes
        }
        
    except ClientError as e:
        logger.error(f"Error retrieving user details from Cognito: {str(e)}")
        return None


def update_user_group(user_id: str, group_name: str, action: str = 'add') -> bool:
    """
    Add or remove a user from a Cognito user group.
    
    Args:
        user_id: Cognito user ID (sub claim from token)
        group_name: Name of the group (must be valid hospital role)
        action: Either 'add' or 'remove'
        
    Returns:
        True if successful, False otherwise
    """
    if not USER_POOL_ID or not COGNITO_REGION:
        logger.warning("Missing Cognito configuration for group management")
        return False
        
    # Validate the group name is a valid hospital role
    from helpers.common_helper.auth_helper import RoleBasedAuth
    if not RoleBasedAuth.validate_role(group_name):
        logger.error(f"Invalid hospital role: {group_name}")
        return False
        
    try:
        # Initialize Cognito Identity Provider client
        cognito_client = boto3.client('cognito-idp', region_name=COGNITO_REGION)
        
        if action.lower() == 'add':
            # Add user to group
            cognito_client.admin_add_user_to_group(
                UserPoolId=USER_POOL_ID,
                Username=user_id,
                GroupName=group_name
            )
            logger.info(f"User {user_id} added to hospital role group {group_name}")
            return True
            
        elif action.lower() == 'remove':
            # Remove user from group
            cognito_client.admin_remove_user_from_group(
                UserPoolId=USER_POOL_ID,
                Username=user_id,
                GroupName=group_name
            )
            logger.info(f"User {user_id} removed from hospital role group {group_name}")
            return True
            
        else:
            logger.error(f"Invalid action: {action}. Must be 'add' or 'remove'")
            return False
            
    except ClientError as e:
        logger.error(f"Error managing user group: {str(e)}")
        return False


def get_user_groups(user_id: str) -> List[str]:
    """
    Get a list of groups that a user belongs to directly from Cognito.
    
    Args:
        user_id: Cognito user ID (sub claim from token)
        
    Returns:
        List of group names
    """
    if not USER_POOL_ID or not COGNITO_REGION:
        logger.warning("Missing Cognito configuration for group retrieval")
        return []
        
    try:
        # Initialize Cognito Identity Provider client
        cognito_client = boto3.client('cognito-idp', region_name=COGNITO_REGION)
        
        # Get user groups
        response = cognito_client.admin_list_groups_for_user(
            UserPoolId=USER_POOL_ID,
            Username=user_id
        )
        
        # Extract group names
        groups = [group['GroupName'] for group in response.get('Groups', [])]
        return groups
        
    except ClientError as e:
        logger.error(f"Error retrieving user groups from Cognito: {str(e)}")
        return []


def auto_register_user(user_details: Dict) -> Dict:
    """
    Auto-register a new user with default Patient role in both Cognito and database.
    In hospital management, new users are typically registered as Patients by default.
    
    Args:
        user_details: User details dictionary from get_user_details_from_event()
        
    Returns:
        Dictionary with registration result
    """
    from config.hospital_config import AUTO_REGISTRATION_ENABLED, DEFAULT_AUTO_REGISTRATION_ROLE
    
    if not AUTO_REGISTRATION_ENABLED:
        return {"success": False, "message": "Auto-registration is disabled"}
    
    if not user_details.get('authenticated'):
        return {"success": False, "message": "User is not authenticated"}
    
    user_id = user_details.get('user_id')
    email = user_details.get('email')
    
    if not user_id or not email:
        return {"success": False, "message": "Missing user ID or email"}
    
    try:
        # Step 1: Add user to default role group in Cognito
        cognito_success = update_user_group(user_id, DEFAULT_AUTO_REGISTRATION_ROLE, 'add')
        
        if not cognito_success:
            return {"success": False, "message": "Failed to add user to Cognito role group"}
        
        # Step 2: Register user in database
        try:
            from sync_processors.user_processor import UserProcessor
            user_processor = UserProcessor()
            
            # Build payload for database registration
            db_payload = {
                "user_id": user_id,
                "email": email,
                "first_name": user_details.get('first_name', ''),
                "last_name": user_details.get('last_name', ''),
                "name": user_details.get('name', ''),
                "role": DEFAULT_AUTO_REGISTRATION_ROLE,
                "auth_provider": "Cognito"
            }
            
            # Call the auto-registration method
            db_result = user_processor._auto_register_user(db_payload)
            
            if db_result.get('success', False):
                logger.info(f"Successfully registered user {email} in database with role {DEFAULT_AUTO_REGISTRATION_ROLE}")
            else:
                logger.warning(f"Database registration failed for user {email}: {db_result.get('message', 'Unknown error')}")
                # Continue with Cognito registration even if database fails
            
        except Exception as db_e:
            logger.error(f"Error registering user {email} in database: {str(db_e)}")
            # Continue with Cognito registration even if database fails
        
        # Step 3: Update user_details with new role and group
        if 'groups' not in user_details:
            user_details['groups'] = []
        if DEFAULT_AUTO_REGISTRATION_ROLE not in user_details['groups']:
            user_details['groups'].append(DEFAULT_AUTO_REGISTRATION_ROLE)
        user_details['role'] = DEFAULT_AUTO_REGISTRATION_ROLE
        
        logger.info(f"Auto-registered user {email} with hospital role {DEFAULT_AUTO_REGISTRATION_ROLE}")
        return {
            "success": True, 
            "message": f"User auto-registered with {DEFAULT_AUTO_REGISTRATION_ROLE} role",
            "role_added": DEFAULT_AUTO_REGISTRATION_ROLE
        }
            
    except Exception as e:
        logger.error(f"Error in auto-registration for user {email}: {str(e)}")
        return {"success": False, "message": f"Auto-registration failed: {str(e)}"}


def ensure_user_has_role(user_details: Dict) -> Dict:
    """
    Ensure user has at least one role, adding default if needed.
    
    Args:
        user_details: User details dictionary from get_user_details_from_event()
        
    Returns:
        Updated user_details with role ensured
    """
    from config.hospital_config import DEFAULT_AUTO_REGISTRATION_ROLE
    
    if not user_details.get('authenticated'):
        return user_details
    
    # If user has no role, try to get groups from Cognito directly
    if not user_details.get('role'):
        user_id = user_details.get('user_id')
        if user_id:
            fresh_groups = get_user_groups(user_id)
            user_details['groups'] = fresh_groups
            
            # Set role from first valid hospital role in groups
            from helpers.common_helper.auth_helper import RoleBasedAuth
            for group in fresh_groups:
                if RoleBasedAuth.validate_role(group):
                    user_details['role'] = group
                    break
                    
            logger.info(f"Refreshed groups and role for user {user_details.get('email')}: {fresh_groups}, role: {user_details.get('role')}")
    
    # If still no role, auto-register with default role
    if not user_details.get('role'):
        logger.info(f"User {user_details.get('email')} has no role, attempting auto-registration")
        registration_result = auto_register_user(user_details)
        
        if registration_result.get('success'):
            logger.info(f"Successfully auto-registered user {user_details.get('email')} with role {registration_result.get('role_added')}")
        else:
            logger.warning(f"Auto-registration failed for user {user_details.get('email')}: {registration_result.get('message')}")
    
    return user_details


def validate_patient_access(user_details: Dict, patient_id: str = None) -> Tuple[bool, str]:
    """
    Validate if a user can access patient data.
    
    Args:
        user_details: User details dictionary
        patient_id: ID of the patient whose data is being accessed
        
    Returns:
        Tuple of (access_granted: bool, message: str)
    """
    if not user_details.get('authenticated'):
        return False, "User is not authenticated"
        
    user_role = user_details.get('role')
    user_id = user_details.get('user_id')
    
    from helpers.common_helper.auth_helper import RoleBasedAuth
    
    if RoleBasedAuth.can_access_patient_data(user_role, patient_id, user_id):
        return True, "Access granted to patient data"
    else:
        return False, "Access denied: Insufficient privileges to access patient data"


# Example usage in hospital management Lambda handler:
"""
def lambda_handler(event, context):
    # Extract user details from the event
    user = cognito_helper.get_user_details_from_event(event)
    
    # Ensure user has a role (auto-register if needed)
    user = cognito_helper.ensure_user_has_role(user)
    
    # Check if the user has access to this endpoint (e.g., doctor-only endpoint)
    has_access, message = cognito_helper.validate_user_access(
        user, 
        required_roles=['Doctor', 'Nurse', 'Admin']
    )
    
    if not has_access:
        return {
            'statusCode': 403,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': message})
        }
    
    # For patient data access, validate patient-specific permissions
    patient_id = event.get('pathParameters', {}).get('patient_id')
    if patient_id:
        can_access_patient, patient_message = cognito_helper.validate_patient_access(user, patient_id)
        if not can_access_patient:
            return {
                'statusCode': 403,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({'error': patient_message})
            }
    
    # Process the request with user context
    # ...
    
    # Include user information in response if needed
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json'},
        'body': json.dumps({
            'message': 'Success',
            'user': {
                'id': user['user_id'],
                'email': user['email'],
                'role': user['role'],
                'name': user['name']
            }
        })
    }
"""
