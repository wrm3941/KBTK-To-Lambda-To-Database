# Your AWS Credentials Configuration Summary

## Current Setup Status ✅

You now have AWS CLI configured with multiple environment profiles!

### **Your Configured Profiles:**
- `default` - Your original configuration
- `development` - Development environment
- `staging` - Staging environment  
- `production` - Production environment

### **Account Information:**
- **Account ID**: 654654282840
- **User**: DatmodoFargateSuperset
- **Current Access Key**: AKIAZQ3DPTRMHWWCVPBT (ending in VPBT)

## How to Find Your Current Configuration

### 1. **View All Profiles**
```powershell
aws configure list-profiles
```
**Output:**
```
default
development
staging
production
```

### 2. **Check Specific Profile Details**
```powershell
# Development environment
aws configure list --profile development

# Staging environment  
aws configure list --profile staging

# Production environment
aws configure list --profile production
```

### 3. **View Configuration Files Directly**

#### Config File Location: `C:\Users\wmorris2\.aws\config`
```ini
[default]
region = us-east-2

[profile development]
region = us-east-2
output = json

[profile staging]
region = us-east-2
output = json

[profile production]
region = us-east-2
```

#### Credentials File Location: `C:\Users\wmorris2\.aws\credentials`
```ini
[default]
aws_access_key_id = AKIAZQ3DPTRMHWWCVPBT
aws_secret_access_key = [HIDDEN_FOR_SECURITY]

[development]
aws_access_key_id = AKIAZQ3DPTRMHWWCVPBT
aws_secret_access_key = [HIDDEN_FOR_SECURITY]

[staging]
aws_access_key_id = AKIAZQ3DPTRMHWWCVPBT
aws_secret_access_key = [HIDDEN_FOR_SECURITY]

[production]
aws_access_key_id = AKIAZQ3DPTRMHWWCVPBT
aws_secret_access_key = [HIDDEN_FOR_SECURITY]
```

## Current Configuration Values

| Environment | Access Key ID | Secret Access Key | Region | Output Format |
|-------------|---------------|-------------------|---------|---------------|
| **default** | AKIAZQ3DPTRMHWWCVPBT | [Configured] | us-east-2 | json |
| **development** | AKIAZQ3DPTRMHWWCVPBT | [Configured] | us-east-2 | json |
| **staging** | AKIAZQ3DPTRMHWWCVPBT | [Configured] | us-east-2 | json |
| **production** | AKIAZQ3DPTRMHWWCVPBT | [Configured] | us-east-2 | json |

## ⚠️ Important Security Recommendation

**You're currently using the same access key for all environments!**

### **Best Practice: Use Different Credentials for Each Environment**

1. **Create separate IAM users** for each environment:
   ```powershell
   # Create development user
   aws iam create-user --user-name kobo-pipeline-dev
   aws iam create-access-key --user-name kobo-pipeline-dev
   
   # Create staging user
   aws iam create-user --user-name kobo-pipeline-staging  
   aws iam create-access-key --user-name kobo-pipeline-staging
   
   # Create production user
   aws iam create-user --user-name kobo-pipeline-prod
   aws iam create-access-key --user-name kobo-pipeline-prod
   ```

2. **Update each profile** with environment-specific credentials:
   ```powershell
   aws configure set aws_access_key_id NEW_DEV_KEY --profile development
   aws configure set aws_secret_access_key NEW_DEV_SECRET --profile development
   
   aws configure set aws_access_key_id NEW_STAGING_KEY --profile staging
   aws configure set aws_secret_access_key NEW_STAGING_SECRET --profile staging
   
   aws configure set aws_access_key_id NEW_PROD_KEY --profile production
   aws configure set aws_secret_access_key NEW_PROD_SECRET --profile production
   ```

## How to Use Your Profiles

### **Command Examples:**
```powershell
# Use development profile
aws s3 ls --profile development
aws rds describe-db-instances --profile development

# Use staging profile
aws lambda list-functions --profile staging
aws cloudformation list-stacks --profile staging

# Use production profile
aws s3 ls --profile production
aws rds describe-db-instances --profile production
```

### **Set Default Profile for Session:**
```powershell
# Set environment variable to use development by default
$env:AWS_PROFILE = "development"
aws s3 ls  # Will use development profile

# Switch to production
$env:AWS_PROFILE = "production"
aws s3 ls  # Will use production profile
```

## Recommended Environment-Specific Settings

### **Update Regions for Better Practice:**
```powershell
# Development - Use cheaper region
aws configure set region us-west-2 --profile development

# Staging - Use same as production for testing
aws configure set region us-east-1 --profile staging

# Production - Use primary region
aws configure set region us-east-1 --profile production
```

### **Set Output Formats:**
```powershell
# All environments use JSON for consistency
aws configure set output json --profile development
aws configure set output json --profile staging  
aws configure set output json --profile production
```

## For Your Kobo Pipeline Project

### **Profile Usage by Environment:**

```powershell
# Deploy to development
py scripts/create_deployment_package.py
aws lambda update-function-code --function-name kobo-pipeline-dev --zip-file fileb://kobo-pipeline-deployment.zip --profile development

# Deploy to staging
aws lambda update-function-code --function-name kobo-pipeline-staging --zip-file fileb://kobo-pipeline-deployment.zip --profile staging

# Deploy to production
aws lambda update-function-code --function-name kobo-pipeline-prod --zip-file fileb://kobo-pipeline-deployment.zip --profile production
```

### **Database Operations by Environment:**
```powershell
# Development database
aws rds describe-db-instances --db-instance-identifier kobo-pipeline-dev --profile development

# Staging database  
aws rds describe-db-instances --db-instance-identifier kobo-pipeline-staging --profile staging

# Production database
aws rds describe-db-instances --db-instance-identifier kobo-pipeline-prod --profile production
```

## Quick Commands Reference

### **Check Current Setup:**
```powershell
# List all profiles
aws configure list-profiles

# Check specific profile
aws configure list --profile [PROFILE_NAME]

# Test profile access
aws sts get-caller-identity --profile [PROFILE_NAME]
```

### **Modify Profile Settings:**
```powershell
# Interactive configuration
aws configure --profile [PROFILE_NAME]

# Set specific values
aws configure set aws_access_key_id [KEY] --profile [PROFILE_NAME]
aws configure set aws_secret_access_key [SECRET] --profile [PROFILE_NAME]
aws configure set region [REGION] --profile [PROFILE_NAME]
aws configure set output [FORMAT] --profile [PROFILE_NAME]
```

### **View Configuration Files:**
```powershell
# View config file
type $env:USERPROFILE\.aws\config

# View credentials file
type $env:USERPROFILE\.aws\credentials
```

## Next Steps

1. ✅ **Profiles Configured** - You have all environments set up
2. 🔄 **Create Separate IAM Users** - For better security
3. 🔧 **Update Regions** - Optimize for each environment
4. 🧪 **Test Each Profile** - Verify access works
5. 📝 **Document Access** - Share with team members

Your AWS CLI is now properly configured for multi-environment development! 🎉