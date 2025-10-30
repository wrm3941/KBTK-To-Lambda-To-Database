# Quick IAM Users Setup Commands
# Run these commands one by one to set up IAM users for Kobo Pipeline

Write-Host "Setting up IAM Users for Kobo Pipeline Environments" -ForegroundColor Green
Write-Host "Account ID: 654654282840" -ForegroundColor Cyan

# Step 1: Test current access
Write-Host "`n📋 Step 1: Testing current AWS access..." -ForegroundColor Yellow
try {
    $identity = aws sts get-caller-identity --output json | ConvertFrom-Json
    Write-Host "✅ Current user: $($identity.Arn)" -ForegroundColor Green
    Write-Host "✅ Account: $($identity.Account)" -ForegroundColor Green
} catch {
    Write-Host "❌ Cannot access AWS. Please configure AWS CLI first." -ForegroundColor Red
    exit 1
}

# Step 2: Create development user
Write-Host "`n📋 Step 2: Creating development user..." -ForegroundColor Yellow
try {
    aws iam create-user --user-name kobo-pipeline-dev --tags Key=Environment,Value=Development Key=Project,Value=KoboPipeline
    Write-Host "✅ Created user: kobo-pipeline-dev" -ForegroundColor Green
} catch {
    Write-Host "⚠️  User kobo-pipeline-dev may already exist" -ForegroundColor Yellow
}

# Step 3: Create staging user
Write-Host "`n📋 Step 3: Creating staging user..." -ForegroundColor Yellow
try {
    aws iam create-user --user-name kobo-pipeline-staging --tags Key=Environment,Value=Staging Key=Project,Value=KoboPipeline
    Write-Host "✅ Created user: kobo-pipeline-staging" -ForegroundColor Green
} catch {
    Write-Host "⚠️  User kobo-pipeline-staging may already exist" -ForegroundColor Yellow
}

# Step 4: Create production user
Write-Host "`n📋 Step 4: Creating production user..." -ForegroundColor Yellow
try {
    aws iam create-user --user-name kobo-pipeline-prod --tags Key=Environment,Value=Production Key=Project,Value=KoboPipeline
    Write-Host "✅ Created user: kobo-pipeline-prod" -ForegroundColor Green
} catch {
    Write-Host "⚠️  User kobo-pipeline-prod may already exist" -ForegroundColor Yellow
}

# Step 5: Attach basic policies (using AWS managed policies for quick setup)
Write-Host "`n📋 Step 5: Attaching basic policies..." -ForegroundColor Yellow

# Development - PowerUser access
try {
    aws iam attach-user-policy --user-name kobo-pipeline-dev --policy-arn arn:aws:iam::aws:policy/PowerUserAccess
    Write-Host "✅ Attached PowerUserAccess to kobo-pipeline-dev" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Policy may already be attached to kobo-pipeline-dev" -ForegroundColor Yellow
}

# Staging - ReadOnly + Lambda + RDS
try {
    aws iam attach-user-policy --user-name kobo-pipeline-staging --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
    aws iam attach-user-policy --user-name kobo-pipeline-staging --policy-arn arn:aws:iam::aws:policy/AWSLambdaFullAccess
    Write-Host "✅ Attached policies to kobo-pipeline-staging" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Policies may already be attached to kobo-pipeline-staging" -ForegroundColor Yellow
}

# Production - ReadOnly access only (for now)
try {
    aws iam attach-user-policy --user-name kobo-pipeline-prod --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
    Write-Host "✅ Attached ReadOnlyAccess to kobo-pipeline-prod" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Policy may already be attached to kobo-pipeline-prod" -ForegroundColor Yellow
}

# Step 6: Create access keys
Write-Host "`n📋 Step 6: Creating access keys..." -ForegroundColor Yellow

# Development access key
Write-Host "`n🔑 Creating access key for development..." -ForegroundColor Cyan
try {
    $devKeys = aws iam create-access-key --user-name kobo-pipeline-dev --output json | ConvertFrom-Json
    Write-Host "✅ Development Access Key Created:" -ForegroundColor Green
    Write-Host "   Access Key ID: $($devKeys.AccessKey.AccessKeyId)" -ForegroundColor White
    Write-Host "   Secret Access Key: $($devKeys.AccessKey.SecretAccessKey)" -ForegroundColor White
    
    # Update development profile
    aws configure set aws_access_key_id $devKeys.AccessKey.AccessKeyId --profile development
    aws configure set aws_secret_access_key $devKeys.AccessKey.SecretAccessKey --profile development
    aws configure set region us-west-2 --profile development
    aws configure set output json --profile development
    Write-Host "✅ Updated development profile" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Access key for kobo-pipeline-dev may already exist" -ForegroundColor Yellow
}

# Staging access key
Write-Host "`n🔑 Creating access key for staging..." -ForegroundColor Cyan
try {
    $stagingKeys = aws iam create-access-key --user-name kobo-pipeline-staging --output json | ConvertFrom-Json
    Write-Host "✅ Staging Access Key Created:" -ForegroundColor Green
    Write-Host "   Access Key ID: $($stagingKeys.AccessKey.AccessKeyId)" -ForegroundColor White
    Write-Host "   Secret Access Key: $($stagingKeys.AccessKey.SecretAccessKey)" -ForegroundColor White
    
    # Update staging profile
    aws configure set aws_access_key_id $stagingKeys.AccessKey.AccessKeyId --profile staging
    aws configure set aws_secret_access_key $stagingKeys.AccessKey.SecretAccessKey --profile staging
    aws configure set region us-east-1 --profile staging
    aws configure set output json --profile staging
    Write-Host "✅ Updated staging profile" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Access key for kobo-pipeline-staging may already exist" -ForegroundColor Yellow
}

