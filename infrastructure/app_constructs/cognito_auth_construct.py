"""
AWS Cognito Authentication Construct for Hospitron Hospital Management System
Creates and configures Cognito User Pool with hospital-specific settings.
"""

from aws_cdk import (
    aws_cognito as cognito,
    aws_lambda as lambda_,
    aws_iam as iam,
    Duration,
    RemovalPolicy
)
from constructs import Construct
from typing import Dict, Any


class CognitoAuthConstruct(Construct):
    """
    Construct for AWS Cognito User Pool and related resources
    """
    
    def __init__(self, scope: Construct, construct_id: str, 
                 config: Dict[str, Any], **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        self.config = config
        self.cognito_config = config.get('cognito', {})
        
        # Create the user pool
        self._create_user_pool()
        
        # Create user pool client
        self._create_user_pool_client()
        
        # Create user pool domain
        self._create_user_pool_domain()
        
        # Create Lambda triggers if enabled
        self._create_lambda_triggers()
        
        # Create identity pool (if needed for AWS SDK access)
        self._create_identity_pool()
    
    def _create_user_pool(self) -> None:
        """Create Cognito User Pool with hospital-specific configuration"""
        
        # Password policy
        password_policy = cognito.PasswordPolicy(
            min_length=self.cognito_config.get('password_policy', {}).get('min_length', 8),
            require_lowercase=self.cognito_config.get('password_policy', {}).get('require_lowercase', True),
            require_uppercase=self.cognito_config.get('password_policy', {}).get('require_uppercase', True),
            require_digits=self.cognito_config.get('password_policy', {}).get('require_numbers', True),
            require_symbols=self.cognito_config.get('password_policy', {}).get('require_symbols', True),
            temp_password_validity=Duration.days(
                self.cognito_config.get('password_policy', {}).get('temp_password_validity_days', 7)
            )
        )
        
        # Standard attributes
        standard_attributes = cognito.StandardAttributes(
            email=cognito.StandardAttribute(required=True, mutable=True),
            given_name=cognito.StandardAttribute(required=True, mutable=True),
            family_name=cognito.StandardAttribute(required=True, mutable=True),
            phone_number=cognito.StandardAttribute(required=False, mutable=True)
        )
        
        # Custom attributes for hospital roles
        custom_attributes = {
            'role': cognito.StringAttribute(mutable=True),
            'department': cognito.StringAttribute(mutable=True),
            'employee_id': cognito.StringAttribute(mutable=False),
            'specialization': cognito.StringAttribute(mutable=True)
        }
        
        # MFA configuration
        mfa_config = self.cognito_config.get('mfa', 'OPTIONAL')
        mfa = cognito.Mfa.OPTIONAL
        if mfa_config == 'REQUIRED':
            mfa = cognito.Mfa.REQUIRED
        elif mfa_config == 'OFF':
            mfa = cognito.Mfa.OFF
        
        # Auto-verified attributes
        auto_verify = []
        for attr in self.cognito_config.get('auto_verify', []):
            if attr == 'email':
                auto_verify.append(cognito.VerificationEmailStyle.CODE)
        
        # Create the user pool
        self.user_pool = cognito.UserPool(
            self, "HospitronUserPool",
            user_pool_name=self.cognito_config.get('user_pool_name', 'hospitron-user-pool'),
            password_policy=password_policy,
            standard_attributes=standard_attributes,
            custom_attributes=custom_attributes,
            mfa=mfa,
            mfa_second_factor=cognito.MfaSecondFactor(
                sms=True,
                otp=True
            ),
            self_sign_up_enabled=self.cognito_config.get('self_sign_up', False),
            user_verification=cognito.UserVerificationConfig(
                email_subject="Welcome to Hospitron - Verify your email",
                email_body="Welcome to Hospitron Hospital Management System. Your verification code is {####}",
                email_style=cognito.VerificationEmailStyle.CODE
            ),
            account_recovery=cognito.AccountRecovery.EMAIL_AND_PHONE_WITHOUT_MFA,
            removal_policy=RemovalPolicy.DESTROY,  # For development
            advanced_security_mode=cognito.AdvancedSecurityMode.ENFORCED
        )
        
        # Add device configuration
        self.user_pool.add_client_configuration(
            cognito.UserPoolClientOptions(
                generate_secret=False,  # For web clients
                auth_flows=cognito.AuthFlow(
                    user_password=True,
                    user_srp=True,
                    custom=True
                ),
                o_auth=cognito.OAuthSettings(
                    flows=cognito.OAuthFlows(
                        authorization_code_grant=True,
                        implicit_code_grant=False
                    ),
                    scopes=[
                        cognito.OAuthScope.EMAIL,
                        cognito.OAuthScope.OPENID,
                        cognito.OAuthScope.PROFILE
                    ]
                )
            )
        )
    
    def _create_user_pool_client(self) -> None:
        """Create Cognito User Pool Client"""
        
        self.user_pool_client = cognito.UserPoolClient(
            self, "HospitronUserPoolClient",
            user_pool=self.user_pool,
            user_pool_client_name=self.cognito_config.get('user_pool_client_name', 'hospitron-user-pool-client'),
            generate_secret=False,  # For web applications
            auth_flows=cognito.AuthFlow(
                user_password=True,
                user_srp=True,
                custom=True,
                admin_user_password=True
            ),
            supported_identity_providers=[
                cognito.UserPoolClientIdentityProvider.COGNITO
            ],
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(
                    authorization_code_grant=True,
                    implicit_code_grant=False
                ),
                scopes=[
                    cognito.OAuthScope.EMAIL,
                    cognito.OAuthScope.OPENID,
                    cognito.OAuthScope.PROFILE
                ],
                callback_urls=["https://localhost:3000/auth/callback"],  # Update for production
                logout_urls=["https://localhost:3000/auth/logout"]
            ),
            token_validity=cognito.TokenValidity(
                access_token=Duration.minutes(60),
                id_token=Duration.minutes(60),
                refresh_token=Duration.days(30)
            ),
            refresh_token_validity=Duration.days(30),
            access_token_validity=Duration.minutes(60),
            id_token_validity=Duration.minutes(60)
        )
    
    def _create_user_pool_domain(self) -> None:
        """Create Cognito User Pool Domain"""
        
        self.user_pool_domain = cognito.UserPoolDomain(
            self, "HospitronUserPoolDomain",
            user_pool=self.user_pool,
            cognito_domain=cognito.CognitoDomainOptions(
                domain_prefix=self.cognito_config.get('domain_prefix', 'hospitron-auth')
            )
        )
    
    def _create_lambda_triggers(self) -> None:
        """Create Lambda triggers for Cognito events"""
        
        triggers_config = self.config.get('triggers', {})
        
        if triggers_config.get('pre_token_generation', {}).get('enabled', False):
            self._create_pre_token_generation_trigger()
        
        if triggers_config.get('post_authentication', {}).get('enabled', False):
            self._create_post_authentication_trigger()
    
    def _create_pre_token_generation_trigger(self) -> None:
        """Create pre-token generation Lambda trigger"""
        
        # Create Lambda function for pre-token generation
        self.pre_token_generation_lambda = lambda_.Function(
            self, "PreTokenGenerationTrigger",
            runtime=lambda_.Runtime.PYTHON_3_9,
            handler="cognito_pre_token_generation_trigger.lambda_handler",
            code=lambda_.Code.from_asset("src"),
            timeout=Duration.seconds(30),
            environment={
                "LOG_LEVEL": "INFO"
            }
        )
        
        # Grant permissions
        self.pre_token_generation_lambda.add_permission(
            "CognitoInvoke",
            principal=iam.ServicePrincipal("cognito-idp.amazonaws.com"),
            action="lambda:InvokeFunction",
            source_arn=self.user_pool.user_pool_arn
        )
        
        # Add trigger to user pool
        self.user_pool.add_trigger(
            cognito.UserPoolOperation.PRE_TOKEN_GENERATION,
            self.pre_token_generation_lambda
        )
    
    def _create_post_authentication_trigger(self) -> None:
        """Create post-authentication Lambda trigger"""
        
        # Create Lambda function for post-authentication
        self.post_authentication_lambda = lambda_.Function(
            self, "PostAuthenticationTrigger",
            runtime=lambda_.Runtime.PYTHON_3_9,
            handler="cognito_post_auth_trigger.lambda_handler",
            code=lambda_.Code.from_asset("src"),
            timeout=Duration.seconds(30),
            environment={
                "LOG_LEVEL": "INFO"
            }
        )
        
        # Grant permissions
        self.post_authentication_lambda.add_permission(
            "CognitoInvoke",
            principal=iam.ServicePrincipal("cognito-idp.amazonaws.com"),
            action="lambda:InvokeFunction",
            source_arn=self.user_pool.user_pool_arn
        )
        
        # Add trigger to user pool
        self.user_pool.add_trigger(
            cognito.UserPoolOperation.POST_AUTHENTICATION,
            self.post_authentication_lambda
        )
    
    def _create_identity_pool(self) -> None:
        """Create Cognito Identity Pool for AWS SDK access"""
        
        self.identity_pool = cognito.IdentityPool(
            self, "HospitronIdentityPool",
            identity_pool_name="hospitron-identity-pool",
            allow_unauthenticated_identities=False,
            authentication_providers=cognito.IdentityPoolAuthenticationProviders(
                user_pools=[
                    cognito.UserPoolAuthenticationProvider(
                        user_pool=self.user_pool,
                        user_pool_client=self.user_pool_client
                    )
                ]
            )
        )
    
    def get_user_pool_id(self) -> str:
        """Get User Pool ID"""
        return self.user_pool.user_pool_id
    
    def get_user_pool_client_id(self) -> str:
        """Get User Pool Client ID"""
        return self.user_pool_client.user_pool_client_id
    
    def get_user_pool_arn(self) -> str:
        """Get User Pool ARN"""
        return self.user_pool.user_pool_arn
    
    def get_identity_pool_id(self) -> str:
        """Get Identity Pool ID"""
        return self.identity_pool.identity_pool_id
    
    def get_domain_base_url(self) -> str:
        """Get User Pool Domain Base URL"""
        return self.user_pool_domain.base_url()
