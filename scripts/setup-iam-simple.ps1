# Simple IAM Users Setup for Kobo Pipeline
# Run this script to create IAM users for Development, Staging, and Production

Write-Host "Setting up IAM Users for Kobo Pipeline" -ForegroundColor Green
Write-Host "Account ID: 654654282840" -ForegroundColor Cyan

# Test current AWS access
Write-Host "`nStep 1: Testing AWS access..." -ForegroundColor Yellow
try {
    $identity = aws sts get-caller-identity --output json | ConvertFrom-Json
    Write-Host "Current user: $($identity.Arn)" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Cannot access AWS. Please configure AWS CLI first." -ForegroundColor Red
    exit 1
}

# Create IAM users
Write-Host "`nStep 2: Creating IAM users..." -ForegroundColor Yellow

# Development user
Write-Host "Creating kobo-pipeline-dev..." -ForegroundColor Cyan
aws iam create-user --user-name kobo-pipeline-dev --tags Key=Environment,Value=Development Key=Project,Value=KoboPipeline

# Staging user  
Write-Host "Creating kobo-pipeline-staging..." -ForegroundColor Cyan
aws iam create-user --user-name kobo-pipeline-staging --tags Key=Environment,Value=Staging Key=Project,Value=KoboPipeline

# Production user
Write-Host "Creating kobo-pipeline-prod..." -ForegroundColor Cyan
aws iam create-user --user-name kobo-pipeline-prod --tags Key=Environment,Value=Production Key=Project,Value=KoboPipeline

# Attach policies
Write-Host "`nStep 3: Attaching policies..." -ForegroundColor Yellow

# Development - PowerUser access
aws iam attach-user-policy --user-name kobo-pipeline-dev --policy-arn arn:aws:iam::aws:policy/PowerUserAccess
Write-Host "Attached PowerUserAccess to kobo-pipeline-dev" -ForegroundColor Green

# Staging - ReadOnly + Lambda
aws iam attach-user-policy --user-name kobo-pipeline-staging --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam attach-user-policy --user-name kobo-pipeline-staging --policy-arn arn:aws:iam::aws:policy/AWSLambdaFullAccess
Write-Host "Attached policies to kobo-pipeline-staging" -ForegroundColor Green

# Production - ReadOnly only
aws iam attach-user-policy --user-name kobo-pipeline-prod --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
Write-Host "Attached ReadOnlyAccess to kobo-pipeline-prod" -ForegroundColor Green

# Create access keys and update profiles
Write-Host "`nStep 4: Creating access keys..." -ForegroundColor Yellow

# Development
Write-Host "Creating development access key..." -ForegroundColor Cyan
$devKeys = aws iam create-access-key --user-name kobo-pipeline-dev --output json | ConvertFrom-Json
Write-Host "Development Access Key ID: $($devKeys.AccessKey.AccessKeyId)" -ForegroundColor White

# Update development profile
aws configure set aws_access_key_id $devKeys.AccessKey.AccessKeyId --profile development
aws configure set aws_secret_access_key $devKeys.AccessKey.SecretAccessKey --profile development
aws configure set region us-west-2 --profile development
aws configure set output json --profile development
Write-Host "Updated development profile" -ForegroundColor Green

# Staging
Write-Host "Creating staging access key..." -ForegroundColor Cyan
$stagingKeys = aws iam create-access-key --user-name kobo-pipeline-staging --output json | ConvertFrom-Json
Write-Host "Staging Access Key ID: $($stagingKeys.AccessKey.AccessKeyId)" -ForegroundColor White

# Update staging profile
aws configure set aws_access_key_id $stagingKeys.AccessKey.AccessKeyId --profile staging
aws configure set aws_secret_access_key $stagingKeys.AccessKey.SecretAccessKey --profile staging
aws configure set region us-east-1 --profile staging
aws configure set output json --profile staging
Write-Host "Updated staging profile" -ForegroundColor Green

# Production
Write-Host "Creating production access key..." -ForegroundColor Cyan
$prodKeys = aws iam create-access-key --user-name kobo-pipeline-prod --output json | ConvertFrom-Json
Write-Host "Production Access Key ID: $($prodKeys.AccessKey.AccessKeyId)" -ForegroundColor White

# Update production profile
aws configure set aws_access_key_id $prodKeys.AccessKey.AccessKeyId --profile production
aws configure set aws_secret_access_key $prodKeys.AccessKey.SecretAccessKey --profile production
aws configure set region us-east-1 --profile production
aws configure set output json --profile production
Write-Host "Updated production profile" -ForegroundColor Green

# Test profiles
Write-Host "`nStep 5: Testing profiles..." -ForegroundColor Yellow

Write-Host "Testing development profile..." -ForegroundColor Cyan
aws sts get-caller-identity --profile development

Write-Host "Testing staging profile..." -ForegroundColor Cyan
aws sts get-caller-identity --profile staging

Write-Host "Testing production profile..." -ForegroundColor Cyan
aws sts get-caller-identity --profile production

# Summary
Write-Host "`n========================================" -ForegroundColor Green
Write-Host "IAM SETUP COMPLETED!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green

Write-Host "`nCreated IAM Users:" -ForegroundColor Yellow
Write-Host "- kobo-pipeline-dev (Development)" -ForegroundColor White
Write-Host "- kobo-pipeline-staging (Staging)" -ForegroundColor White  
Write-Host "- kobo-pipeline-prod (Production)" -ForegroundColor White

Write-Host "`nAWS CLI Profiles Updated:" -ForegroundColor Yellow
Write-Host "- development (us-west-2)" -ForegroundColor White
Write-Host "- staging (us-east-1)" -ForegroundColor White
Write-Host "- production (us-east-1)" -ForegroundColor White

Write-Host "`nAccess Keys Created:" -ForegroundColor Yellow
Write-Host "Development: $($devKeys.AccessKey.AccessKeyId)" -ForegroundColor White
Write-Host "Staging: $($stagingKeys.AccessKey.AccessKeyId)" -ForegroundColor White
Write-Host "Production: $($prodKeys.AccessKey.AccessKeyId)" -ForegroundColor White

Write-Host "`nNext Steps:" -ForegroundColor Yellow
Write-Host "1. Test profiles: aws sts get-caller-identity --profile development" -ForegroundColor White
Write-Host "2. Create S3 buckets for each environment" -ForegroundColor White
Write-Host "3. Set up RDS databases with environment naming" -ForegroundColor White
Write-Host "4. Deploy Lambda functions with environment-specific names" -ForegroundColor White

Write-Host "`nSecurity Reminders:" -ForegroundColor Red
Write-Host "- Store access keys securely" -ForegroundColor White
Write-Host "- Enable MFA for production user" -ForegroundColor White
Write-Host "- Rotate access keys regularly" -ForegroundColor White

Write-Host "`nSetup complete!" -ForegroundColor Green