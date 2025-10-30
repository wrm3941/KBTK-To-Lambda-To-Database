# AWS Lambda Setup Guide - Step by Step

## Overview

This guide walks you through setting up the Kobo Toolkit data pipeline Lambda function using the AWS Console. We'll cover both manual setup and best practices for production deployment.

## Prerequisites

### 1. AWS Account Setup
- ✅ AWS Account with appropriate permissions
- ✅ IAM user with Lambda, RDS, S3, CloudWatch permissions
- ✅ PostgreSQL database (RDS or self-hosted)
- ✅ Kobo Toolkit account and API credentials

### 2. Required AWS Services
- **AWS Lambda**: Compute service for the pipeline
- **Amazon RDS**: PostgreSQL database (recommended)
- **Amazon S3**: File storage for attachments
- **AWS Secrets Manager**: Secure credential storage
- **CloudWatch**: Monitoring and logging
- **API Gateway**: HTTP endpoint for webhooks

## Step 1: Prepare Your Code Package

### 1.1 Create Deployment Package
```powershell
# Navigate to your project directory
cd c:\DevelopmentTest\Datmodo-pipeline-source\KOBO-Toolkit\KBTK-To-Lambda-To-Database

# Create deployment package
python scripts/create_deployment_package.py

# This creates kobo-pipeline-deployment.zip
```

### 1.2 Verify Package Contents
The deployment package should include:
- `src/` directory with all Python code
- `requirements.txt` with dependencies
- Configuration files
- Lambda layers for dependencies

## Step 2: Create Lambda Function

### 2.1 Access Lambda Console
1. Sign in to AWS Console
2. Navigate to **AWS Lambda** service
3. Click **"Create function"**

### 2.2 Choose Creation Method
**✅ RECOMMENDED: Select "Author from scratch"**

**Why not other options:**
- ❌ **Use a blueprint**: No ETL-specific blueprints, would need major modifications
- ❌ **Container image**: Overkill for our Python app, slower cold starts, higher complexity

### 2.3 Basic Configuration
```
Creation method: Author from scratch
Function name: kobo-data-processor
Runtime: Python 3.9
Architecture: x86_64 (or arm64 for 20% cost savings)
```

### 2.3 Execution Role Setup
**Option A: Create New Role (Recommended)**
- Choose **"Create a new role with basic Lambda permissions"**
- We'll add specific permissions later

**Option B: Use Existing Role**
- Choose **"Use an existing role"**
- Select role with Lambda, RDS, S3 permissions

### 2.4 Advanced Settings
```
Description: Kobo Toolkit data processing pipeline
Timeout: 5 minutes (300 seconds)
Memory: 1024 MB
```

## Step 3: Upload Function Code

### 3.1 Upload Deployment Package
1. In Lambda function configuration
2. Go to **"Code"** tab
3. Click **"Upload from"** → **".zip file"**
4. Select `kobo-pipeline-deployment.zip`
5. Click **"Save"**

### 3.2 Configure Handler
```
Runtime settings:
Handler: src.handlers.lambda_handler.lambda_handler
```

### 3.3 Verify Code Upload
- Check that `src/` directory appears in code editor
- Verify all modules are present
- Test basic syntax by clicking **"Test"**

## Step 4: Configure Environment Variables

### 4.1 Database Configuration
```
DB_HOST = your-rds-endpoint.amazonaws.com
DB_PORT = 5432
DB_NAME = kobo_pipeline
DB_USERNAME = kobo_user
DB_PASSWORD = your-secure-password
DB_SSL_MODE = require
```

### 4.2 Kobo Toolkit Configuration
```
KOBO_API_URL = https://kf.kobotoolbox.org/api/v2/
KOBO_USERNAME = your-kobo-username
KOBO_PASSWORD = your-kobo-password
KOBO_WEBHOOK_SECRET = your-webhook-secret
```

### 4.3 AWS Configuration
```
AWS_REGION = us-east-1
ENVIRONMENT = production
LOG_LEVEL = INFO
CLOUDWATCH_LOG_GROUP = /aws/lambda/kobo-data-processor
```

### 4.4 CloudWatch Monitoring (Choose Profile)

**Full Monitoring Profile:**
```
ENABLE_CLOUDWATCH_METRICS = true
ENABLE_CLOUDWATCH_LOGS = true
ENABLE_CLOUDWATCH_DASHBOARDS = true
ENABLE_CLOUDWATCH_ALARMS = true
ENABLE_DATABASE_LOGGING = true
CLOUDWATCH_METRICS_NAMESPACE = KoboETL
```

