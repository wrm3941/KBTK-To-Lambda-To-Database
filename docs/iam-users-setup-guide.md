# IAM Users Setup Guide for Kobo Pipeline Environments

## Overview

This guide will help you create separate IAM users for Development, Staging, and Production environments with appropriate permissions for the Kobo Toolkit data pipeline.

## Current Account Information
- **Account ID**: 654654282840
- **Current User**: DatmodoFargateSuperset
- **Region**: us-east-2

## Security Best Practices

### 1. **Separate Users for Each Environment**
- **kobo-pipeline-dev** - Development environment
- **kobo-pipeline-staging** - Staging environment  
- **kobo-pipeline-prod** - Production environment

### 2. **Principle of Least Privilege**
- Development: Full access to dev resources only
- Staging: Limited access to staging resources
- Production: Minimal required permissions

### 3. **Access Key Rotation**
- Regular rotation schedule
- Monitoring for unused keys
- Secure storage of credentials

## Step-by-Step Setup

### Prerequisites

1. **Check Current Permissions**
```powershell
# Verify you have IAM admin permissions
aws iam get-user
aws iam list-attached-user-policies --user-name DatmodoFargateSuperset
```

2. **Verify Account Access**
```powershell
aws sts get-caller-identity
```

### Step 1: Create IAM Policies

#### A. Development Environment Policy
```powershell
# Create development policy JSON file
$devPolicy = @'
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "S3DevelopmentAccess",
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:PutObject",
                "s3:DeleteObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::kobo-pipeline-dev",
                "arn:aws:s3:::kobo-pipeline-dev/*"
            ]
        },
        {
            "Sid": "RDSDevelopmentAccess",
            "Effect": "Allow",
            "Action": [
                "rds:DescribeDBInstances",
                "rds:DescribeDBClusters",
                "rds:CreateDBSnapshot",
                "rds:DescribeDBSnapshots"
            ],
            "Resource": [
                "arn:aws:rds:*:654654282840:db:kobo-pipeline-dev*",
                "arn:aws:rds:*:654654282840:snapshot:kobo-pipeline-dev*"
            ]
        },
        {
            "Sid": "LambdaDevelopmentAccess",
            "Effect": "Allow",
            "Action": [
                "lambda:GetFunction",
                "lambda:UpdateFunctionCode",
                "lambda:UpdateFunctionConfiguration",
                "lambda:InvokeFunction",
                "lambda:GetLayerVersion",
                "lambda:PublishLayerVersion"
            ],
            "Resource": [
                "arn:aws:lambda:*:654654282840:function:kobo-pipeline-dev*",
                "arn:aws:lambda:*:654654282840:layer:kobo-pipeline-dev*"
            ]
        },
        {
            "Sid": "CloudWatchDevelopmentAccess",
            "Effect": "Allow",
            "Action": [
                "logs:CreateLogGroup",
                "logs:CreateLogStream",
                "logs:PutLogEvents",
                "logs:DescribeLogGroups",
                "logs:DescribeLogStreams",
                "cloudwatch:GetMetricData",
                "cloudwatch:GetMetricStatistics"
            ],
            "Resource": [
                "arn:aws:logs:*:654654282840:log-group:/aws/lambda/kobo-pipeline-dev*",
                "arn:aws:cloudwatch:*:654654282840:metric/*"
            ]
        },
        {
            "Sid": "SecretsManagerDevelopmentAccess",
            "Effect": "Allow",
            "Action": [
                "secretsmanager:GetSecretValue",
                "secretsmanager:DescribeSecret"
            ],
            "Resource": [
                "arn:aws:secretsmanager:*:654654282840:secret:kobo-pipeline-dev*"
            ]
        }
    ]
}
'@

$devPolicy | Out-File -FilePath "iam-policy-development.json" -Encoding UTF8
```

