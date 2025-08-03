"""
Authentication Configuration for Hospitron Hospital Management System
Defines authentication and authorization settings.
"""

# Cognito User Pool Configuration
COGNITO_CONFIG = {
    'user_pool_name': 'hospitron-user-pool',
    'user_pool_client_name': 'hospitron-user-pool-client',
    'domain_prefix': 'hospitron-auth',
    
    # Password policy
    'password_policy': {
        'min_length': 8,
        'require_lowercase': True,
        'require_uppercase': True,
        'require_numbers': True,
        'require_symbols': True,
        'temp_password_validity_days': 7
    },
    
    # User attributes
    'standard_attributes': [
        'email',
        'given_name',
        'family_name',
        'phone_number'
    ],
    
    # Custom attributes for hospital roles
    'custom_attributes': [
        {
            'name': 'role',
            'type': 'String',
            'mutable': True
        },
        {
            'name': 'department',
            'type': 'String',
            'mutable': True
        },
        {
            'name': 'employee_id',
            'type': 'String',
            'mutable': False
        },
        {
            'name': 'specialization',
            'type': 'String',
            'mutable': True
        }
    ],
    
    # Sign-up and verification
    'auto_verify': ['email'],
    'self_sign_up': False,  # Admin creates accounts
    
    # MFA settings
    'mfa': 'OPTIONAL',
    'mfa_second_factor': ['SMS', 'SOFTWARE_TOKEN'],
    
    # Account recovery
    'account_recovery': ['verified_email', 'verified_phone_number']
}

# User roles and permissions
USER_ROLES = {
    'admin': {
        'description': 'System Administrator',
        'permissions': ['all']
    },
    'doctor': {
        'description': 'Medical Doctor',
        'permissions': [
            'read_patients',
            'write_patients',
            'read_appointments',
            'write_appointments',
            'read_medical_records',
            'write_medical_records',
            'prescribe_medication'
        ]
    },
    'nurse': {
        'description': 'Registered Nurse',
        'permissions': [
            'read_patients',
            'update_patient_vitals',
            'read_appointments',
            'read_medical_records',
            'write_nursing_notes'
        ]
    },
    'receptionist': {
        'description': 'Front Desk Receptionist',
        'permissions': [
            'read_patients',
            'register_patients',
            'read_appointments',
            'write_appointments',
            'billing'
        ]
    },
    'lab_staff': {
        'description': 'Laboratory Staff',
        'permissions': [
            'read_lab_requests',
            'write_lab_results',
            'read_patient_samples'
        ]
    },
    'pharmacist': {
        'description': 'Pharmacist',
        'permissions': [
            'read_prescriptions',
            'dispense_medication',
            'manage_inventory'
        ]
    },
    'patient': {
        'description': 'Patient',
        'permissions': [
            'read_own_records',
            'book_appointments',
            'view_prescriptions'
        ]
    }
}

# JWT Token Configuration
JWT_CONFIG = {
    'token_validity': {
        'access_token_validity_minutes': 60,
        'id_token_validity_minutes': 60,
        'refresh_token_validity_days': 30
    },
    
    'token_claims': {
        'email': True,
        'given_name': True,
        'family_name': True,
        'custom:role': True,
        'custom:department': True,
        'custom:employee_id': True
    }
}

# OAuth Configuration (if needed later)
OAUTH_CONFIG = {
    'enabled': False,  # Disabled for now
    'providers': [],
    'scopes': ['email', 'openid', 'profile']
}

# Lambda trigger configuration
LAMBDA_TRIGGERS = {
    'pre_authentication': {
        'enabled': True,
        'description': 'Pre-authentication validation'
    },
    'post_authentication': {
        'enabled': True,
        'description': 'Post-authentication processing'
    },
    'pre_token_generation': {
        'enabled': True,
        'description': 'Custom claims injection'
    },
    'post_confirmation': {
        'enabled': True,
        'description': 'Post user confirmation processing'
    }
}

# Security settings
SECURITY_CONFIG = {
    'device_configuration': {
        'challenge_required_on_new_device': True,
        'device_only_remembered_on_user_prompt': True
    },
    
    'risk_configuration': {
        'compromised_credentials_risk_configuration': {
            'actions': {
                'event_action': 'BLOCK'
            }
        },
        'account_takeover_risk_configuration': {
            'notify_configuration': {
                'block_email': True,
                'bounce_email': True,
                'source_arn': None  # Set during deployment
            }
        }
    },
    
    'user_pool_add_ons': {
        'advanced_security_mode': 'ENFORCED'
    }
}

# Environment-specific overrides
ENVIRONMENT_CONFIG = {
    'dev': {
        'mfa': 'OPTIONAL',
        'advanced_security_mode': 'AUDIT',
        'self_sign_up': True,  # Allow self-signup in dev
        'password_policy': {
            'min_length': 6,
            'require_symbols': False
        }
    },
    'staging': {
        'mfa': 'REQUIRED',
        'advanced_security_mode': 'ENFORCED',
        'self_sign_up': False
    },
    'prod': {
        'mfa': 'REQUIRED',
        'advanced_security_mode': 'ENFORCED',
        'self_sign_up': False,
        'password_policy': {
            'min_length': 12,
            'require_symbols': True
        }
    }
}

def get_config_for_environment(environment: str = 'dev') -> dict:
    """
    Get authentication configuration for specific environment
    
    Args:
        environment: Environment name (dev/staging/prod)
        
    Returns:
        Merged configuration
    """
    base_config = {
        'cognito': COGNITO_CONFIG,
        'roles': USER_ROLES,
        'jwt': JWT_CONFIG,
        'oauth': OAUTH_CONFIG,
        'triggers': LAMBDA_TRIGGERS,
        'security': SECURITY_CONFIG
    }
    
    # Apply environment-specific overrides
    env_overrides = ENVIRONMENT_CONFIG.get(environment, {})
    if env_overrides:
        # Override cognito config
        if 'mfa' in env_overrides:
            base_config['cognito']['mfa'] = env_overrides['mfa']
        if 'self_sign_up' in env_overrides:
            base_config['cognito']['self_sign_up'] = env_overrides['self_sign_up']
        if 'password_policy' in env_overrides:
            base_config['cognito']['password_policy'].update(env_overrides['password_policy'])
        
        # Override security config
        if 'advanced_security_mode' in env_overrides:
            base_config['security']['user_pool_add_ons']['advanced_security_mode'] = env_overrides['advanced_security_mode']
    
    return base_config