**Minimal Monitoring Profile:**
```
ENABLE_CLOUDWATCH_METRICS = true
ENABLE_CLOUDWATCH_LOGS = false
ENABLE_CLOUDWATCH_DASHBOARDS = false
ENABLE_CLOUDWATCH_ALARMS = true
ENABLE_DATABASE_LOGGING = true
CLOUDWATCH_METRICS_NAMESPACE = KoboETL/Essential
```

**Database Only Profile:**
```
ENABLE_CLOUDWATCH_METRICS = false
ENABLE_CLOUDWATCH_LOGS = false
ENABLE_CLOUDWATCH_DASHBOARDS = false
ENABLE_CLOUDWATCH_ALARMS = false
ENABLE_DATABASE_LOGGING = true
```

## Step 5: Configure IAM Permissions

### 5.1 Create Custom IAM Policy
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "logs:CreateLogGroup",
                "logs:CreateLogStream",
                "logs:PutLogEvents"
            ],
            "Resource": "arn:aws:logs:*:*:*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "rds:DescribeDBInstances",
                "rds:DescribeDBClusters"
            ],
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:PutObject",
                "s3:DeleteObject"
            ],
            "Resource": "arn:aws:s3:::your-kobo-bucket/*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "secretsmanager:GetSecretValue"
            ],
            "Resource": "arn:aws:secretsmanager:*:*:secret:kobo-pipeline-*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "cloudwatch:PutMetricData",
                "cloudwatch:PutDashboard",
                "cloudwatch:PutMetricAlarm"
            ],
            "Resource": "*"
        }
    ]
}
```

### 5.2 Attach Policy to Lambda Role
1. Go to **IAM Console**
2. Find Lambda execution role
3. Click **"Attach policies"**
4. Attach the custom policy above

## Step 6: Set Up Database Connection

### 6.1 VPC Configuration (if using RDS in VPC)
```
VPC: Select your VPC
Subnets: Select private subnets
Security Groups: Create Lambda security group
```

### 6.2 Security Group Rules
**Lambda Security Group (Outbound):**
```
Type: PostgreSQL
Port: 5432
Destination: RDS Security Group
```

**RDS Security Group (Inbound):**
```
Type: PostgreSQL
Port: 5432
Source: Lambda Security Group
```

### 6.3 Test Database Connection
```python
# Test event for database connection
{
    "httpMethod": "GET",
    "path": "/health",
    "headers": {},
    "body": null
}
```

## Step 7: Configure API Gateway (Optional)

### 7.1 Create REST API
1. Go to **API Gateway Console**
2. Click **"Create API"**
3. Choose **"REST API"**
4. API name: `kobo-pipeline-api`

### 7.2 Create Resource and Method
```
Resource path: /webhook
HTTP Method: POST
Integration type: Lambda Function
Lambda Function: kobo-data-processor
```

### 7.3 Enable CORS
```
Access-Control-Allow-Origin: *
Access-Control-Allow-Headers: Content-Type,X-Amz-Date,Authorization
Access-Control-Allow-Methods: POST,OPTIONS
```

### 7.4 Deploy API
1. Click **"Actions"** → **"Deploy API"**
2. Stage: `prod`
3. Note the **Invoke URL**

## Step 8: Set Up Monitoring and Alerting

### 8.1 Create CloudWatch Dashboard
```powershell
# Run the dashboard creation script
python scripts/create_dashboard.py kobo-data-processor us-east-1
```

### 8.2 Create CloudWatch Alarms
```powershell
# Create alarms with SNS notifications
python scripts/create_alarms.py kobo-data-processor arn:aws:sns:us-east-1:123456789012:kobo-alerts
```

### 8.3 Set Up SNS Notifications
1. Go to **SNS Console**
2. Create topic: `kobo-pipeline-alerts`
3. Add email subscription
4. Confirm subscription

## Step 9: Testing and Validation

### 9.1 Unit Tests
```python
# Test with sample data
{
    "httpMethod": "POST",
    "body": "[{\"_id\": 123, \"formhub/uuid\": \"test-form\", \"start\": \"2025-10-29T10:00:00Z\", \"end\": \"2025-10-29T10:15:00Z\", \"_submission_time\": \"2025-10-29T10:15:30Z\"}]",
    "headers": {
        "Content-Type": "application/json"
    }
}
```

### 9.2 Health Check Test
```python
# Health check event
{
    "httpMethod": "GET",
    "path": "/health"
}
```

### 9.3 Load Testing
```python
# Batch processing test
{
    "httpMethod": "POST",
    "body": "[/* array of 50+ test records */]"
}
```

## Step 10: Production Deployment Best Practices

### 10.1 Use AWS SAM for Infrastructure as Code
```yaml
# template.yaml - Use the provided CloudFormation template
sam build
sam deploy --guided
```

### 10.2 Environment-Specific Configurations
```
Development: Minimal monitoring, verbose logging
Staging: Full monitoring, moderate logging  
Production: Full monitoring, optimized logging
```

### 10.3 Security Best Practices

#### Use AWS Secrets Manager
```python
# Instead of environment variables for sensitive data
DB_PASSWORD_SECRET_ARN = arn:aws:secretsmanager:us-east-1:123456789012:secret:kobo-db-password
KOBO_CREDENTIALS_SECRET_ARN = arn:aws:secretsmanager:us-east-1:123456789012:secret:kobo-api-creds
```

#### Enable Encryption
```
Function encryption: Enable with customer-managed KMS key
S3 bucket encryption: Enable with KMS
RDS encryption: Enable at rest encryption
```

#### Network Security
```
Lambda VPC: Deploy in private subnets
RDS: Deploy in private subnets
NAT Gateway: For outbound internet access
VPC Endpoints: For AWS service access
```

### 10.4 Performance Optimization

#### Memory and Timeout Tuning
```
Start with: 1024 MB, 300 seconds
Monitor: CloudWatch metrics
Optimize: Based on actual usage patterns
```

#### Concurrency Management
```
Reserved concurrency: Set based on database connection limits
Provisioned concurrency: For consistent performance (optional)
```

#### Database Connection Pooling
```python
# Already implemented in src/database/manager.py
max_connections = 10  # Tune based on RDS instance
connection_timeout = 30
```

### 10.5 Monitoring and Alerting Strategy

#### Key Metrics to Monitor
```
Lambda Duration: > 30 seconds
Lambda Errors: > 3 in 5 minutes
Database Connections: > 80% of max
Data Quality Score: < 85%
Processing Failures: > 2 per hour
```

#### Alert Escalation
```
Level 1: Email notifications
Level 2: SMS for critical errors
Level 3: PagerDuty integration for production
```

### 10.6 Cost Optimization

#### CloudWatch Cost Management
```powershell
# Use minimal profile for cost savings
python scripts/toggle_cloudwatch.py switch minimal

