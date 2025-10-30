#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Deploy large Lambda function using S3 upload
    
.DESCRIPTION
    Uploads deployment package to S3 and creates/updates Lambda function from S3 location.
    This method supports packages up to 250MB (unzipped).
    
.PARAMETER FunctionName
    Name of the Lambda function
    
.PARAMETER S3Bucket
    S3 bucket name for uploading deployment package
    
.PARAMETER S3Key
    S3 object key (path) for the deployment package
    
.PARAMETER Profile
    AWS CLI profile to use (development, staging, production)
    
.PARAMETER Region
    AWS region for deployment
    
.EXAMPLE
    .\deploy-lambda-s3.ps1 -FunctionName kobo-pipeline-dev -S3Bucket kobo-deployments-dev -Profile development
    
.EXAMPLE
    .\deploy-lambda-s3.ps1 -FunctionName kobo-pipeline-prod -S3Bucket kobo-deployments-prod -Profile production -Region us-east-1
#>

param(
    [Parameter(Mandatory=$true)]
    [string]$FunctionName,
    
    [Parameter(Mandatory=$true)]
    [string]$S3Bucket,
    
    [string]$S3Key = "",
    
    [string]$Profile = "default",
    
    [string]$Region = "us-east-1",
    
    [string]$Runtime = "python3.9",
    
    [string]$Handler = "src.handlers.lambda_handler.lambda_handler",
    
    [string]$Role = "",
    
    [int]$Timeout = 900,
    
    [int]$MemorySize = 512
)

# Set error action preference
$ErrorActionPreference = "Stop"

# Color output functions
function Write-Success { param($Message) Write-Host "✅ $Message" -ForegroundColor Green }
function Write-Warning { param($Message) Write-Host "⚠️  $Message" -ForegroundColor Yellow }
function Write-Info { param($Message) Write-Host "ℹ️  $Message" -ForegroundColor Cyan }
function Write-Error { param($Message) Write-Host "❌ $Message" -ForegroundColor Red }

# Configuration
$DeploymentPackage = "kobo-pipeline-deployment.zip"
$AccountId = "654654282840"

if ($S3Key -eq "") {
    $Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $S3Key = "lambda-deployments/$FunctionName/$Timestamp/kobo-pipeline-deployment.zip"
}

if ($Role -eq "") {
    $Role = "arn:aws:iam::${AccountId}:role/lambda-execution-role"
}

Write-Info "Starting Lambda deployment via S3..."
Write-Info "Function: $FunctionName"
Write-Info "Package: $DeploymentPackage"
Write-Info "S3 Location: s3://$S3Bucket/$S3Key"
Write-Info "Profile: $Profile"
Write-Info "Region: $Region"

# Check if deployment package exists
if (-not (Test-Path $DeploymentPackage)) {
    Write-Error "Deployment package not found: $DeploymentPackage"
    Write-Info "Run this first: py scripts/create_deployment_package.py"
    exit 1
}

# Get package size
$PackageSize = (Get-Item $DeploymentPackage).Length
$PackageSizeMB = [math]::Round($PackageSize / 1MB, 2)
Write-Info "Package size: ${PackageSizeMB}MB"

if ($PackageSizeMB -gt 250) {
    Write-Error "Package size exceeds Lambda limit of 250MB unzipped"
    Write-Info "Consider using Lambda Layers to reduce package size"
    exit 1
}

try {
    # Step 1: Check if S3 bucket exists
    Write-Info "Checking S3 bucket: $S3Bucket"
    $bucketExists = $false
    try {
        aws s3api head-bucket --bucket $S3Bucket --profile $Profile 2>$null
        $bucketExists = $true
        Write-Success "S3 bucket exists: $S3Bucket"
    } catch {
        Write-Warning "S3 bucket does not exist: $S3Bucket"
    }
    
    # Create bucket if it doesn't exist
    if (-not $bucketExists) {
        Write-Info "Creating S3 bucket: $S3Bucket"
        if ($Region -eq "us-east-1") {
            aws s3api create-bucket --bucket $S3Bucket --profile $Profile
        } else {
            aws s3api create-bucket --bucket $S3Bucket --region $Region --create-bucket-configuration LocationConstraint=$Region --profile $Profile
        }
        Write-Success "Created S3 bucket: $S3Bucket"
    }
    
    # Step 2: Upload deployment package to S3
    Write-Info "Uploading deployment package to S3..."
    aws s3 cp $DeploymentPackage "s3://$S3Bucket/$S3Key" --profile $Profile
    Write-Success "Uploaded to s3://$S3Bucket/$S3Key"
    
    # Step 3: Check if Lambda function exists
    Write-Info "Checking if Lambda function exists: $FunctionName"
    $functionExists = $false
    try {
        aws lambda get-function --function-name $FunctionName --profile $Profile --region $Region 2>$null | Out-Null
        $functionExists = $true
        Write-Info "Function exists, will update"
    } catch {
        Write-Info "Function does not exist, will create"
    }
    
    if ($functionExists) {
        # Update existing function
        Write-Info "Updating Lambda function code..."
        aws lambda update-function-code `
            --function-name $FunctionName `
            --s3-bucket $S3Bucket `
            --s3-key $S3Key `
            --profile $Profile `
            --region $Region
        Write-Success "Updated function code"
        
        # Update function configuration
        Write-Info "Updating function configuration..."
        aws lambda update-function-configuration `
            --function-name $FunctionName `
            --timeout $Timeout `
            --memory-size $MemorySize `
            --profile $Profile `
            --region $Region
        Write-Success "Updated function configuration"
        
    } else {
        # Create new function
        Write-Info "Creating Lambda function..."
        aws lambda create-function `
            --function-name $FunctionName `
            --runtime $Runtime `
            --role $Role `
            --handler $Handler `
            --code S3Bucket=$S3Bucket,S3Key=$S3Key `
            --timeout $Timeout `
            --memory-size $MemorySize `
            --profile $Profile `
            --region $Region
        Write-Success "Created Lambda function: $FunctionName"
    }
    
    # Step 4: Test the function
    Write-Info "Testing function deployment..."
    $functionInfo = aws lambda get-function --function-name $FunctionName --profile $Profile --region $Region --output json | ConvertFrom-Json
    Write-Success "Function ARN: $($functionInfo.Configuration.FunctionArn)"
    Write-Success "Code size: $($functionInfo.Configuration.CodeSize) bytes"
    Write-Success "Last modified: $($functionInfo.Configuration.LastModified)"
    
    # Step 5: Cleanup old versions (optional)
    Write-Info "Cleaning up old S3 objects..."
    $oldObjects = aws s3api list-objects-v2 --bucket $S3Bucket --prefix "lambda-deployments/$FunctionName/" --profile $Profile --output json | ConvertFrom-Json
    if ($oldObjects.Contents.Count -gt 5) {
        $objectsToDelete = $oldObjects.Contents | Sort-Object LastModified | Select-Object -First ($oldObjects.Contents.Count - 5)
        foreach ($obj in $objectsToDelete) {
            aws s3 rm "s3://$S3Bucket/$($obj.Key)" --profile $Profile
            Write-Info "Deleted old deployment: $($obj.Key)"
        }
    }
    
    Write-Success "Lambda deployment completed successfully!"
    Write-Info "Function URL (if configured): https://$Region.console.aws.amazon.com/lambda/home?region=$Region#/functions/$FunctionName"
    
} catch {
    Write-Error "Deployment failed: $_"
    exit 1
}