#### B. Staging Environment Policy
```powershell
# Create staging policy JSON file
$stagingPolicy = @'
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "S3StagingAccess",
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:PutObject",
                "s3:DeleteObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::kobo-pipeline-staging",
                "arn:aws:s3:::kobo-pipeline-staging/*"
            ]
        },
        {
            "Sid": "RDSStagingAccess",
            "Effect": "Allow",
            "Action": [
                "rds:DescribeDBInstances",
                "rds:DescribeDBClusters",
                "rds:CreateDBSnapshot",
                "rds:DescribeDBSnapshots"
            ],
            "Resource": [
                "arn:aws:rds:*:654654282840:db:kobo-pipeline-staging*",
                "arn:aws:rds:*:654654282840:snapshot:kobo-pipeline-staging*"
            ]
        },
        {
            "Sid": "LambdaStagingAccess",
            "Effect": "Allow",
            "Action": [
                "lambda:GetFunction",
                "lambda:UpdateFunctionCode",
                "lambda:UpdateFunctionConfiguration",
                "lambda:InvokeFunction"
            ],
            "Resource": [
                "arn:aws:lambda:*:654654282840:function:kobo-pipeline-staging*",
                "arn:aws:lambda:*:654654282840:layer:kobo-pipeline-staging*"
            ]
        },
        {
            "Sid": "CloudWatchStagingAccess",
            "Effect": "Allow",
            "Action": [
                "logs:DescribeLogGroups",
                "logs:DescribeLogStreams",
                "logs:FilterLogEvents",
                "cloudwatch:GetMetricData"
            ],
            "Resource": [
                "arn:aws:logs:*:654654282840:log-group:/aws/lambda/kobo-pipeline-staging*",
                "arn:aws:cloudwatch:*:654654282840:metric/*"
            ]
        },
        {
            "Sid": "SecretsManagerStagingAccess",
            "Effect": "Allow",
            "Action": [
                "secretsmanager:GetSecretValue",
                "secretsmanager:DescribeSecret"
            ],
            "Resource": [
                "arn:aws:secretsmanager:*:654654282840:secret:kobo-pipeline-staging*"
            ]
        }
    ]
}
'@

$stagingPolicy | Out-File -FilePath "iam-policy-staging.json" -Encoding UTF8
```

#### C. Production Environment Policy (Most Restrictive)
```powershell
# Create production policy JSON file
$productionPolicy = @'
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "S3ProductionReadOnly",
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::kobo-pipeline-prod",
                "arn:aws:s3:::kobo-pipeline-prod/*"
            ]
        },
        {
            "Sid": "S3ProductionWriteWithCondition",
            "Effect": "Allow",
            "Action": [
                "s3:PutObject"
            ],
            "Resource": [
                "arn:aws:s3:::kobo-pipeline-prod/data/*",
                "arn:aws:s3:::kobo-pipeline-prod/logs/*"
            ],
            "Condition": {
                "StringLike": {
                    "s3:x-amz-server-side-encryption": "AES256"
                }
            }
        },
        {
            "Sid": "RDSProductionReadOnly",
            "Effect": "Allow",
            "Action": [
                "rds:DescribeDBInstances",
                "rds:DescribeDBClusters"
            ],
            "Resource": [
                "arn:aws:rds:*:654654282840:db:kobo-pipeline-prod*"
            ]
        },
        {
            "Sid": "LambdaProductionLimited",
            "Effect": "Allow",
            "Action": [
                "lambda:GetFunction",
                "lambda:InvokeFunction"
            ],
            "Resource": [
                "arn:aws:lambda:*:654654282840:function:kobo-pipeline-prod*"
            ]
        },
        {
            "Sid": "CloudWatchProductionMonitoring",
            "Effect": "Allow",
            "Action": [
                "logs:DescribeLogGroups",
                "logs:DescribeLogStreams",
                "logs:FilterLogEvents",
                "cloudwatch:GetMetricData"
            ],
            "Resource": [
                "arn:aws:logs:*:654654282840:log-group:/aws/lambda/kobo-pipeline-prod*",
                "arn:aws:cloudwatch:*:654654282840:metric/*"
            ]
        },
        {
            "Sid": "SecretsManagerProductionAccess",
            "Effect": "Allow",
            "Action": [
                "secretsmanager:GetSecretValue"
            ],
            "Resource": [
                "arn:aws:secretsmanager:*:654654282840:secret:kobo-pipeline-prod*"
            ]
        }
    ]
}
'@

$productionPolicy | Out-File -FilePath "iam-policy-production.json" -Encoding UTF8
```

