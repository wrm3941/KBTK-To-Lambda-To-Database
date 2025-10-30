#!/usr/bin/env python3
"""
AWS Lambda Configuration Wizard

Interactive script to help configure AWS Lambda function through the console.
Generates configuration values and provides step-by-step guidance.
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional

class LambdaConfigWizard:
    """Interactive wizard for AWS Lambda configuration."""
    
    def __init__(self):
        """Initialize the configuration wizard."""
        self.project_root = Path(__file__).parent.parent
        self.config = {}
        
    def run_wizard(self):
        """Run the complete configuration wizard."""
        print("🧙‍♂️ AWS Lambda Configuration Wizard")
        print("=" * 50)
        print("This wizard will help you configure your Kobo data pipeline Lambda function.")
        print()
        
        # Collect configuration
        self._collect_basic_config()
        self._collect_database_config()
        self._collect_kobo_config()
        self._collect_aws_config()
        self._collect_monitoring_config()
        
        # Generate outputs
        self._generate_environment_variables()
        self._generate_iam_policy()
        self._generate_setup_checklist()
        
        print("\n🎉 Configuration complete!")
        print("Check the generated files in the 'aws-setup' directory.")
    
    def _collect_basic_config(self):
        """Collect basic Lambda configuration."""
        print("📋 Basic Configuration")
        print("-" * 20)
        
        self.config['function_name'] = self._prompt(
            "Lambda function name",
            default="kobo-data-processor",
            help_text="Choose a descriptive name for your Lambda function"
        )
        
        self.config['environment'] = self._prompt_choice(
            "Deployment environment",
            choices=['development', 'staging', 'production'],
            default='development',
            help_text="This affects logging levels and monitoring configuration"
        )
        
        self.config['aws_region'] = self._prompt(
            "AWS Region",
            default="us-east-1",
            help_text="AWS region where your resources will be deployed"
        )
        
        self.config['memory_size'] = self._prompt_int(
            "Memory allocation (MB)",
            default=1024,
            min_val=512,
            max_val=10240,
            help_text="More memory = faster processing but higher cost"
        )
        
        self.config['timeout'] = self._prompt_int(
            "Timeout (seconds)",
            default=300,
            min_val=60,
            max_val=900,
            help_text="Maximum execution time for the Lambda function"
        )
        
        print("✅ Basic configuration complete\n")
    
    def _collect_database_config(self):
        """Collect database configuration."""
        print("🗄️  Database Configuration")
        print("-" * 25)
        
        db_type = self._prompt_choice(
            "Database type",
            choices=['rds', 'external'],
            default='rds',
            help_text="RDS = Amazon managed PostgreSQL, External = your own database"
        )
        
        if db_type == 'rds':
            self.config['db_host'] = self._prompt(
                "RDS endpoint",
                help_text="e.g., mydb.cluster-xyz.us-east-1.rds.amazonaws.com"
            )
        else:
            self.config['db_host'] = self._prompt(
                "Database host",
                help_text="IP address or hostname of your PostgreSQL server"
            )
        
        self.config['db_port'] = self._prompt_int(
            "Database port",
            default=5432,
            help_text="PostgreSQL default port is 5432"
        )
        
        self.config['db_name'] = self._prompt(
            "Database name",
            default="kobo_pipeline",
            help_text="Name of the database for storing processed data"
        )
        
        self.config['db_username'] = self._prompt(
            "Database username",
            default="kobo_user",
            help_text="Database user with read/write permissions"
        )
        
        self.config['db_password'] = self._prompt(
            "Database password",
            sensitive=True,
            help_text="Strong password for database access"
        )
        
        self.config['use_vpc'] = self._prompt_yes_no(
            "Is database in VPC?",
            default=True,
            help_text="RDS instances are typically in VPC for security"
        )
        
        print("✅ Database configuration complete\n")
    
    def _collect_kobo_config(self):
        """Collect Kobo Toolkit configuration."""
        print("📊 Kobo Toolkit Configuration")
        print("-" * 30)
        
        self.config['kobo_api_url'] = self._prompt(
            "Kobo API URL",
            default="https://kf.kobotoolbox.org/api/v2/",
            help_text="Your Kobo Toolkit server API endpoint"
        )
        
        self.config['kobo_username'] = self._prompt(
            "Kobo username",
            help_text="Your Kobo Toolkit account username"
        )
        
        self.config['kobo_password'] = self._prompt(
            "Kobo password",
            sensitive=True,
            help_text="Your Kobo Toolkit account password"
        )
        
        self.config['kobo_webhook_secret'] = self._prompt(
            "Webhook secret (optional)",
            required=False,
            help_text="Secret key for webhook authentication (recommended)"
        )
        
        print("✅ Kobo configuration complete\n")
    
    def _collect_aws_config(self):
        """Collect AWS-specific configuration."""
        print("☁️  AWS Configuration")
        print("-" * 18)
        
        self.config['s3_bucket'] = self._prompt(
            "S3 bucket for attachments",
            help_text="Bucket name for storing survey attachments (will be created)"
        )
        
        self.config['use_secrets_manager'] = self._prompt_yes_no(
            "Use AWS Secrets Manager?",
            default=True,
            help_text="Store sensitive credentials securely (recommended for production)"
        )
        
        self.config['enable_api_gateway'] = self._prompt_yes_no(
            "Create API Gateway endpoint?",
            default=True,
            help_text="Creates HTTPS endpoint for Kobo webhooks"
        )
        
        print("✅ AWS configuration complete\n")
    
    def _collect_monitoring_config(self):
        """Collect monitoring configuration."""
        print("📈 Monitoring Configuration")
        print("-" * 26)
        
        monitoring_level = self._prompt_choice(
            "Monitoring level",
            choices=['full', 'minimal', 'disabled'],
            default='minimal',
            help_text="Full=$9.64/month, Minimal=$3.64/month, Disabled=$0/month"
        )
        
        if monitoring_level == 'full':
            self.config.update({
                'enable_cloudwatch_metrics': True,
                'enable_cloudwatch_logs': True,
                'enable_cloudwatch_dashboards': True,
                'enable_cloudwatch_alarms': True
            })
        elif monitoring_level == 'minimal':
            self.config.update({
                'enable_cloudwatch_metrics': True,
                'enable_cloudwatch_logs': False,
                'enable_cloudwatch_dashboards': False,
                'enable_cloudwatch_alarms': True
            })
        else:
            self.config.update({
                'enable_cloudwatch_metrics': False,
                'enable_cloudwatch_logs': False,
                'enable_cloudwatch_dashboards': False,
                'enable_cloudwatch_alarms': False
            })
        
        self.config['notification_email'] = self._prompt(
            "Email for alerts",
            required=monitoring_level != 'disabled',
            help_text="Email address for error notifications"
        )
        
        print("✅ Monitoring configuration complete\n")
    
    def _generate_environment_variables(self):
        """Generate environment variables configuration."""
        print("📝 Generating environment variables...")
        
        env_vars = {
            # Basic configuration
            'ENVIRONMENT': self.config['environment'],
            'AWS_REGION': self.config['aws_region'],
            'LOG_LEVEL': 'INFO' if self.config['environment'] == 'production' else 'DEBUG',
            
            # Database configuration
            'DB_HOST': self.config['db_host'],
            'DB_PORT': str(self.config['db_port']),
            'DB_NAME': self.config['db_name'],
            'DB_USERNAME': self.config['db_username'],
            'DB_PASSWORD': self.config['db_password'],
            'DB_SSL_MODE': 'require',
            
            # Kobo configuration
            'KOBO_API_URL': self.config['kobo_api_url'],
            'KOBO_USERNAME': self.config['kobo_username'],
            'KOBO_PASSWORD': self.config['kobo_password'],
            
            # AWS configuration
            'S3_BUCKET': self.config['s3_bucket'],
            'CLOUDWATCH_LOG_GROUP': f"/aws/lambda/{self.config['function_name']}",
            
            # Monitoring configuration
            'ENABLE_CLOUDWATCH_METRICS': str(self.config['enable_cloudwatch_metrics']).lower(),
            'ENABLE_CLOUDWATCH_LOGS': str(self.config['enable_cloudwatch_logs']).lower(),
            'ENABLE_CLOUDWATCH_DASHBOARDS': str(self.config['enable_cloudwatch_dashboards']).lower(),
            'ENABLE_CLOUDWATCH_ALARMS': str(self.config['enable_cloudwatch_alarms']).lower(),
            'ENABLE_DATABASE_LOGGING': 'true',
            'CLOUDWATCH_METRICS_NAMESPACE': 'KoboETL',
            'BATCH_CLOUDWATCH_METRICS': 'true'
        }
        
        if self.config.get('kobo_webhook_secret'):
            env_vars['KOBO_WEBHOOK_SECRET'] = self.config['kobo_webhook_secret']
        
        # Save to file
        self._save_config_file('environment_variables.json', env_vars)
        self._save_env_file('.env.generated', env_vars)
        
        print("✅ Environment variables generated")
    
    def _generate_iam_policy(self):
        """Generate IAM policy for Lambda execution role."""
        print("🔐 Generating IAM policy...")
        
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": [
                        "logs:CreateLogGroup",
                        "logs:CreateLogStream",
                        "logs:PutLogEvents"
                    ],
                    "Resource": f"arn:aws:logs:{self.config['aws_region']}:*:*"
                },
                {
                    "Effect": "Allow",
                    "Action": [
                        "s3:GetObject",
                        "s3:PutObject",
                        "s3:DeleteObject"
                    ],
                    "Resource": f"arn:aws:s3:::{self.config['s3_bucket']}/*"
                }
            ]
        }
        
        # Add VPC permissions if needed
        if self.config.get('use_vpc'):
            policy["Statement"].append({
                "Effect": "Allow",
                "Action": [
                    "ec2:CreateNetworkInterface",
                    "ec2:DescribeNetworkInterfaces",
                    "ec2:DeleteNetworkInterface"
                ],
                "Resource": "*"
            })
        
        # Add Secrets Manager permissions if enabled
        if self.config.get('use_secrets_manager'):
            policy["Statement"].append({
                "Effect": "Allow",
                "Action": [
                    "secretsmanager:GetSecretValue"
                ],
                "Resource": f"arn:aws:secretsmanager:{self.config['aws_region']}:*:secret:kobo-pipeline-*"
            })
        
        # Add CloudWatch permissions if monitoring enabled
        if self.config.get('enable_cloudwatch_metrics') or self.config.get('enable_cloudwatch_alarms'):
            policy["Statement"].append({
                "Effect": "Allow",
                "Action": [
                    "cloudwatch:PutMetricData",
                    "cloudwatch:PutMetricAlarm",
                    "cloudwatch:PutDashboard"
                ],
                "Resource": "*"
            })
        
        self._save_config_file('iam_policy.json', policy)
        print("✅ IAM policy generated")
    
    def _generate_setup_checklist(self):
        """Generate step-by-step setup checklist."""
        print("📋 Generating setup checklist...")
        
        checklist = f"""# AWS Lambda Setup Checklist for {self.config['function_name']}

