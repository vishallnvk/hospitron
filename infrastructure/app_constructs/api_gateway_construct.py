"""
API Gateway Construct for Hospitron Hospital Management System
Creates and configures REST API Gateway with proper authorization.
"""

from aws_cdk import (
    aws_apigateway as apigateway,
    aws_cognito as cognito,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_logs as logs,
    Duration,
    RemovalPolicy
)
from constructs import Construct
from typing import Dict, Any, Optional


class ApiGatewayConstruct(Construct):
    """
    Construct for API Gateway and related resources
    """
    
    def __init__(self, scope: Construct, construct_id: str,
                 config: Dict[str, Any],
                 lambda_function: lambda_.Function,
                 user_pool: Optional[cognito.UserPool] = None,
                 **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        self.config = config
        self.api_config = config.get('api_gateway', {})
        self.auth_config = config.get('authorization', {})
        self.lambda_function = lambda_function
        self.user_pool = user_pool
        
        # Create the API Gateway
        self._create_api_gateway()
        
        # Create authorizers
        self._create_authorizers()
        
        # Create API resources and methods
        self._create_api_resources()
        
        # Set up monitoring
        self._setup_monitoring()
    
    def _create_api_gateway(self) -> None:
        """Create the REST API Gateway"""
        
        # CORS configuration
        cors_config = self.api_config.get('cors', {})
        cors_options = apigateway.CorsOptions(
            allow_origins=cors_config.get('allow_origins', ['*']),
            allow_methods=cors_config.get('allow_methods', ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS']),
            allow_headers=cors_config.get('allow_headers', [
                'Content-Type', 'Authorization', 'X-Amz-Date'
            ]),
            expose_headers=cors_config.get('expose_headers', []),
            allow_credentials=cors_config.get('allow_credentials', False),
            max_age=Duration.seconds(cors_config.get('max_age', 86400))
        )
        
        # Create the REST API
        self.api = apigateway.RestApi(
            self, "HospitronApi",
            rest_api_name=self.api_config.get('api_name', 'hospitron-api'),
            description=self.api_config.get('description', 'Hospital Management System REST API'),
            default_cors_preflight_options=cors_options,
            binary_media_types=self.api_config.get('binary_media_types', []),
            endpoint_configuration=apigateway.EndpointConfiguration(
                types=[apigateway.EndpointType.REGIONAL]
            ),
            deploy_options=apigateway.StageOptions(
                stage_name=self.api_config.get('stage_name', 'dev'),
                throttling_rate_limit=self.api_config.get('throttle', {}).get('rate_limit', 2000),
                throttling_burst_limit=self.api_config.get('throttle', {}).get('burst_limit', 5000),
                data_trace_enabled=self.config.get('monitoring', {}).get('cloudwatch', {}).get('data_trace', False),
                logging_level=apigateway.MethodLoggingLevel.INFO,
                metrics_enabled=self.config.get('monitoring', {}).get('cloudwatch', {}).get('metrics_enabled', True)
            )
        )
        
        # Create Lambda integration
        self.lambda_integration = apigateway.LambdaIntegration(
            self.lambda_function,
            request_templates={"application/json": '{"statusCode": "200"}'},
            proxy=True,  # Use proxy integration
            allow_test_invoke=True
        )
    
    def _create_authorizers(self) -> None:
        """Create API Gateway authorizers"""
        
        self.authorizers = {}
        
        # Create Cognito authorizer if User Pool is provided
        if self.user_pool and self.auth_config.get('authorizers', {}).get('cognito', {}).get('type') == 'COGNITO_USER_POOLS':
            self.cognito_authorizer = apigateway.CognitoUserPoolsAuthorizer(
                self, "HospitronCognitoAuthorizer",
                cognito_user_pools=[self.user_pool],
                identity_source="method.request.header.Authorization",
                authorizer_name="hospitron-cognito-authorizer"
            )
            self.authorizers['cognito'] = self.cognito_authorizer
    
    def _create_api_resources(self) -> None:
        """Create API resources and methods"""
        
        # Health check endpoint (no auth required)
        health_resource = self.api.root.add_resource('health')
        health_resource.add_method(
            'GET',
            self.lambda_integration,
            authorization_type=apigateway.AuthorizationType.NONE
        )
        
        # User endpoints
        user_resource = self.api.root.add_resource('user')
        self._add_crud_methods(user_resource, require_auth=True)
        
        # Profile endpoint
        profile_resource = user_resource.add_resource('profile')
        profile_resource.add_method(
            'GET',
            self.lambda_integration,
            authorizer=self.authorizers.get('cognito')
        )
        profile_resource.add_method(
            'PUT',
            self.lambda_integration,
            authorizer=self.authorizers.get('cognito')
        )
        
        # Doctors endpoints
        doctors_resource = self.api.root.add_resource('doctors')
        self._add_crud_methods(doctors_resource, require_auth=True)
        
        # Doctor detail endpoints
        doctor_id_resource = doctors_resource.add_resource('{doctorId}')
        self._add_crud_methods(doctor_id_resource, require_auth=True, exclude_post=True)
        
        # Doctor appointments
        doctor_appointments_resource = doctor_id_resource.add_resource('appointments')
        self._add_crud_methods(doctor_appointments_resource, require_auth=True)
        
        # Doctor schedule
        doctor_schedule_resource = doctor_id_resource.add_resource('schedule')
        doctor_schedule_resource.add_method(
            'GET',
            self.lambda_integration,
            authorizer=self.authorizers.get('cognito')
        )
        doctor_schedule_resource.add_method(
            'PUT',
            self.lambda_integration,
            authorizer=self.authorizers.get('cognito')
        )
        
        # Patients endpoints
        patients_resource = self.api.root.add_resource('patients')
        self._add_crud_methods(patients_resource, require_auth=True)
        
        # Patient detail endpoints
        patient_id_resource = patients_resource.add_resource('{patientId}')
        self._add_crud_methods(patient_id_resource, require_auth=True, exclude_post=True)
        
        # Patient medical records
        patient_records_resource = patient_id_resource.add_resource('records')
        self._add_crud_methods(patient_records_resource, require_auth=True)
        
        # Appointments endpoints
        appointments_resource = self.api.root.add_resource('appointments')
        self._add_crud_methods(appointments_resource, require_auth=True)
        
        # Appointment detail endpoints
        appointment_id_resource = appointments_resource.add_resource('{appointmentId}')
        self._add_crud_methods(appointment_id_resource, require_auth=True, exclude_post=True)
        
        # Appointment status updates
        appointment_status_resource = appointment_id_resource.add_resource('status')
        appointment_status_resource.add_method(
            'PUT',
            self.lambda_integration,
            authorizer=self.authorizers.get('cognito')
        )
    
    def _add_crud_methods(self, resource: apigateway.Resource, require_auth: bool = True, 
                         exclude_post: bool = False, exclude_get: bool = False) -> None:
        """Add CRUD methods to a resource"""
        
        authorizer = self.authorizers.get('cognito') if require_auth else None
        auth_type = apigateway.AuthorizationType.COGNITO if require_auth else apigateway.AuthorizationType.NONE
        
        # GET method
        if not exclude_get:
            resource.add_method(
                'GET',
                self.lambda_integration,
                authorization_type=auth_type,
                authorizer=authorizer
            )
        
        # POST method
        if not exclude_post:
            resource.add_method(
                'POST',
                self.lambda_integration,
                authorization_type=auth_type,
                authorizer=authorizer
            )
        
        # PUT method
        resource.add_method(
            'PUT',
            self.lambda_integration,
            authorization_type=auth_type,
            authorizer=authorizer
        )
        
        # DELETE method
        resource.add_method(
            'DELETE',
            self.lambda_integration,
            authorization_type=auth_type,
            authorizer=authorizer
        )
        
        # PATCH method
        resource.add_method(
            'PATCH',
            self.lambda_integration,
            authorization_type=auth_type,
            authorizer=authorizer
        )
    
    def _setup_monitoring(self) -> None:
        """Set up CloudWatch monitoring and alarms"""
        
        monitoring_config = self.config.get('monitoring', {})
        
        if monitoring_config.get('access_logging', {}).get('enabled', True):
            # Create CloudWatch log group for access logs
            access_log_group = logs.LogGroup(
                self, "HospitronApiAccessLogs",
                log_group_name=f"/aws/apigateway/{self.api.rest_api_name}/access",
                retention=logs.RetentionDays.ONE_MONTH,
                removal_policy=RemovalPolicy.DESTROY
            )
            
            # Enable access logging
            log_format = monitoring_config.get('access_logging', {}).get('format', 
                'requestId: $requestId, ip: $sourceIp, requestTime: $requestTime, ' +
                'httpMethod: $httpMethod, resourcePath: $resourcePath, status: $status'
            )
            
            self.api.deployment_stage.add_property_override(
                "AccessLogSetting",
                {
                    "DestinationArn": access_log_group.log_group_arn,
                    "Format": log_format
                }
            )
        
        # Create CloudWatch alarms for API Gateway
        
        # 4XX errors alarm
        self.api.metric_client_error().create_alarm(
            self, "HospitronApi4XXAlarm",
            alarm_name="hospitron-api-4xx-errors",
            alarm_description="Alert on high 4XX error rate",
            threshold=20,
            evaluation_periods=2
        )
        
        # 5XX errors alarm
        self.api.metric_server_error().create_alarm(
            self, "HospitronApi5XXAlarm",
            alarm_name="hospitron-api-5xx-errors",
            alarm_description="Alert on any 5XX errors",
            threshold=5,
            evaluation_periods=1
        )
        
        # Latency alarm
        self.api.metric_latency().create_alarm(
            self, "HospitronApiLatencyAlarm",
            alarm_name="hospitron-api-latency",
            alarm_description="Alert on high API latency",
            threshold=Duration.seconds(10).to_milliseconds(),
            evaluation_periods=3
        )
    
    def get_api_gateway(self) -> apigateway.RestApi:
        """Get the API Gateway"""
        return self.api
    
    def get_api_gateway_url(self) -> str:
        """Get the API Gateway URL"""
        return self.api.url
    
    def get_api_gateway_id(self) -> str:
        """Get the API Gateway ID"""
        return self.api.rest_api_id
    
    def get_stage_name(self) -> str:
        """Get the deployment stage name"""
        return self.api.deployment_stage.stage_name