### Step 2: Create IAM Policies in AWS

```powershell
# Create development policy
aws iam create-policy `
    --policy-name KoboPipelineDevelopmentPolicy `
    --policy-document file://iam-policy-development.json `
    --description "Policy for Kobo Pipeline Development Environment"

# Create staging policy
aws iam create-policy `
    --policy-name KoboPipelineStagingPolicy `
    --policy-document file://iam-policy-staging.json `
    --description "Policy for Kobo Pipeline Staging Environment"

# Create production policy
aws iam create-policy `
    --policy-name KoboPipelineProductionPolicy `
    --policy-document file://iam-policy-production.json `
    --description "Policy for Kobo Pipeline Production Environment"
```

### Step 3: Create IAM Users

```powershell
# Create development user
aws iam create-user `
    --user-name kobo-pipeline-dev `
    --tags Key=Environment,Value=Development Key=Project,Value=KoboPipeline

# Create staging user
aws iam create-user `
    --user-name kobo-pipeline-staging `
    --tags Key=Environment,Value=Staging Key=Project,Value=KoboPipeline

# Create production user
aws iam create-user `
    --user-name kobo-pipeline-prod `
    --tags Key=Environment,Value=Production Key=Project,Value=KoboPipeline
```

### Step 4: Attach Policies to Users

```powershell
# Attach development policy
aws iam attach-user-policy `
    --user-name kobo-pipeline-dev `
    --policy-arn "arn:aws:iam::654654282840:policy/KoboPipelineDevelopmentPolicy"

# Attach staging policy
aws iam attach-user-policy `
    --user-name kobo-pipeline-staging `
    --policy-arn "arn:aws:iam::654654282840:policy/KoboPipelineStagingPolicy"

# Attach production policy
aws iam attach-user-policy `
    --user-name kobo-pipeline-prod `
    --policy-arn "arn:aws:iam::654654282840:policy/KoboPipelineProductionPolicy"
```

### Step 5: Create Access Keys

```powershell
# Create access key for development user
$devKeys = aws iam create-access-key --user-name kobo-pipeline-dev --output json | ConvertFrom-Json
Write-Host "Development Access Key ID: $($devKeys.AccessKey.AccessKeyId)"
Write-Host "Development Secret Access Key: $($devKeys.AccessKey.SecretAccessKey)"

# Create access key for staging user
$stagingKeys = aws iam create-access-key --user-name kobo-pipeline-staging --output json | ConvertFrom-Json
Write-Host "Staging Access Key ID: $($stagingKeys.AccessKey.AccessKeyId)"
Write-Host "Staging Secret Access Key: $($stagingKeys.AccessKey.SecretAccessKey)"

# Create access key for production user
$prodKeys = aws iam create-access-key --user-name kobo-pipeline-prod --output json | ConvertFrom-Json
Write-Host "Production Access Key ID: $($prodKeys.AccessKey.AccessKeyId)"
Write-Host "Production Secret Access Key: $($prodKeys.AccessKey.SecretAccessKey)"
```

### Step 6: Update AWS CLI Profiles

```powershell
# Update development profile
aws configure set aws_access_key_id $devKeys.AccessKey.AccessKeyId --profile development
aws configure set aws_secret_access_key $devKeys.AccessKey.SecretAccessKey --profile development
aws configure set region us-west-2 --profile development
aws configure set output json --profile development

# Update staging profile
aws configure set aws_access_key_id $stagingKeys.AccessKey.AccessKeyId --profile staging
aws configure set aws_secret_access_key $stagingKeys.AccessKey.SecretAccessKey --profile staging
aws configure set region us-east-1 --profile staging
aws configure set output json --profile staging

# Update production profile
aws configure set aws_access_key_id $prodKeys.AccessKey.AccessKeyId --profile production
aws configure set aws_secret_access_key $prodKeys.AccessKey.SecretAccessKey --profile production
aws configure set region us-east-1 --profile production
aws configure set output json --profile production
```

## Testing the Setup

### Verify User Creation
```powershell
# List all users
aws iam list-users --query "Users[?contains(UserName, 'kobo-pipeline')]"