## Pre-Deployment Steps

### 1. Create Deployment Package
- [ ] Run: `python scripts/create_deployment_package.py`
- [ ] Verify package: `kobo-pipeline-deployment.zip` created
- [ ] Package size should be < 50MB

### 2. Set Up AWS Resources

#### S3 Bucket
- [ ] Create S3 bucket: `{self.config['s3_bucket']}`
- [ ] Enable versioning
- [ ] Block public access
- [ ] Configure lifecycle policies

#### IAM Role
- [ ] Create Lambda execution role: `{self.config['function_name']}-role`
- [ ] Attach policy from: `aws-setup/iam_policy.json`
- [ ] Note role ARN for Lambda creation

"""

        if self.config.get('use_vpc'):
            checklist += """#### VPC Configuration
- [ ] Create/identify VPC for Lambda
- [ ] Create private subnets for Lambda
- [ ] Create security group for Lambda (outbound PostgreSQL)
- [ ] Configure RDS security group (inbound from Lambda)
- [ ] Set up NAT Gateway for internet access

"""

        if self.config.get('use_secrets_manager'):
            checklist += """#### Secrets Manager
- [ ] Create secret: `kobo-pipeline-db-credentials`
- [ ] Store database credentials securely
- [ ] Create secret: `kobo-pipeline-kobo-credentials`
- [ ] Store Kobo API credentials securely
- [ ] Update environment variables to use secret ARNs

