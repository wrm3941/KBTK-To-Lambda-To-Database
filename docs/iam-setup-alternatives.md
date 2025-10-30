# IAM Users Setup Guide - Alternative Approaches

## Issue Identified
Your current AWS user `DatmodoFargateSuperset` doesn't have IAM administrative permissions. You're getting `AccessDenied` errors for:
- `iam:CreateUser`
- `iam:AttachUserPolicy` 
- `iam:CreateAccessKey`

## Solution Options

### Option 1: Request IAM Admin Access (Recommended)

**Contact your AWS account administrator** to either:

1. **Grant IAM permissions to your current user**:
   ```bash
   # Admin needs to attach this policy to DatmodoFargateSuperset
   aws iam attach-user-policy \
       --user-name DatmodoFargateSuperset \
       --policy-arn arn:aws:iam::aws:policy/IAMFullAccess
   ```

2. **Or create the users manually**:
   Ask your admin to run these commands:

### Commands for AWS Admin to Run

```bash
# 1. Create IAM users
aws iam create-user --user-name kobo-pipeline-dev --tags Key=Environment,Value=Development Key=Project,Value=KoboPipeline
aws iam create-user --user-name kobo-pipeline-staging --tags Key=Environment,Value=Staging Key=Project,Value=KoboPipeline  
aws iam create-user --user-name kobo-pipeline-prod --tags Key=Environment,Value=Production Key=Project,Value=KoboPipeline

# 2. Attach basic policies
aws iam attach-user-policy --user-name kobo-pipeline-dev --policy-arn arn:aws:iam::aws:policy/PowerUserAccess
aws iam attach-user-policy --user-name kobo-pipeline-staging --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam attach-user-policy --user-name kobo-pipeline-staging --policy-arn arn:aws:iam::aws:policy/AWSLambdaFullAccess
aws iam attach-user-policy --user-name kobo-pipeline-prod --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess

# 3. Create access keys (admin should provide these to you securely)
aws iam create-access-key --user-name kobo-pipeline-dev
aws iam create-access-key --user-name kobo-pipeline-staging
aws iam create-access-key --user-name kobo-pipeline-prod
```

### Option 2: Use AWS Console (Manual Setup)

If you have console access, you can create users through the web interface:

1. **Sign in to AWS Console**: https://console.aws.amazon.com/
2. **Navigate to IAM**: Services → IAM
3. **Create Users**:
   - Click "Users" → "Add users"
   - Username: `kobo-pipeline-dev`
   - Access type: ✅ Programmatic access
   - Permissions: Attach existing policies → `PowerUserAccess`
   - Tags: Environment=Development, Project=KoboPipeline
   - Download credentials CSV file

4. **Repeat for other environments**:
   - `kobo-pipeline-staging` with `ReadOnlyAccess` + `AWSLambdaFullAccess`
   - `kobo-pipeline-prod` with `ReadOnlyAccess`

### Option 3: Work with Current Permissions

Since you can't create new users, let's optimize what you can do with your current setup:

#### Check Current Permissions
```powershell
# Check what your current user can do
aws iam get-user
aws iam list-attached-user-policies --user-name DatmodoFargateSuperset
aws iam list-user-policies --user-name DatmodoFargateSuperset

# Check if you can assume roles
aws sts get-caller-identity
aws iam list-roles --query "Roles[?contains(RoleName, 'kobo') || contains(RoleName, 'pipeline')]"
```

#### Use Environment Variables for Different Configurations
```powershell
# Development environment variables
$env:AWS_PROFILE = "default"
$env:AWS_DEFAULT_REGION = "us-west-2"
$env:ENVIRONMENT = "development"

# Test access
aws s3 ls
aws lambda list-functions

# Staging environment variables  
$env:AWS_DEFAULT_REGION = "us-east-1"
$env:ENVIRONMENT = "staging"

# Production environment variables
$env:AWS_DEFAULT_REGION = "us-east-1" 
$env:ENVIRONMENT = "production"
```

### Option 4: Use AWS Organizations (Enterprise)