# Monitor costs in AWS Cost Explorer
# Set up billing alerts
```

#### Lambda Cost Optimization
```
Right-size memory allocation
Use ARM architecture (Graviton2) if compatible
Monitor invocation patterns
Implement caching where appropriate
```

## Step 11: Maintenance and Updates

### 11.1 Regular Monitoring
- **Daily**: Check CloudWatch dashboards
- **Weekly**: Review error logs and performance
- **Monthly**: Analyze cost trends and optimize

### 11.2 Version Management
```python
# Use Lambda versions and aliases
Version: $LATEST for development
Alias: PROD pointing to stable version
Blue/Green: Deploy to new version, switch alias
```

### 11.3 Database Maintenance
```sql
-- Regular maintenance queries
VACUUM ANALYZE survey_submissions;
REINDEX INDEX CONCURRENTLY idx_submissions_created_at;

-- Monitor table sizes
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables WHERE schemaname = 'public';
```

### 11.4 Backup Strategy
```
Lambda: Code in version control + deployment packages
Database: Automated RDS backups + manual snapshots
S3: Cross-region replication for attachments
Configuration: Infrastructure as Code (SAM/CloudFormation)
```

## Common Issues and Troubleshooting

### Issue 1: Database Connection Timeouts
```
Solution: Check VPC configuration, security groups, and connection limits
Debug: Enable detailed logging, check CloudWatch logs
```

### Issue 2: Lambda Cold Starts
```
Solution: Consider provisioned concurrency for critical workloads
Alternative: Keep functions warm with CloudWatch Events
```

### Issue 3: Memory or Timeout Issues
```
Solution: Increase memory allocation, optimize code
Monitor: Use CloudWatch metrics to find optimal settings
```

### Issue 4: Permission Errors
```
Solution: Review IAM policies, ensure least privilege
Test: Use IAM policy simulator
```

### Issue 5: High CloudWatch Costs
```
Solution: Switch to minimal monitoring profile
Command: python scripts/toggle_cloudwatch.py switch minimal
```

## Deployment Checklist

### Pre-Deployment
- [ ] Code tested locally
- [ ] Database schema updated
- [ ] Environment variables configured
- [ ] IAM permissions verified
- [ ] Security review completed

### Deployment
- [ ] Deploy to staging first
- [ ] Run integration tests
- [ ] Monitor initial performance
- [ ] Deploy to production
- [ ] Verify health checks

### Post-Deployment
- [ ] Monitor CloudWatch metrics
- [ ] Check error logs
- [ ] Verify database connections
- [ ] Test webhook endpoints
- [ ] Document any issues

This comprehensive setup ensures a robust, secure, and well-monitored Kobo data pipeline on AWS Lambda! 🚀