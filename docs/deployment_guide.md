# Deployment Guide

This guide provides detailed instructions for deploying the Kobo Toolkit to PostgreSQL data pipeline in different environments.

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Environment Setup](#environment-setup)
3. [Development Deployment](#development-deployment)
4. [Staging Deployment](#staging-deployment)
5. [Production Deployment](#production-deployment)
6. [Post-Deployment Configuration](#post-deployment-configuration)
7. [Rollback Procedures](#rollback-procedures)
8. [Monitoring Setup](#monitoring-setup)
9. [Troubleshooting](#troubleshooting)

## Pre-Deployment Checklist

### Prerequisites

- [ ] AWS CLI v2 installed and configured
- [ ] AWS SAM CLI installed
- [ ] Python 3.9+ installed
- [ ] Git repository cloned locally
- [ ] Required AWS permissions configured
- [ ] PostgreSQL database available (RDS or self-hosted)
- [ ] Kobo Toolkit account with API access

### AWS Permissions Required

Ensure your AWS user/role has the following permissions:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "lambda:*",
                "apigateway:*",
                "iam:CreateRole",
                "iam:DeleteRole",
                "iam:GetRole",
                "iam:PassRole",
                "iam:AttachRolePolicy",
                "iam:DetachRolePolicy",
                "cloudformation:*",
                "s3:*",
                "secretsmanager:*",
                "kms:*",
                "logs:*",
                "cloudwatch:*",
                "sqs:*"
            ],
            "Resource": "*"
        }
    ]
}
```

### Database Requirements

- PostgreSQL 13+ (recommended: 14 or 15)
- Minimum 2 vCPUs, 4GB RAM for production
- Sufficient storage (estimate 100MB per 10,000 submissions)
- Network connectivity from Lambda (VPC configuration if needed)

## Environment Setup

### 1. Clone and Setup Repository

```bash
git clone <repository-url>
cd kobo-pipeline
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure AWS CLI

```bash
aws configure
# AWS Access Key ID: YOUR_ACCESS_KEY
# AWS Secret Access Key: YOUR_SECRET_KEY
# Default region name: us-east-1
# Default output format: json
```

### 3. Create S3 Deployment Bucket

```bash
# Create bucket for deployment artifacts
aws s3 mb s3://your-deployment-bucket-name --region us-east-1

# Enable versioning
aws s3api put-bucket-versioning \
    --bucket your-deployment-bucket-name \
    --versioning-configuration Status=Enabled
```

## Development Deployment

### 1. Create Development Database

#### Option A: Using AWS RDS

```bash
# Create RDS PostgreSQL instance
aws rds create-db-instance \
    --db-instance-identifier kobo-pipeline-dev \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --engine-version 14.9 \
    --master-username postgres \
    --master-user-password "SecurePassword123!" \
    --allocated-storage 20 \
    --storage-type gp2 \
    --vpc-security-group-ids sg-xxxxxxxxx \
    --db-name kobo_pipeline_dev \
    --backup-retention-period 7 \
    --storage-encrypted \
    --deletion-protection
```

#### Option B: Using Docker (Local Development)

```bash
# Start PostgreSQL container
docker run --name postgres-dev \
    -e POSTGRES_DB=kobo_pipeline_dev \
    -e POSTGRES_USER=postgres \
    -e POSTGRES_PASSWORD=devpassword \
    -p 5432:5432 \
    -d postgres:14

# Wait for container to be ready
sleep 10

# Test connection
psql -h localhost -U postgres -d kobo_pipeline_dev -c "SELECT version();"
```

### 2. Configure Development Parameters

Create `infrastructure/parameters-development.json`:

```json
[
  {
    "ParameterKey": "Environment",
    "ParameterValue": "development"
  },
  {
    "ParameterKey": "DBHost",
    "ParameterValue": "your-dev-db-endpoint.region.rds.amazonaws.com"
  },
  {
    "ParameterKey": "DBPort",
    "ParameterValue": "5432"
  },
  {
    "ParameterKey": "DBName",
    "ParameterValue": "kobo_pipeline_dev"
  },
  {
    "ParameterKey": "DBUsername",
    "ParameterValue": "postgres"
  },
  {
    "ParameterKey": "DBPassword",
    "ParameterValue": "SecurePassword123!"
  },
  {
    "ParameterKey": "KoboApiUrl",
    "ParameterValue": "https://kf.kobotoolbox.org/api/v2/"
  },
  {
    "ParameterKey": "KoboUsername",
    "ParameterValue": "your-kobo-username"
  },
  {
    "ParameterKey": "KoboPassword",
    "ParameterValue": "your-kobo-password"
  }
]
```

### 3. Deploy Development Stack

```bash
# Set deployment bucket
export DEPLOYMENT_BUCKET=your-deployment-bucket-name

# Run deployment script
./scripts/deploy.sh development

# Or deploy manually
sam build
sam deploy \
    --template-file infrastructure/template.yaml \
    --stack-name kobo-pipeline-dev \
    --parameter-overrides file://infrastructure/parameters-development.json \
    --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM \
    --s3-bucket $DEPLOYMENT_BUCKET \
    --region us-east-1 \
    --confirm-changeset
```

### 4. Initialize Development Database

```bash
# Get database secret ARN from stack outputs
DB_SECRET=$(aws cloudformation describe-stacks \
    --stack-name kobo-pipeline-dev \
    --query 'Stacks[0].Outputs[?OutputKey==`DatabaseSecretArn`].OutputValue' \
    --output text)

# Initialize database schema
python scripts/init_database.py --secret-arn $DB_SECRET --region us-east-1
```

### 5. Test Development Deployment

```bash
# Get webhook URL
WEBHOOK_URL=$(aws cloudformation describe-stacks \
    --stack-name kobo-pipeline-dev \
    --query 'Stacks[0].Outputs[?OutputKey==`WebhookUrl`].OutputValue' \
    --output text)

# Get API key
API_KEY=$(aws cloudformation describe-stacks \
    --stack-name kobo-pipeline-dev \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiKey`].OutputValue' \
    --output text)

# Test health endpoint
curl -H "x-api-key: $API_KEY" "$WEBHOOK_URL/../health"

# Test with sample data
python scripts/test_local.py --test all
```

## Staging Deployment

### 1. Create Staging Database

```bash
# Create production-like RDS instance
aws rds create-db-instance \
    --db-instance-identifier kobo-pipeline-staging \
    --db-instance-class db.t3.small \
    --engine postgres \
    --engine-version 14.9 \
    --master-username postgres \
    --master-user-password "StagingPassword456!" \
    --allocated-storage 50 \
    --storage-type gp2 \
    --vpc-security-group-ids sg-xxxxxxxxx \
    --db-name kobo_pipeline_staging \
    --backup-retention-period 7 \
    --storage-encrypted \
    --deletion-protection \
    --multi-az
```

### 2. Configure Staging Parameters

Create `infrastructure/parameters-staging.json`:

```json
[
  {
    "ParameterKey": "Environment",
    "ParameterValue": "staging"
  },
  {
    "ParameterKey": "DBHost",
    "ParameterValue": "kobo-pipeline-staging.xxxxxxxxx.us-east-1.rds.amazonaws.com"
  },
  {
    "ParameterKey": "DBPort",
    "ParameterValue": "5432"
  },
  {
    "ParameterKey": "DBName",
    "ParameterValue": "kobo_pipeline_staging"
  },
  {
    "ParameterKey": "DBUsername",
    "ParameterValue": "postgres"
  },
  {
    "ParameterKey": "DBPassword",
    "ParameterValue": "StagingPassword456!"
  },
  {
    "ParameterKey": "KoboApiUrl",
    "ParameterValue": "https://kf.kobotoolbox.org/api/v2/"
  },
  {
    "ParameterKey": "KoboUsername",
    "ParameterValue": "staging-kobo-user"
  },
  {
    "ParameterKey": "KoboPassword",
    "ParameterValue": "staging-kobo-password"
  }
]
```

### 3. Deploy Staging Stack

```bash
# Deploy to staging
./scripts/deploy.sh staging kobo-pipeline-staging

# Verify deployment
aws cloudformation describe-stacks --stack-name kobo-pipeline-staging
```

### 4. Run Staging Tests

```bash
# Load test with larger dataset
python scripts/test_local.py --test performance --benchmark

# Integration tests
pytest tests/integration/ -v --env=staging
```

## Production Deployment

### 1. Create Production Database

```bash
# Create production RDS instance with high availability
aws rds create-db-instance \
    --db-instance-identifier kobo-pipeline-prod \
    --db-instance-class db.r5.large \
    --engine postgres \
    --engine-version 14.9 \
    --master-username kobo_admin \
    --master-user-password "$(openssl rand -base64 32)" \
    --allocated-storage 100 \
    --max-allocated-storage 1000 \
    --storage-type gp2 \
    --vpc-security-group-ids sg-xxxxxxxxx \
    --db-subnet-group-name production-subnet-group \
    --db-name kobo_pipeline_prod \
    --backup-retention-period 30 \
    --backup-window "03:00-04:00" \
    --maintenance-window "sun:04:00-sun:05:00" \
    --storage-encrypted \
    --kms-key-id alias/rds-encryption \
    --deletion-protection \
    --multi-az \
    --performance-insights-enabled \
    --performance-insights-retention-period 7 \
    --monitoring-interval 60 \
    --monitoring-role-arn arn:aws:iam::account:role/rds-monitoring-role \
    --enable-cloudwatch-logs-exports postgresql \
    --copy-tags-to-snapshot
```

### 2. Configure Production Parameters

**Important**: Use AWS Secrets Manager for production passwords:

```bash
# Create database password in Secrets Manager
aws secretsmanager create-secret \
    --name kobo-pipeline-prod-db-password \
    --description "Production database password" \
    --secret-string "$(openssl rand -base64 32)"

# Create Kobo credentials in Secrets Manager
aws secretsmanager create-secret \
    --name kobo-pipeline-prod-kobo-creds \
    --description "Production Kobo credentials" \
    --secret-string '{"username":"prod-user","password":"prod-password"}'
```

Create `infrastructure/parameters-production.json`:

```json
[
  {
    "ParameterKey": "Environment",
    "ParameterValue": "production"
  },
  {
    "ParameterKey": "DBHost",
    "ParameterValue": "kobo-pipeline-prod.xxxxxxxxx.us-east-1.rds.amazonaws.com"
  },
  {
    "ParameterKey": "DBPort",
    "ParameterValue": "5432"
  },
  {
    "ParameterKey": "DBName",
    "ParameterValue": "kobo_pipeline_prod"
  },
  {
    "ParameterKey": "DBUsername",
    "ParameterValue": "kobo_admin"
  },
  {
    "ParameterKey": "DBPassword",
    "ParameterValue": "{{resolve:secretsmanager:kobo-pipeline-prod-db-password:SecretString}}"
  },
  {
    "ParameterKey": "KoboApiUrl",
    "ParameterValue": "https://kf.kobotoolbox.org/api/v2/"
  },
  {
    "ParameterKey": "KoboUsername",
    "ParameterValue": "{{resolve:secretsmanager:kobo-pipeline-prod-kobo-creds:SecretString:username}}"
  },
  {
    "ParameterKey": "KoboPassword",
    "ParameterValue": "{{resolve:secretsmanager:kobo-pipeline-prod-kobo-creds:SecretString:password}}"
  }
]
```

### 3. Production Deployment Process

```bash
# Create change set first (for review)
sam deploy \
    --template-file infrastructure/template.yaml \
    --stack-name kobo-pipeline-prod \
    --parameter-overrides file://infrastructure/parameters-production.json \
    --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM \
    --s3-bucket $DEPLOYMENT_BUCKET \
    --region us-east-1 \
    --no-execute-changeset

# Review change set in AWS Console, then execute
aws cloudformation execute-change-set \
    --change-set-name <changeset-name> \
    --stack-name kobo-pipeline-prod

# Monitor deployment
aws cloudformation wait stack-update-complete --stack-name kobo-pipeline-prod
```

### 4. Production Post-Deployment

```bash
# Initialize production database
DB_SECRET=$(aws cloudformation describe-stacks \
    --stack-name kobo-pipeline-prod \
    --query 'Stacks[0].Outputs[?OutputKey==`DatabaseSecretArn`].OutputValue' \
    --output text)

python scripts/init_database.py --secret-arn $DB_SECRET --region us-east-1

# Verify database schema
python scripts/init_database.py --secret-arn $DB_SECRET --region us-east-1 --verify-only

# Run production health checks
WEBHOOK_URL=$(aws cloudformation describe-stacks \
    --stack-name kobo-pipeline-prod \
    --query 'Stacks[0].Outputs[?OutputKey==`WebhookUrl`].OutputValue' \
    --output text)

curl -f "${WEBHOOK_URL%/*}/health" || echo "Health check failed"
```

## Post-Deployment Configuration

### 1. Configure Kobo Webhook

After deployment, configure the webhook in Kobo Toolkit:

```bash
# Get webhook details
WEBHOOK_URL=$(aws cloudformation describe-stacks \
    --stack-name kobo-pipeline-prod \
    --query 'Stacks[0].Outputs[?OutputKey==`WebhookUrl`].OutputValue' \
    --output text)

API_KEY=$(aws cloudformation describe-stacks \
    --stack-name kobo-pipeline-prod \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiKey`].OutputValue' \
    --output text)

echo "Webhook URL: $WEBHOOK_URL"
echo "API Key: $API_KEY"
```

**Kobo Configuration Steps:**
1. Log into your Kobo project
2. Go to Settings → REST Services
3. Click "Add a new service"
4. Configure:
   - **Name**: "Data Pipeline"
   - **Endpoint URL**: `$WEBHOOK_URL`
   - **Select REST Service**: JSON POST
   - **Custom HTTP Headers**: `x-api-key: $API_KEY`
   - **Select fields to include**: All fields
   - **Select form**: Your survey form

### 2. Set Up CloudWatch Alarms

```bash
# Create SNS topic for alerts
aws sns create-topic --name kobo-pipeline-alerts

# Subscribe to alerts (replace with your email)
aws sns subscribe \
    --topic-arn arn:aws:sns:us-east-1:123456789012:kobo-pipeline-alerts \
    --protocol email \
    --notification-endpoint your-email@example.com

# Create CloudWatch alarms
aws cloudwatch put-metric-alarm \
    --alarm-name "KoboPipeline-HighErrorRate" \
    --alarm-description "High error rate in Kobo pipeline" \
    --metric-name Errors \
    --namespace AWS/Lambda \
    --statistic Sum \
    --period 300 \
    --threshold 5 \
    --comparison-operator GreaterThanThreshold \
    --evaluation-periods 2 \
    --alarm-actions arn:aws:sns:us-east-1:123456789012:kobo-pipeline-alerts \
    --dimensions Name=FunctionName,Value=kobo-pipeline-processor-prod
```

### 3. Configure Apache Superset

If using Apache Superset for dashboards:

```python
# Add to Superset database connections
DATABASE_URI = f"postgresql://username:password@{db_host}:5432/kobo_pipeline_prod"

# Test connection
from sqlalchemy import create_engine
engine = create_engine(DATABASE_URI)
with engine.connect() as conn:
    result = conn.execute("SELECT COUNT(*) FROM submissions")
    print(f"Total submissions: {result.scalar()}")
```

### 4. Set Up Log Aggregation

```bash
# Create log group for custom metrics
aws logs create-log-group --log-group-name /kobo-pipeline/custom-metrics

# Create metric filters for monitoring
aws logs put-metric-filter \
    --log-group-name /aws/lambda/kobo-pipeline-processor-prod \
    --filter-name "ValidationErrors" \
    --filter-pattern '{ $.event_type = "validation_error" }' \
    --metric-transformations \
        metricName=ValidationErrors,metricNamespace=KoboPipeline,metricValue=1
```

## Rollback Procedures

### Quick Rollback

```bash
# List previous stack versions
aws cloudformation describe-stack-events \
    --stack-name kobo-pipeline-prod \
    --query 'StackEvents[?ResourceType==`AWS::CloudFormation::Stack`]'

# Rollback to previous version
aws cloudformation cancel-update-stack --stack-name kobo-pipeline-prod

# Or update with previous template
sam deploy \
    --template-file previous-template.yaml \
    --stack-name kobo-pipeline-prod \
    --parameter-overrides file://infrastructure/parameters-production.json \
    --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM \
    --s3-bucket $DEPLOYMENT_BUCKET \
    --force-upload
```

### Database Rollback

```bash
# Restore from automated backup
aws rds restore-db-instance-from-db-snapshot \
    --db-instance-identifier kobo-pipeline-prod-rollback \
    --db-snapshot-identifier rds:kobo-pipeline-prod-2024-10-29-06-00

# Update connection strings to point to rollback instance
```

### Lambda Function Rollback

```bash
# List function versions
aws lambda list-versions-by-function \
    --function-name kobo-pipeline-processor-prod

# Update alias to previous version
aws lambda update-alias \
    --function-name kobo-pipeline-processor-prod \
    --name LIVE \
    --function-version 2  # Previous working version
```

## Monitoring Setup

### 1. CloudWatch Dashboard

Create a comprehensive dashboard:

```json
{
  "widgets": [
    {
      "type": "metric",
      "properties": {
        "metrics": [
          ["AWS/Lambda", "Invocations", "FunctionName", "kobo-pipeline-processor-prod"],
          [".", "Errors", ".", "."],
          [".", "Duration", ".", "."]
        ],
        "period": 300,
        "stat": "Sum",
        "region": "us-east-1",
        "title": "Lambda Metrics"
      }
    },
    {
      "type": "log",
      "properties": {
        "query": "SOURCE '/aws/lambda/kobo-pipeline-processor-prod'\n| fields @timestamp, @message\n| filter @message like /ERROR/\n| sort @timestamp desc\n| limit 100",
        "region": "us-east-1",
        "title": "Recent Errors"
      }
    }
  ]
}
```

### 2. Custom Metrics

```python
# In your Lambda function
import boto3

cloudwatch = boto3.client('cloudwatch')

def publish_custom_metric(metric_name, value, unit='Count'):
    cloudwatch.put_metric_data(
        Namespace='KoboPipeline',
        MetricData=[
            {
                'MetricName': metric_name,
                'Value': value,
                'Unit': unit,
                'Dimensions': [
                    {
                        'Name': 'Environment',
                        'Value': os.environ.get('ENVIRONMENT', 'unknown')
                    }
                ]
            }
        ]
    )

# Example usage
publish_custom_metric('RecordsProcessed', 100)
publish_custom_metric('DataQualityScore', 85.5, 'Percent')
```

## Troubleshooting

### Common Deployment Issues

#### 1. Stack Creation Fails

**Error**: "Role cannot be assumed by Lambda"
**Solution**: 
```bash
# Check IAM role trust policy
aws iam get-role --role-name KoboPipelineLambdaRole-prod

# Update trust policy if needed
aws iam update-assume-role-policy \
    --role-name KoboPipelineLambdaRole-prod \
    --policy-document file://trust-policy.json
```

#### 2. Database Connection Issues

**Error**: "could not connect to server"
**Solution**:
```bash
# Check security groups
aws ec2 describe-security-groups --group-ids sg-xxxxxxxxx

# Test connectivity from Lambda VPC
aws lambda invoke \
    --function-name kobo-pipeline-processor-prod \
    --payload '{"test": "connectivity"}' \
    response.json
```

#### 3. API Gateway Issues

**Error**: "Missing Authentication Token"
**Solution**:
```bash
# Check API key configuration
aws apigateway get-api-keys

# Test with correct headers
curl -H "x-api-key: your-api-key" \
     -H "Content-Type: application/json" \
     -d '[]' \
     https://your-api-id.execute-api.us-east-1.amazonaws.com/prod/webhook
```

### Debugging Tools

```bash
# View Lambda logs
aws logs tail /aws/lambda/kobo-pipeline-processor-prod --follow

# Check CloudFormation events
aws cloudformation describe-stack-events --stack-name kobo-pipeline-prod

# Monitor API Gateway logs
aws logs tail /aws/apigateway/kobo-pipeline-api-prod --follow

# Test database connectivity
python scripts/init_database.py --secret-arn $DB_SECRET --region us-east-1 --verify-only
```

---

This deployment guide provides comprehensive instructions for deploying the Kobo Toolkit data pipeline across different environments with proper security, monitoring, and rollback procedures.