If your company uses AWS Organizations, you might have access to separate AWS accounts:

1. **Development Account**: 123456789012
2. **Staging Account**: 234567890123
3. **Production Account**: 345678901234

Each account would use cross-account roles for access.

## What You Can Do Right Now

### 1. Use Your Current Credentials with Environment Naming

```powershell
# Create environment-specific naming convention
$env:KOBO_ENVIRONMENT = "dev"  # or "staging" or "prod"

# Use environment in resource names
aws s3 mb s3://kobo-pipeline-$env:KOBO_ENVIRONMENT
aws lambda create-function --function-name kobo-pipeline-$env:KOBO_ENVIRONMENT --runtime python3.9
```

### 2. Set Up Multiple AWS CLI Profiles with Same Credentials

```powershell
# Configure profiles with different regions for environment separation
aws configure set aws_access_key_id AKIAZQ3DPTRMHWWCVPBT --profile development
aws configure set aws_secret_access_key [YOUR_SECRET_KEY] --profile development
aws configure set region us-west-2 --profile development
aws configure set output json --profile development

aws configure set aws_access_key_id AKIAZQ3DPTRMHWWCVPBT --profile staging
aws configure set aws_secret_access_key [YOUR_SECRET_KEY] --profile staging
aws configure set region us-east-1 --profile staging
aws configure set output json --profile staging

aws configure set aws_access_key_id AKIAZQ3DPTRMHWWCVPBT --profile production
aws configure set aws_secret_access_key [YOUR_SECRET_KEY] --profile production
aws configure set region us-east-1 --profile production
aws configure set output json --profile production
```

### 3. Use Resource Naming Conventions

```powershell
# Development resources
aws s3 mb s3://kobo-pipeline-dev-654654282840 --profile development
aws rds create-db-instance --db-instance-identifier kobo-pipeline-dev --profile development

# Staging resources
aws s3 mb s3://kobo-pipeline-staging-654654282840 --profile staging
aws rds create-db-instance --db-instance-identifier kobo-pipeline-staging --profile staging

# Production resources  
aws s3 mb s3://kobo-pipeline-prod-654654282840 --profile production
aws rds create-db-instance --db-instance-identifier kobo-pipeline-prod --profile production
```

## Recommended Next Steps

### Immediate Actions:
1. **Contact your AWS administrator** to request IAM permissions or user creation
2. **Set up environment-specific profiles** with different regions
3. **Use resource naming conventions** to separate environments
4. **Continue with your current setup** using environment variables

### Long-term Actions:
1. **Implement separate IAM users** once admin support is available
2. **Set up proper IAM policies** with least privilege access
3. **Enable MFA** for production access
4. **Implement access key rotation** schedule

## Sample Request for AWS Administrator

**Email Template:**
```
Subject: IAM Permissions Request for Kobo Pipeline Project

Hi [Admin Name],

I'm working on the Kobo Toolkit data pipeline project and need to set up separate IAM users for Development, Staging, and Production environments.

Current Account: 654654282840
Current User: DatmodoFargateSuperset

Could you please either:
1. Grant IAM administrative permissions to my current user, OR
2. Create the following IAM users for me:
   - kobo-pipeline-dev (with PowerUserAccess)
   - kobo-pipeline-staging (with ReadOnlyAccess + AWSLambdaFullAccess)  
   - kobo-pipeline-prod (with ReadOnlyAccess)

I'll need programmatic access keys for each user to configure AWS CLI profiles.

This will allow proper environment separation and security for our data pipeline deployment.

Thanks!
```

## Current Status Summary

✅ **What's Working:**
- AWS CLI configured and working
- Can access AWS services with current user
- Can use environment-specific regions and naming

❌ **What's Blocked:**
- Creating new IAM users (needs admin permissions)
- Creating access keys for separate users
- Implementing proper least-privilege access

🔄 **Workaround Available:**
- Use current credentials with environment naming conventions
- Set up profiles with different regions
- Implement resource-level environment separation

Your next step should be contacting your AWS administrator to resolve the IAM permissions issue.