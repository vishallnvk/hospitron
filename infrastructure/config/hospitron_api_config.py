"""
API Configuration for Hospitron Hospital Management System
Defines API Gateway and Lambda configuration settings.
"""

# Lambda Configuration
LAMBDA_CONFIG = {
    'function_name': 'hospitron-api-handler',
    'description': 'Hospital Management System API Handler',
    'runtime': 'python3.9',
    'handler': 'lambda_function.lambda_handler',
    'timeout': 30,
    'memory_size': 512,
    
    # Environment variables
    'environment_variables': {
        'LOG_LEVEL': 'INFO',
        'STAGE': 'dev',
        'CORS_ORIGINS': '*',
        'MAX_ITEMS_PER_PAGE': '50',
        'DEFAULT_PAGE_SIZE': '20'
    },
    
    # VPC Configuration (if needed for RDS)
    'vpc_config': {
        'enabled': False,  # Enable when RDS is added
        'subnet_selection': 'PRIVATE_WITH_NAT',
        'security_group_ids': []
    },
    
    # Dead letter queue
    'dead_letter_queue_enabled': True,
    
    # Reserved concurrency
    'reserved_concurrency': None,  # No limit initially
    
    # Provisioned concurrency
    'provisioned_concurrency': None  # Not needed initially
}

# API Gateway Configuration
API_GATEWAY_CONFIG = {
    'api_name': 'hospitron-api',
    'description': 'Hospital Management System REST API',
    'stage_name': 'dev',
    
    # CORS Configuration
    'cors': {
        'allow_origins': ['*'],  # Update for production
        'allow_methods': ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'],
        'allow_headers': [
            'Content-Type',
            'X-Amz-Date',
            'Authorization',
            'X-Api-Key',
            'X-Amz-Security-Token',
            'X-Amz-User-Agent',
            'Accept',
            'Accept-Language',
            'Accept-Encoding'
        ],
        'expose_headers': [
            'X-Amzn-RequestId',
            'X-Amzn-ErrorType',
            'X-Amzn-Trace-Id'
        ],
        'allow_credentials': False,
        'max_age': 86400  # 24 hours
    },
    
    # Request validation
    'request_validation': {
        'validate_request_body': True,
        'validate_request_parameters': True,
        'validate_request_headers': False
    },
    
    # Throttling
    'throttle': {
        'rate_limit': 2000,  # requests per second
        'burst_limit': 5000  # maximum concurrent requests
    },
    
    # WAF (Web Application Firewall) - can be added later
    'waf_enabled': False,
    
    # Custom domain (for production)
    'custom_domain': {
        'enabled': False,
        'domain_name': None,
        'certificate_arn': None
    },
    
    # Binary media types
    'binary_media_types': [
        'application/pdf',
        'image/jpeg',
        'image/png',
        'image/gif'
    ]
}

# API Authorization Configuration
AUTHORIZATION_CONFIG = {
    'default_authorizer': 'cognito',
    
    'authorizers': {
        'cognito': {
            'type': 'COGNITO_USER_POOLS',
            'identity_sources': ['method.request.header.Authorization'],
            'auth_type': 'COGNITO_USER_POOLS'
        },
        
        # API Key authorizer (for service-to-service)
        'api_key': {
            'type': 'API_KEY',
            'enabled': False  # Enable if needed
        },
        
        # Custom Lambda authorizer (for complex auth)
        'lambda': {
            'type': 'TOKEN',
            'enabled': False,  # Enable if needed
            'identity_sources': ['method.request.header.Authorization'],
            'auth_type': 'CUSTOM'
        }
    },
    
    # Resource-level authorization
    'resource_permissions': {
        '/health': {
            'authorization_required': False,
            'api_key_required': False
        },
        '/user/*': {
            'authorization_required': True,
            'scopes': ['read:profile', 'write:profile']
        },
        '/doctors/*': {
            'authorization_required': True,
            'allowed_roles': ['admin', 'doctor', 'nurse', 'receptionist']
        },
        '/patients/*': {
            'authorization_required': True,
            'allowed_roles': ['admin', 'doctor', 'nurse', 'receptionist']
        },
        '/appointments/*': {
            'authorization_required': True,
            'allowed_roles': ['admin', 'doctor', 'nurse', 'receptionist', 'patient']
        }
    }
}

