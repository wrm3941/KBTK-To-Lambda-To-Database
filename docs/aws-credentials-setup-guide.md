# AWS Credentials Setup Guide for Multiple Environments

## Current Status
- **Account ID**: 654654282840
- **Current User**: DatmodoFargateSuperset
- **Default Region**: us-east-2

## Setting Up Multiple Environment Profiles

### 1. Configure Development Environment
```powershell
aws configure --profile development
```
**When prompted, enter:**
- AWS Access Key ID: `[Your development access key]`
- AWS Secret Access Key: `[Your development secret key]`
- Default region name: `us-west-2` (recommended for dev)
- Default output format: `json`

### 2. Configure Staging Environment
```powershell
aws configure --profile staging
```
**When prompted, enter:**
- AWS Access Key ID: `[Your staging access key]`
- AWS Secret Access Key: `[Your staging secret key]`
- Default region name: `us-east-1` (recommended for staging)
- Default output format: `json`

### 3. Configure Production Environment
```powershell
aws configure --profile production
```
**When prompted, enter:**
- AWS Access Key ID: `[Your production access key]`
- AWS Secret Access Key: `[Your production secret key]`
- Default region name: `us-east-1` (recommended for production)
- Default output format: `json`

## How to Get Access Keys for Each Environment

### Method 1: AWS IAM Console
1. **Login to AWS Console**: https://console.aws.amazon.com/
2. **Navigate to IAM**: Services → Identity and Access Management (IAM)
3. **Create Users for Each Environment**:

#### For Development:
```
Username: kobo-pipeline-dev
Policies: 
- AmazonS3FullAccess
- AmazonRDSFullAccess 
- AWSLambdaFullAccess
- CloudWatchFullAccess
```

#### For Staging:
```
Username: kobo-pipeline-staging
Policies:
- AmazonS3FullAccess
- AmazonRDSFullAccess
- AWSLambdaFullAccess
- CloudWatchFullAccess
```

#### For Production:
```
Username: kobo-pipeline-prod
Policies:
- Custom policy with least privilege
- Specific resource ARNs only
```

### Method 2: AWS CLI (Create New Users)
```powershell
# Create development user
aws iam create-user --user-name kobo-pipeline-dev
aws iam attach-user-policy --user-name kobo-pipeline-dev --policy-arn arn:aws:iam::aws:policy/PowerUserAccess
aws iam create-access-key --user-name kobo-pipeline-dev

# Create staging user  
aws iam create-user --user-name kobo-pipeline-staging
aws iam attach-user-policy --user-name kobo-pipeline-staging --policy-arn arn:aws:iam::aws:policy/PowerUserAccess
aws iam create-access-key --user-name kobo-pipeline-staging

# Create production user (with custom policy)
aws iam create-user --user-name kobo-pipeline-prod
# Attach custom policy here
aws iam create-access-key --user-name kobo-pipeline-prod
```

## Recommended Configuration Structure

After setup, your files should look like this:

### ~/.aws/config
```ini
[default]
region = us-east-2
output = json

[profile development]
region = us-west-2
output = json

[profile staging] 
region = us-east-1
output = json

[profile production]
region = us-east-1
output = json
```

### ~/.aws/credentials
```ini
[default]
aws_access_key_id = AKIAZQ3DPTRMHWWCVPBT
aws_secret_access_key = [current_secret_key]

[development]
aws_access_key_id = AKIA[DEV_ACCESS_KEY]
aws_secret_access_key = [DEV_SECRET_KEY]

[staging]
aws_access_key_id = AKIA[STAGING_ACCESS_KEY] 
aws_secret_access_key = [STAGING_SECRET_KEY]

[production]
aws_access_key_id = AKIA[PROD_ACCESS_KEY]
aws_secret_access_key = [PROD_SECRET_KEY]
```

## Using Different Profiles

### Check Profile Configuration
```powershell
# List all profiles
aws configure list-profiles

# Check specific profile settings
aws configure list --profile development
aws configure list --profile staging
aws configure list --profile production
```

### Using Profiles in Commands
```powershell
# Development environment
aws s3 ls --profile development
aws rds describe-db-instances --profile development

# Staging environment  
aws s3 ls --profile staging
aws lambda list-functions --profile staging

# Production environment
aws s3 ls --profile production
aws rds describe-db-instances --profile production
```

### Set Default Profile for Session
```powershell
# Set environment variable for current session
$env:AWS_PROFILE = "development"
aws s3 ls  # Will use development profile

$env:AWS_PROFILE = "production" 
aws s3 ls  # Will use production profile
```

## Security Best Practices

### 1. Separate AWS Accounts (Recommended)
- **Development Account**: 123456789012
- **Staging Account**: 234567890123  
- **Production Account**: 345678901234

### 2. IAM Roles vs Access Keys
```powershell
# Use roles when possible (for EC2, Lambda, etc.)
aws sts assume-role --role-arn arn:aws:iam::ACCOUNT:role/KoboPipelineRole --role-session-name kobo-session
```

### 3. Rotate Access Keys Regularly
```powershell
# Create new access key
aws iam create-access-key --user-name kobo-pipeline-prod

# Update configuration with new key
aws configure set aws_access_key_id NEW_ACCESS_KEY --profile production
aws configure set aws_secret_access_key NEW_SECRET_KEY --profile production

# Delete old access key
aws iam delete-access-key --user-name kobo-pipeline-prod --access-key-id OLD_ACCESS_KEY
```

### 4. Use MFA for Production
```powershell
# Configure MFA device
aws iam create-virtual-mfa-device --virtual-mfa-device-name kobo-prod-mfa --path /

# Enable MFA for user
aws iam enable-mfa-device --user-name kobo-pipeline-prod --serial-number arn:aws:iam::ACCOUNT:mfa/kobo-prod-mfa --authentication-code1 123456 --authentication-code2 789012
```

## Environment-Specific Settings

### Development
- **Region**: us-west-2 (cheaper for testing)
- **Instance Types**: t3.micro, t3.small
- **Storage**: gp2, minimal sizes
- **Monitoring**: Basic CloudWatch

### Staging  
- **Region**: us-east-1 (production-like)
- **Instance Types**: Match production but smaller
- **Storage**: gp3, moderate sizes
- **Monitoring**: Enhanced monitoring

### Production
- **Region**: us-east-1 (primary) + us-west-2 (DR)
- **Instance Types**: Optimized for workload
- **Storage**: gp3 with provisioned IOPS
- **Monitoring**: Full monitoring + alerting

## Troubleshooting

### Check Current Identity
```powershell
aws sts get-caller-identity --profile development
aws sts get-caller-identity --profile staging  
aws sts get-caller-identity --profile production
```

### Verify Permissions
```powershell
# Test S3 access
aws s3 ls --profile production

# Test RDS access
aws rds describe-db-instances --profile production

# Test Lambda access
aws lambda list-functions --profile production
```

### Reset Profile Configuration
```powershell
# Remove profile
aws configure --profile development
# Enter new values or leave blank to unset

# Or manually edit files
notepad $env:USERPROFILE\.aws\config
notepad $env:USERPROFILE\.aws\credentials
```