"""
Main Hospitron Hospital Management System Stack
This stack creates the core API infrastructure including Lambda, API Gateway, and related resources.
"""

from aws_cdk import (
    Stack,
    CfnOutput,
    Duration,
    RemovalPolicy,
    Fn
)
from constructs import Construct
from typing import Dict, Any, Optional
import aws_cdk.aws_cognito as cognito

from ..app_constructs.lambda_construct import LambdaConstruct
from ..app_constructs.api_gateway_construct import ApiGatewayConstruct


class HospitronStack(Stack):
    """
    CDK Stack for Hospitron core infrastructure
    """
    
    def __init__(self, scope: Construct, construct_id: str, 
                 config: Dict[str, Any], 
                 user_pool_arn: Optional[str] = None,
                 user_pool: Optional[cognito.UserPool] = None,
                 **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        self.config = config
        self.user_pool_arn = user_pool_arn
        self.user_pool = user_pool
        
        # Create Lambda function
        self._create_lambda_function()
        
        # Create API Gateway
        self._create_api_gateway()
        
        # Create stack outputs
        self._create_outputs()
    
    def _create_lambda_function(self) -> None:
        """Create Lambda function construct"""
        
        self.lambda_construct = LambdaConstruct(
            self, "HospitronLambda",
            config=self.config,
            user_pool_arn=self.user_pool_arn
        )
        
        # Store reference for easy access
        self.lambda_function = self.lambda_construct.lambda_function
    
    def _create_api_gateway(self) -> None:
        """Create API Gateway construct"""
        
        self.api_gateway_construct = ApiGatewayConstruct(
            self, "HospitronApiGateway",
            config=self.config,
            lambda_function=self.lambda_function,
            user_pool=self.user_pool
        )
        
        # Store reference for easy access
        self.api_gateway = self.api_gateway_construct.api
    
    def _create_outputs(self) -> None:
        """Create CloudFormation outputs"""
        
        # Lambda outputs
        CfnOutput(
            self, "LambdaFunctionArn",
            value=self.lambda_construct.get_lambda_function_arn(),
            description="Lambda Function ARN",
            export_name=f"{self.stack_name}-LambdaFunctionArn"
        )
        
        CfnOutput(
            self, "LambdaFunctionName",
            value=self.lambda_construct.get_lambda_function_name(),
            description="Lambda Function Name",
            export_name=f"{self.stack_name}-LambdaFunctionName"
        )
        
        # API Gateway outputs
        CfnOutput(
            self, "ApiGatewayUrl",
            value=self.api_gateway_construct.get_api_gateway_url(),
            description="API Gateway URL",
            export_name=f"{self.stack_name}-ApiGatewayUrl"
        )
        
        CfnOutput(
            self, "ApiGatewayId",
            value=self.api_gateway_construct.get_api_gateway_id(),
            description="API Gateway ID",
            export_name=f"{self.stack_name}-ApiGatewayId"
        )
        
        CfnOutput(
            self, "ApiGatewayStageName",
            value=self.api_gateway_construct.get_stage_name(),
            description="API Gateway Stage Name",
            export_name=f"{self.stack_name}-ApiGatewayStageName"
        )
        
        # Configuration outputs for frontend
        CfnOutput(
            self, "ApiRegion",
            value=self.region,
            description="AWS Region for API",
            export_name=f"{self.stack_name}-ApiRegion"
        )
    
    def get_lambda_function_arn(self) -> str:
        """Get Lambda function ARN"""
        return self.lambda_construct.get_lambda_function_arn()
    
    def get_lambda_function_name(self) -> str:
        """Get Lambda function name"""
        return self.lambda_construct.get_lambda_function_name()
    
    def get_api_gateway_url(self) -> str:
        """Get API Gateway URL"""
        return self.api_gateway_construct.get_api_gateway_url()
    
    def get_api_gateway_id(self) -> str:
        """Get API Gateway ID"""
        return self.api_gateway_construct.get_api_gateway_id()
    
    def get_lambda_function(self):
        """Get Lambda function construct"""
        return self.lambda_function
    
    def get_api_gateway(self):
        """Get API Gateway construct"""
        return self.api_gateway