"""

        checklist += f"""### 3. Create Lambda Function

#### Basic Configuration
- [ ] Function name: `{self.config['function_name']}`
- [ ] Runtime: Python 3.9
- [ ] Handler: `src.handlers.lambda_handler.lambda_handler`
- [ ] Memory: {self.config['memory_size']} MB
- [ ] Timeout: {self.config['timeout']} seconds
- [ ] Execution role: (from step 2)

#### Upload Code
- [ ] Upload `kobo-pipeline-deployment.zip`
- [ ] Verify code appears in editor
- [ ] Check file structure is correct

#### Environment Variables
- [ ] Copy from: `aws-setup/.env.generated`
- [ ] Update sensitive values if needed
- [ ] Verify all required variables are set

"""

        if self.config.get('use_vpc'):
            checklist += """#### VPC Configuration
- [ ] Select VPC and subnets
- [ ] Attach security groups
- [ ] Test connectivity to database

"""

        if self.config.get('enable_api_gateway'):
            checklist += """### 4. Set Up API Gateway
- [ ] Create REST API: `kobo-pipeline-api`
- [ ] Create resource: `/webhook`
- [ ] Create method: POST
- [ ] Integrate with Lambda function
- [ ] Enable CORS if needed
- [ ] Deploy to stage: `prod`
- [ ] Note invoke URL for Kobo webhook