# Check user details
aws iam get-user --user-name kobo-pipeline-dev
aws iam get-user --user-name kobo-pipeline-staging
aws iam get-user --user-name kobo-pipeline-prod
```

### Test Profile Access
```powershell
# Test development profile
aws sts get-caller-identity --profile development

# Test staging profile
aws sts get-caller-identity --profile staging

# Test production profile
aws sts get-caller-identity --profile production
```

### Verify Permissions
```powershell
# Test S3 access (should work for development, limited for production)
aws s3 ls --profile development
aws s3 ls --profile staging
aws s3 ls --profile production

# Test Lambda access
aws lambda list-functions --profile development
aws lambda list-functions --profile staging
aws lambda list-functions --profile production
```

## Security Enhancements

### 1. Enable MFA for Production User
```powershell
# Create virtual MFA device
aws iam create-virtual-mfa-device `
    --virtual-mfa-device-name kobo-pipeline-prod-mfa `
    --outfile qr-code.png `
    --bootstrap-method QRCodePNG

# Enable MFA (after setting up in authenticator app)
aws iam enable-mfa-device `
    --user-name kobo-pipeline-prod `
    --serial-number "arn:aws:iam::654654282840:mfa/kobo-pipeline-prod-mfa" `
    --authentication-code1 123456 `
    --authentication-code2 789012
```

### 2. Set Password Policy
```powershell
aws iam update-account-password-policy `
    --minimum-password-length 12 `
    --require-symbols `
    --require-numbers `
    --require-uppercase-characters `
    --require-lowercase-characters `
    --allow-users-to-change-password `
    --max-password-age 90 `
    --password-reuse-prevention 12
```

### 3. Enable CloudTrail for Audit
```powershell
# Create CloudTrail for IAM monitoring
aws cloudtrail create-trail `
    --name kobo-pipeline-iam-audit `
    --s3-bucket-name kobo-pipeline-audit-logs
```

## Maintenance Tasks

### Regular Access Key Rotation
```powershell
# Create new access key
aws iam create-access-key --user-name kobo-pipeline-dev

# Update AWS CLI profile with new key
aws configure set aws_access_key_id NEW_ACCESS_KEY --profile development
aws configure set aws_secret_access_key NEW_SECRET_KEY --profile development

# Delete old access key
aws iam delete-access-key --user-name kobo-pipeline-dev --access-key-id OLD_ACCESS_KEY
```

### Monitor Access Key Usage
```powershell
# Check last used information
aws iam get-access-key-last-used --access-key-id AKIAIOSFODNN7EXAMPLE

# List access keys for user
aws iam list-access-keys --user-name kobo-pipeline-dev
```

## Final Configuration Summary

After completing this setup, you'll have:

| Environment | User | Policy | Region | Access Level |
|-------------|------|--------|---------|--------------|
| **Development** | kobo-pipeline-dev | Full dev resources | us-west-2 | Full access to dev resources |
| **Staging** | kobo-pipeline-staging | Limited staging access | us-east-1 | Read/write staging resources |
| **Production** | kobo-pipeline-prod | Minimal production access | us-east-1 | Limited production access |

Each user will have:
- ✅ Dedicated access keys
- ✅ Environment-specific permissions
- ✅ Appropriate resource restrictions
- ✅ Audit logging enabled

## Troubleshooting

### Common Issues

1. **Permission Denied Errors**
```powershell
# Check user permissions
aws iam list-attached-user-policies --user-name kobo-pipeline-dev

# Simulate policy
aws iam simulate-principal-policy `
    --policy-source-arn "arn:aws:iam::654654282840:user/kobo-pipeline-dev" `
    --action-names "s3:ListBucket" `
    --resource-arns "arn:aws:s3:::kobo-pipeline-dev"
```

2. **Profile Configuration Issues**
```powershell
# Check profile configuration
aws configure list --profile development

# Reset profile
aws configure --profile development
```

3. **Access Key Issues**
```powershell
# Check access key status
aws iam list-access-keys --user-name kobo-pipeline-dev

# Check if access key is active
aws iam get-access-key-last-used --access-key-id AKIAIOSFODNN7EXAMPLE
```

This setup provides a secure, scalable IAM structure for your Kobo Pipeline project with proper separation of environments and least-privilege access principles.