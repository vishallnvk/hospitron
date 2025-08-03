#!/usr/bin/env python3
"""
Main CDK application for Hospitron Hospital Management System
"""

import aws_cdk as cdk
from aws_cdk import Environment

from infrastructure.stacks.auth_stack import AuthStack
from infrastructure.stacks.hospitron_stack import HospitronStack
from infrastructure.config.hospitron_auth_config import HOSPITRON_AUTH_CONFIG
from infrastructure.config.hospitron_api_config import HOSPITRON_API_CONFIG


def main():
    """Main entry point for CDK app"""
    
    app = cdk.App()
    
    # Get environment from context
    env = Environment(
        account=app.node.try_get_context("account"),
        region=app.node.try_get_context("region") or "us-west-2"
    )
    
    # Environment-specific configurations
    stage = app.node.try_get_context("stage") or "dev"
    
    # Create authentication stack first
    auth_stack = AuthStack(
        app,
        f"HospitronAuthStack-{stage}",
        config=HOSPITRON_AUTH_CONFIG[stage],
        env=env
    )
    
    # Merge auth and API configs
    api_config = HOSPITRON_API_CONFIG[stage].copy()
    api_config.update(HOSPITRON_AUTH_CONFIG[stage])
    
    # Create main Hospitron stack
    hospitron_stack = HospitronStack(
        app,
        f"HospitronStack-{stage}",
        config=api_config,
        user_pool_arn=auth_stack.get_user_pool_arn(),
        user_pool=auth_stack.get_user_pool(),
        env=env
    )
    
    # Add dependency
    hospitron_stack.add_dependency(auth_stack)
    
    # Add common tags
    cdk.Tags.of(app).add("Project", "Hospitron")
    cdk.Tags.of(app).add("Environment", stage)
    cdk.Tags.of(app).add("ManagedBy", "CDK")
    
    # Synthesize the app
    app.synth()


if __name__ == "__main__":
    main()