"""

        if any([self.config.get('enable_cloudwatch_metrics'), 
               self.config.get('enable_cloudwatch_alarms')]):
            checklist += f"""### 5. Set Up Monitoring
- [ ] Run: `python scripts/create_dashboard.py {self.config['function_name']}`
- [ ] Create SNS topic for alerts
- [ ] Subscribe email: `{self.config.get('notification_email', 'your-email@example.com')}`
- [ ] Run: `python scripts/create_alarms.py {self.config['function_name']} <sns-topic-arn>`
- [ ] Test alert notifications

"""

        checklist += """## Testing Steps

### 1. Health Check
- [ ] Create test event (health check)
- [ ] Verify function executes successfully
- [ ] Check CloudWatch logs for errors
- [ ] Verify database connectivity

### 2. Data Processing Test
- [ ] Create test event with sample Kobo data
- [ ] Verify data is processed and stored
- [ ] Check database for new records
- [ ] Verify error handling works

### 3. Integration Test
- [ ] Configure Kobo webhook URL
- [ ] Submit test survey response
- [ ] Verify end-to-end processing
- [ ] Check monitoring dashboards

## Post-Deployment

### 1. Monitoring Setup
- [ ] Verify CloudWatch logs are appearing
- [ ] Check metrics are being emitted
- [ ] Test alert notifications
- [ ] Review dashboard functionality

### 2. Performance Tuning
- [ ] Monitor execution duration
- [ ] Adjust memory if needed
- [ ] Review concurrent execution limits
- [ ] Optimize database connection pooling

### 3. Security Review
- [ ] Verify minimal IAM permissions
- [ ] Check encryption at rest
- [ ] Review network security groups
- [ ] Validate secret management

## Configuration Summary

**Function Name:** {self.config['function_name']}
**Environment:** {self.config['environment']}
**Region:** {self.config['aws_region']}
**Memory:** {self.config['memory_size']} MB
**Timeout:** {self.config['timeout']} seconds
**Database:** {self.config['db_host']}:{self.config['db_port']}/{self.config['db_name']}
**S3 Bucket:** {self.config['s3_bucket']}
**Monitoring:** {"Full" if self.config.get('enable_cloudwatch_dashboards') else "Minimal" if self.config.get('enable_cloudwatch_metrics') else "Database Only"}

## Troubleshooting

### Common Issues
- **Timeout errors:** Increase memory or timeout settings
- **Database connection:** Check VPC/security group configuration
- **Permission errors:** Review IAM policy and role
- **Package size:** Use Lambda layers for large dependencies

### Useful Commands
```bash
# Check CloudWatch logs
aws logs tail /aws/lambda/{self.config['function_name']} --follow

# Test function
aws lambda invoke --function-name {self.config['function_name']} response.json

# Check metrics
aws cloudwatch get-metric-statistics --namespace KoboETL --metric-name ProcessingDuration
```