# Monitoring and Logging Configuration
MONITORING_CONFIG = {
    'cloudwatch': {
        'metrics_enabled': True,
        'logging_level': 'INFO',
        'data_trace': False,  # Enable for debugging
        'detailed_metrics': True
    },
    
    'x_ray': {
        'tracing_enabled': True,
        'sampling_rate': 0.1  # 10% sampling
    },
    
    'access_logging': {
        'enabled': True,
        'format': 'requestId: $requestId, ip: $sourceIp, user: $requestId, requestTime: $requestTime, httpMethod: $httpMethod, resourcePath: $resourcePath, status: $status, error: $error.message, responseLength: $responseLength'
    }
}

# Environment-specific configurations
ENVIRONMENT_CONFIG = {
    'dev': {
        'lambda': {
            'memory_size': 256,
            'timeout': 30,
            'reserved_concurrency': None
        },
        'api_gateway': {
            'throttle': {
                'rate_limit': 100,
                'burst_limit': 200
            }
        },
        'cors': {
            'allow_origins': ['*']
        },
        'monitoring': {
            'x_ray_sampling_rate': 0.5,
            'detailed_metrics': True
        }
    },
    
    'staging': {
        'lambda': {
            'memory_size': 512,
            'timeout': 30,
            'reserved_concurrency': 100
        },
        'api_gateway': {
            'throttle': {
                'rate_limit': 1000,
                'burst_limit': 2000
            }
        },
        'cors': {
            'allow_origins': ['https://staging.hospitron.com']
        },
        'monitoring': {
            'x_ray_sampling_rate': 0.2,
            'detailed_metrics': True
        }
    },
    
    'prod': {
        'lambda': {
            'memory_size': 1024,
            'timeout': 30,
            'reserved_concurrency': 500
        },
        'api_gateway': {
            'throttle': {
                'rate_limit': 5000,
                'burst_limit': 10000
            },
            'custom_domain': {
                'enabled': True,
                'domain_name': 'api.hospitron.com'
            }
        },
        'cors': {
            'allow_origins': ['https://hospitron.com', 'https://www.hospitron.com']
        },
        'monitoring': {
            'x_ray_sampling_rate': 0.05,
            'detailed_metrics': True
        }
    }
}

def get_config_for_environment(environment: str = 'dev') -> dict:
    """
    Get API configuration for specific environment
    
    Args:
        environment: Environment name (dev/staging/prod)
        
    Returns:
        Merged configuration
    """
    base_config = {
        'lambda': LAMBDA_CONFIG,
        'api_gateway': API_GATEWAY_CONFIG,
        'authorization': AUTHORIZATION_CONFIG,
        'monitoring': MONITORING_CONFIG
    }
    
    # Apply environment-specific overrides
    env_overrides = ENVIRONMENT_CONFIG.get(environment, {})
    if env_overrides:
        # Override lambda config
        if 'lambda' in env_overrides:
            base_config['lambda'].update(env_overrides['lambda'])
        
        # Override API Gateway config
        if 'api_gateway' in env_overrides:
            for key, value in env_overrides['api_gateway'].items():
                if key in base_config['api_gateway']:
                    base_config['api_gateway'][key].update(value)
                else:
                    base_config['api_gateway'][key] = value
        
        # Override CORS config
        if 'cors' in env_overrides:
            base_config['api_gateway']['cors'].update(env_overrides['cors'])
        
        # Override monitoring config
        if 'monitoring' in env_overrides:
            base_config['monitoring']['x_ray']['sampling_rate'] = env_overrides['monitoring']['x_ray_sampling_rate']
            base_config['monitoring']['cloudwatch']['detailed_metrics'] = env_overrides['monitoring']['detailed_metrics']
    
    return base_config
