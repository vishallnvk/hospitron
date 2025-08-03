"""
Authentication Stack for Hospitron Hospital Management System
This stack creates and configures all authentication related resources.
"""

from aws_cdk import (
    Stack,
    CfnOutput,
    Duration,
    RemovalPolicy
)
from constructs import Construct
from typing import Dict, Any

from ..app_constructs.cognito_auth_construct import CognitoAuthConstruct


class AuthStack(Stack):
    """
    CDK Stack for Hospitron authentication resources
    """
    
    def __init__(self, scope: Construct, construct_id: str, 
                 config: Dict[str, Any], **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        self.config = config
        
        # Create Cognito authentication construct
        self._create_cognito_auth()
        
        # Create stack outputs
        self._create_outputs()
    
    def _create_cognito_auth(self) -> None:
        """Create Cognito authentication resources"""
        
        self.cognito_auth_construct = CognitoAuthConstruct(
            self, "HospitronCognitoAuth",
            config=self.config
        )
        
        # Store references for easy access
        self.user_pool = self.cognito_auth_construct.user_pool
        self.user_pool_client = self.cognito_auth_construct.user_pool_client
        self.user_pool_domain = self.cognito_auth_construct.user_pool_domain
        self.identity_pool = self.cognito_auth_construct.identity_pool
    
    def _create_outputs(self) -> None:
        """Create CloudFormation outputs"""
        
        # User Pool outputs
        CfnOutput(
            self, "UserPoolId",
            value=self.cognito_auth_construct.get_user_pool_id(),
            description="Cognito User Pool ID",
            export_name=f"{self.stack_name}-UserPoolId"
        )
        
        CfnOutput(
            self, "UserPoolClientId",
            value=self.cognito_auth_construct.get_user_pool_client_id(),
            description="Cognito User Pool Client ID",
            export_name=f"{self.stack_name}-UserPoolClientId"
        )
        
        CfnOutput(
            self, "UserPoolArn",
            value=self.cognito_auth_construct.get_user_pool_arn(),
            description="Cognito User Pool ARN",
            export_name=f"{self.stack_name}-UserPoolArn"
        )
        
        # Identity Pool outputs
        CfnOutput(
            self, "IdentityPoolId",
            value=self.cognito_auth_construct.get_identity_pool_id(),
            description="Cognito Identity Pool ID",
            export_name=f"{self.stack_name}-IdentityPoolId"
        )
        
        # User Pool Domain outputs
        CfnOutput(
            self, "UserPoolDomainBaseUrl",
            value=self.cognito_auth_construct.get_domain_base_url(),
            description="Cognito User Pool Domain Base URL",
            export_name=f"{self.stack_name}-UserPoolDomainBaseUrl"
        )
        
        # Configuration outputs for frontend
        CfnOutput(
            self, "CognitoRegion",
            value=self.region,
            description="AWS Region for Cognito",
            export_name=f"{self.stack_name}-CognitoRegion"
        )
    
    def get_user_pool_id(self) -> str:
        """Get User Pool ID"""
        return self.cognito_auth_construct.get_user_pool_id()
    
    def get_user_pool_client_id(self) -> str:
        """Get User Pool Client ID"""
        return self.cognito_auth_construct.get_user_pool_client_id()
    
    def get_user_pool_arn(self) -> str:
        """Get User Pool ARN"""
        return self.cognito_auth_construct.get_user_pool_arn()
    
    def get_identity_pool_id(self) -> str:
        """Get Identity Pool ID"""
        return self.cognito_auth_construct.get_identity_pool_id()
    
    def get_user_pool(self):
        """Get User Pool construct"""
        return self.user_pool
    
    def get_user_pool_client(self):
        """Get User Pool Client construct"""
        return self.user_pool_client