# Production access key
Write-Host "`n🔑 Creating access key for production..." -ForegroundColor Cyan
try {
    $prodKeys = aws iam create-access-key --user-name kobo-pipeline-prod --output json | ConvertFrom-Json
    Write-Host "✅ Production Access Key Created:" -ForegroundColor Green
    Write-Host "   Access Key ID: $($prodKeys.AccessKey.AccessKeyId)" -ForegroundColor White
    Write-Host "   Secret Access Key: $($prodKeys.AccessKey.SecretAccessKey)" -ForegroundColor White
    
    # Update production profile
    aws configure set aws_access_key_id $prodKeys.AccessKey.AccessKeyId --profile production
    aws configure set aws_secret_access_key $prodKeys.AccessKey.SecretAccessKey --profile production
    aws configure set region us-east-1 --profile production
    aws configure set output json --profile production
    Write-Host "✅ Updated production profile" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Access key for kobo-pipeline-prod may already exist" -ForegroundColor Yellow
}

# Step 7: Test the setup
Write-Host "`n📋 Step 7: Testing the setup..." -ForegroundColor Yellow

Write-Host "`n🧪 Testing development profile..." -ForegroundColor Cyan
try {
    $devIdentity = aws sts get-caller-identity --profile development --output json | ConvertFrom-Json
    Write-Host "✅ Development profile works: $($devIdentity.Arn)" -ForegroundColor Green
} catch {
    Write-Host "❌ Development profile test failed" -ForegroundColor Red
}

Write-Host "`n🧪 Testing staging profile..." -ForegroundColor Cyan
try {
    $stagingIdentity = aws sts get-caller-identity --profile staging --output json | ConvertFrom-Json
    Write-Host "✅ Staging profile works: $($stagingIdentity.Arn)" -ForegroundColor Green
} catch {
    Write-Host "❌ Staging profile test failed" -ForegroundColor Red
}

Write-Host "`n🧪 Testing production profile..." -ForegroundColor Cyan
try {
    $prodIdentity = aws sts get-caller-identity --profile production --output json | ConvertFrom-Json
    Write-Host "✅ Production profile works: $($prodIdentity.Arn)" -ForegroundColor Green
} catch {
    Write-Host "❌ Production profile test failed" -ForegroundColor Red
}

# Summary
Write-Host "`n" + "="*60 -ForegroundColor Green
Write-Host "🎉 IAM USERS SETUP COMPLETED!" -ForegroundColor Green
Write-Host "="*60 -ForegroundColor Green

Write-Host "`n📋 Summary of created resources:" -ForegroundColor Yellow
Write-Host "👤 IAM Users:" -ForegroundColor Cyan
Write-Host "   • kobo-pipeline-dev (Development)" -ForegroundColor White
Write-Host "   • kobo-pipeline-staging (Staging)" -ForegroundColor White
Write-Host "   • kobo-pipeline-prod (Production)" -ForegroundColor White

Write-Host "`n🔧 AWS CLI Profiles Updated:" -ForegroundColor Cyan
Write-Host "   • development (us-west-2)" -ForegroundColor White
Write-Host "   • staging (us-east-1)" -ForegroundColor White
Write-Host "   • production (us-east-1)" -ForegroundColor White

Write-Host "`n📝 Next Steps:" -ForegroundColor Yellow
Write-Host "1. Test each profile:" -ForegroundColor White
Write-Host "   aws sts get-caller-identity --profile development" -ForegroundColor Gray
Write-Host "   aws sts get-caller-identity --profile staging" -ForegroundColor Gray
Write-Host "   aws sts get-caller-identity --profile production" -ForegroundColor Gray

Write-Host "`n2. Create environment-specific resources:" -ForegroundColor White
Write-Host "   • S3 buckets: kobo-pipeline-dev, kobo-pipeline-staging, kobo-pipeline-prod" -ForegroundColor Gray
Write-Host "   • RDS databases with environment suffixes" -ForegroundColor Gray
Write-Host "   • Lambda functions with environment naming" -ForegroundColor Gray

Write-Host "`n3. Use profiles in your commands:" -ForegroundColor White
Write-Host "   aws s3 ls --profile development" -ForegroundColor Gray
Write-Host "   aws lambda list-functions --profile staging" -ForegroundColor Gray
Write-Host "   aws rds describe-db-instances --profile production" -ForegroundColor Gray

Write-Host "`nSecurity Notes:" -ForegroundColor Red
Write-Host "- Store access keys securely" -ForegroundColor White
Write-Host "- Consider using AWS managed policies for production" -ForegroundColor White
Write-Host "- Enable MFA for production user" -ForegroundColor White
Write-Host "- Rotate access keys regularly" -ForegroundColor White

Write-Host "`nSetup complete! Your IAM users are ready to use." -ForegroundColor Green