Generated on: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        self._save_text_file('setup_checklist.md', checklist)
        print("✅ Setup checklist generated")
    
    def _prompt(self, message: str, default: Optional[str] = None, 
               required: bool = True, sensitive: bool = False,
               help_text: Optional[str] = None) -> str:
        """Prompt user for input with validation."""
        if help_text:
            print(f"💡 {help_text}")
        
        prompt_text = message
        if default:
            prompt_text += f" [{default}]"
        prompt_text += ": "
        
        while True:
            if sensitive:
                import getpass
                value = getpass.getpass(prompt_text)
            else:
                value = input(prompt_text).strip()
            
            if not value and default:
                return default
            elif not value and required:
                print("❌ This field is required. Please enter a value.")
                continue
            elif not value and not required:
                return ""
            else:
                return value
    
    def _prompt_int(self, message: str, default: int, 
                   min_val: Optional[int] = None, max_val: Optional[int] = None,
                   help_text: Optional[str] = None) -> int:
        """Prompt user for integer input with validation."""
        if help_text:
            print(f"💡 {help_text}")
        
        while True:
            try:
                value_str = self._prompt(message, str(default), required=True)
                value = int(value_str)
                
                if min_val is not None and value < min_val:
                    print(f"❌ Value must be at least {min_val}")
                    continue
                if max_val is not None and value > max_val:
                    print(f"❌ Value must be at most {max_val}")
                    continue
                
                return value
            except ValueError:
                print("❌ Please enter a valid number")
    
    def _prompt_choice(self, message: str, choices: list, default: str,
                      help_text: Optional[str] = None) -> str:
        """Prompt user to choose from a list of options."""
        if help_text:
            print(f"💡 {help_text}")
        
        print(f"Options: {', '.join(choices)}")
        
        while True:
            value = self._prompt(message, default)
            if value in choices:
                return value
            else:
                print(f"❌ Please choose from: {', '.join(choices)}")
    
    def _prompt_yes_no(self, message: str, default: bool = True,
                      help_text: Optional[str] = None) -> bool:
        """Prompt user for yes/no input."""
        if help_text:
            print(f"💡 {help_text}")
        
        default_str = "Y/n" if default else "y/N"
        
        while True:
            value = input(f"{message} [{default_str}]: ").strip().lower()
            
            if not value:
                return default
            elif value in ['y', 'yes', 'true', '1']:
                return True
            elif value in ['n', 'no', 'false', '0']:
                return False
            else:
                print("❌ Please enter y/yes or n/no")
    
    def _save_config_file(self, filename: str, data: Dict[str, Any]):
        """Save configuration data as JSON file."""
        output_dir = self.project_root / "aws-setup"
        output_dir.mkdir(exist_ok=True)
        
        output_file = output_dir / filename
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"  📄 Saved: {output_file}")
    
    def _save_env_file(self, filename: str, env_vars: Dict[str, str]):
        """Save environment variables as .env file."""
        output_dir = self.project_root / "aws-setup"
        output_dir.mkdir(exist_ok=True)
        
        output_file = output_dir / filename
        with open(output_file, 'w') as f:
            f.write("# Generated AWS Lambda Environment Variables\n")
            f.write(f"# Generated on: {__import__('datetime').datetime.now().isoformat()}\n\n")
            
            for key, value in env_vars.items():
                f.write(f"{key}={value}\n")
        
        print(f"  📄 Saved: {output_file}")
    
    def _save_text_file(self, filename: str, content: str):
        """Save text content to file."""
        output_dir = self.project_root / "aws-setup"
        output_dir.mkdir(exist_ok=True)
        
        output_file = output_dir / filename
        with open(output_file, 'w') as f:
            f.write(content)
        
        print(f"  📄 Saved: {output_file}")

def main():
    """Main function for command-line usage."""
    wizard = LambdaConfigWizard()
    
    try:
        wizard.run_wizard()
        
        print("\n📁 Generated files:")
        print("  📄 aws-setup/environment_variables.json")
        print("  📄 aws-setup/.env.generated")
        print("  📄 aws-setup/iam_policy.json")
        print("  📄 aws-setup/setup_checklist.md")
        
        print("\n🚀 Next steps:")
        print("1. Review generated configuration files")
        print("2. Follow the setup checklist step by step")
        print("3. Create deployment package: python scripts/create_deployment_package.py")
        print("4. Upload to AWS Lambda and configure")
        
    except KeyboardInterrupt:
        print("\n\n❌ Configuration cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error during configuration: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()