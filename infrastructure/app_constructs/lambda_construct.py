"""
Lambda Construct for Hospitron Hospital Management System
Creates and configures the main API Lambda function.
"""

from aws_cdk import (
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_logs as logs,
    aws_sqs as sqs,
    Duration,
    RemovalPolicy
)
from constructs import Construct
from typing import Dict, Any, Optional


class LambdaConstruct(Construct):
    """
    Construct for Lambda function and related resources
    """
    
    def __init__(self, scope: Construct, construct_id: str, 
                 config: Dict[str, Any], 
                 user_pool_arn: Optional[str] = None, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        self.config = config
        self.lambda_config = config.get('lambda', {})
        self.user_pool_arn = user_pool_arn
        
        # Create the Lambda function
        self._create_lambda_function()
        
        # Create dead letter queue if enabled
        if self.lambda_config.get('dead_letter_queue_enabled', False):
            self._create_dead_letter_queue()
        
        # Set up monitoring
        self._setup_monitoring()
    
    def _create_lambda_function(self) -> None:
        """Create the main Lambda function"""
        
        # Environment variables
        environment = self.lambda_config.get('environment_variables', {}).copy()
        
        # Add user pool ARN if provided
        if self.user_pool_arn:
            environment['COGNITO_USER_POOL_ARN'] = self.user_pool_arn
        
        # Create Lambda execution role
        lambda_role = self._create_lambda_execution_role()
        
        # Create the Lambda function
        self.lambda_function = lambda_.Function(
            self, "HospitronApiHandler",
            function_name=self.lambda_config.get('function_name', 'hospitron-api-handler'),
            description=self.lambda_config.get('description', 'Hospital Management System API Handler'),
            runtime=lambda_.Runtime.PYTHON_3_9,
            handler=self.lambda_config.get('handler', 'lambda_function.lambda_handler'),
            code=lambda_.Code.from_asset("src"),
            timeout=Duration.seconds(self.lambda_config.get('timeout', 30)),
            memory_size=self.lambda_config.get('memory_size', 512),
            role=lambda_role,
            environment=environment,
            reserved_concurrent_executions=self.lambda_config.get('reserved_concurrency'),
            tracing=lambda_.Tracing.ACTIVE,  # Enable X-Ray tracing
            retry_attempts=2
        )
        
        # Add provisioned concurrency if specified
        provisioned_concurrency = self.lambda_config.get('provisioned_concurrency')
        if provisioned_concurrency:
            self.lambda_function.add_version(
                "ProvisionedVersion",
                provisioned_concurrent_executions=provisioned_concurrency
            )
    
    def _create_lambda_execution_role(self) -> iam.Role:
        """Create IAM role for Lambda execution"""
        
        # Basic Lambda execution role
        lambda_role = iam.Role(
            self, "HospitronLambdaExecutionRole",
            role_name="hospitron-lambda-execution-role",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole"),
                iam.ManagedPolicy.from_aws_managed_policy_name("AWSXRayDaemonWriteAccess")
            ]
        )
        
        # Add DynamoDB permissions (for user isolation and session management)
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "dynamodb:GetItem",
                    "dynamodb:PutItem",
                    "dynamodb:UpdateItem",
                    "dynamodb:DeleteItem",
                    "dynamodb:Query",
                    "dynamodb:Scan",
                    "dynamodb:BatchGetItem",
                    "dynamodb:BatchWriteItem"
                ],
                resources=["arn:aws:dynamodb:*:*:table/hospitron-*"]
            )
        )
        
        # Add Cognito permissions
        if self.user_pool_arn:
            lambda_role.add_to_policy(
                iam.PolicyStatement(
                    effect=iam.Effect.ALLOW,
                    actions=[
                        "cognito-idp:AdminGetUser",
                        "cognito-idp:AdminUpdateUserAttributes",
                        "cognito-idp:AdminCreateUser",
                        "cognito-idp:AdminSetUserPassword",
                        "cognito-idp:AdminDeleteUser",
                        "cognito-idp:ListUsers",
                        "cognito-idp:AdminListGroupsForUser",
                        "cognito-idp:AdminAddUserToGroup",
                        "cognito-idp:AdminRemoveUserFromGroup"
                    ],
                    resources=[self.user_pool_arn]
                )
            )
        
        # Add CloudWatch Logs permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents"
                ],
                resources=["arn:aws:logs:*:*:*"]
            )
        )
        
        # Add SES permissions for email notifications (if needed)
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "ses:SendEmail",
                    "ses:SendRawEmail"
                ],
                resources=["*"]
            )
        )
        
        # Add SNS permissions for SMS notifications (if needed)
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "sns:Publish"
                ],
                resources=["*"]
            )
        )
        
        return lambda_role
    
    def _create_dead_letter_queue(self) -> None:
        """Create SQS dead letter queue for failed invocations"""
        
        # Create DLQ
        self.dead_letter_queue = sqs.Queue(
            self, "HospitronLambdaDLQ",
            queue_name="hospitron-lambda-dlq",
            retention_period=Duration.days(14),  # Keep failed messages for 14 days
            visibility_timeout=Duration.minutes(5)
        )
        
        # Update Lambda function to use DLQ
        self.lambda_function.add_dead_letter_queue(self.dead_letter_queue)
        
        # Create CloudWatch alarm for DLQ messages
        self.dead_letter_queue.metric_approximate_number_of_messages_visible().create_alarm(
            self, "HospitronDLQAlarm",
            alarm_name="hospitron-lambda-dlq-messages",
            alarm_description="Alert when messages appear in Lambda DLQ",
            threshold=1,
            evaluation_periods=1
        )
    
    def _setup_monitoring(self) -> None:
        """Set up CloudWatch monitoring and alarms"""
        
        # Create log group with retention
        log_group = logs.LogGroup(
            self, "HospitronLambdaLogGroup",
            log_group_name=f"/aws/lambda/{self.lambda_function.function_name}",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY
        )
        
        # Create CloudWatch alarms
        
        # Error rate alarm
        self.lambda_function.metric_errors().create_alarm(
            self, "HospitronLambdaErrorAlarm",
            alarm_name="hospitron-lambda-errors",
            alarm_description="Alert when Lambda function has errors",
            threshold=5,
            evaluation_periods=2
        )
        
        # Duration alarm
        self.lambda_function.metric_duration().create_alarm(
            self, "HospitronLambdaDurationAlarm",
            alarm_name="hospitron-lambda-duration",
            alarm_description="Alert when Lambda function duration is high",
            threshold=Duration.seconds(25).to_milliseconds(),  # 25 seconds
            evaluation_periods=3
        )
        
        # Throttles alarm
        self.lambda_function.metric_throttles().create_alarm(
            self, "HospitronLambdaThrottleAlarm",
            alarm_name="hospitron-lambda-throttles",
            alarm_description="Alert when Lambda function is being throttled",
            threshold=1,
            evaluation_periods=1
        )
    
    def get_lambda_function(self) -> lambda_.Function:
        """Get the Lambda function"""
        return self.lambda_function
    
    def get_lambda_function_arn(self) -> str:
        """Get Lambda function ARN"""
        return self.lambda_function.function_arn
    
    def get_lambda_function_name(self) -> str:
        """Get Lambda function name"""
        return self.lambda_function.function_name
    
    def get_lambda_role_arn(self) -> str:
        """Get Lambda execution role ARN"""
        return self.lambda_function.role.role_arn
    
    def add_environment_variable(self, key: str, value: str) -> None:
        """Add environment variable to Lambda function"""
        self.lambda_function.add_environment(key, value)
    
    def grant_invoke_permission(self, principal: iam.IPrincipal, source_arn: Optional[str] = None) -> None:
        """Grant invoke permission to the Lambda function"""
        self.lambda_function.grant_invoke(principal)
        
        if source_arn:
            self.lambda_function.add_permission(
                "InvokePermission",
                principal=principal,
                action="lambda:InvokeFunction",
                source_arn=source_arn
            )
