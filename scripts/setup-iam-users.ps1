#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Automated IAM Users Setup for Kobo Pipeline Environments
    
.DESCRIPTION
    This script creates IAM users, policies, and access keys for Development, Staging, and Production environments
    for the Kobo Toolkit data pipeline project.
    
.PARAMETER AccountId
    AWS Account ID (default: 654654282840)
    
.PARAMETER DryRun
    Show what would be created without actually creating resources
    
.PARAMETER SkipPolicies
    Skip policy creation (useful if policies already exist)
    
.EXAMPLE
    .\setup-iam-users.ps1
    
.EXAMPLE
    .\setup-iam-users.ps1 -DryRun
    
.EXAMPLE
    .\setup-iam-users.ps1 -AccountId 123456789012 -SkipPolicies
#>

param(
    [string]$AccountId = "654654282840",
    [switch]$DryRun,
    [switch]$SkipPolicies
)

# Set error action preference
$ErrorActionPreference = "Stop"

# Color output functions
function Write-Success { param($Message) Write-Host "✅ $Message" -ForegroundColor Green }
function Write-Warning { param($Message) Write-Host "⚠️  $Message" -ForegroundColor Yellow }
function Write-Info { param($Message) Write-Host "ℹ️  $Message" -ForegroundColor Cyan }
function Write-Error { param($Message) Write-Host "❌ $Message" -ForegroundColor Red }

# Check prerequisites
function Test-Prerequisites {
    Write-Info "Checking prerequisites..."
    
    # Check AWS CLI
    try {
        $awsVersion = aws --version 2>$null
        Write-Success "AWS CLI found: $awsVersion"
    } catch {
        Write-Error "AWS CLI not found. Please install AWS CLI first."
        exit 1
    }
    
    # Check AWS credentials
    try {
        $identity = aws sts get-caller-identity --output json | ConvertFrom-Json
        Write-Success "Current AWS identity: $($identity.Arn)"
        
        if ($identity.Account -ne $AccountId) {
            Write-Warning "Account ID mismatch. Expected: $AccountId, Current: $($identity.Account)"
            $continue = Read-Host "Continue anyway? (y/N)"
            if ($continue -ne "y" -and $continue -ne "Y") {
                exit 1
            }
        }
    } catch {
        Write-Error "Cannot access AWS. Please configure AWS CLI credentials."
        exit 1
    }
    
    # Check IAM permissions
    try {
        aws iam get-user 2>$null | Out-Null
        Write-Success "IAM permissions verified"
    } catch {
        Write-Error "Insufficient IAM permissions. Need IAM admin access."
        exit 1
    }
}

# Create IAM policy documents
function New-PolicyDocuments {
    Write-Info "Creating policy documents..."
    
    # Development policy
    $devPolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Sid = "S3DevelopmentAccess"
                Effect = "Allow"
                Action = @(
                    "s3:GetObject",
                    "s3:PutObject", 
                    "s3:DeleteObject",
                    "s3:ListBucket",
                    "s3:CreateBucket",
                    "s3:DeleteBucket"
                )
                Resource = @(
                    "arn:aws:s3:::kobo-pipeline-dev*",
                    "arn:aws:s3:::kobo-pipeline-dev*/*"
                )
            },
            @{
                Sid = "RDSDevelopmentAccess"
                Effect = "Allow"
                Action = @(
                    "rds:*"
                )
                Resource = @(
                    "arn:aws:rds:*:${AccountId}:db:*kobo-pipeline-dev*",
                    "arn:aws:rds:*:${AccountId}:snapshot:*kobo-pipeline-dev*",
                    "arn:aws:rds:*:${AccountId}:cluster:*kobo-pipeline-dev*",
                    "arn:aws:rds:*:${AccountId}:subnet-group:*kobo-pipeline-dev*",
                    "arn:aws:rds:*:${AccountId}:parameter-group:*kobo-pipeline-dev*"
                )
            },
            @{
                Sid = "LambdaDevelopmentAccess"
                Effect = "Allow"
                Action = @(
                    "lambda:*"
                )
                Resource = @(
                    "arn:aws:lambda:*:${AccountId}:function:*kobo-pipeline-dev*",
                    "arn:aws:lambda:*:${AccountId}:layer:*kobo-pipeline-dev*"
                )
            },
            @{
                Sid = "CloudWatchDevelopmentAccess"
                Effect = "Allow"
                Action = @(
                    "logs:*",
                    "cloudwatch:*"
                )
                Resource = "*"
            },
            @{
                Sid = "SecretsManagerDevelopmentAccess"
                Effect = "Allow"
                Action = @(
                    "secretsmanager:*"
                )
                Resource = @(
                    "arn:aws:secretsmanager:*:${AccountId}:secret:*kobo-pipeline-dev*"
                )
            },
            @{
                Sid = "IAMDevelopmentAccess"
                Effect = "Allow"
                Action = @(
                    "iam:GetRole",
                    "iam:PassRole"
                )
                Resource = @(
                    "arn:aws:iam::${AccountId}:role/*kobo-pipeline-dev*"
                )
            }
        )
    }
    
    # Staging policy
    $stagingPolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Sid = "S3StagingAccess"
                Effect = "Allow"
                Action = @(
                    "s3:GetObject",
                    "s3:PutObject",
                    "s3:ListBucket"
                )
                Resource = @(
                    "arn:aws:s3:::kobo-pipeline-staging*",
                    "arn:aws:s3:::kobo-pipeline-staging*/*"
                )
            },
            @{
                Sid = "RDSStagingAccess"
                Effect = "Allow"
                Action = @(
                    "rds:DescribeDBInstances",
                    "rds:DescribeDBClusters",
                    "rds:CreateDBSnapshot"
                )
                Resource = @(
                    "arn:aws:rds:*:${AccountId}:db:*kobo-pipeline-staging*",
                    "arn:aws:rds:*:${AccountId}:snapshot:*kobo-pipeline-staging*"
                )
            },
            @{
                Sid = "LambdaStagingAccess"
                Effect = "Allow"
                Action = @(
                    "lambda:GetFunction",
                    "lambda:UpdateFunctionCode",
                    "lambda:UpdateFunctionConfiguration",
                    "lambda:InvokeFunction"
                )
                Resource = @(
                    "arn:aws:lambda:*:${AccountId}:function:*kobo-pipeline-staging*"
                )
            },
            @{
                Sid = "CloudWatchStagingAccess"
                Effect = "Allow"
                Action = @(
                    "logs:DescribeLogGroups",
                    "logs:DescribeLogStreams",
                    "logs:FilterLogEvents",
                    "cloudwatch:GetMetricData",
                    "cloudwatch:GetMetricStatistics"
                )
                Resource = "*"
            },
            @{
                Sid = "SecretsManagerStagingAccess"
                Effect = "Allow"
                Action = @(
                    "secretsmanager:GetSecretValue",
                    "secretsmanager:DescribeSecret"
                )
                Resource = @(
                    "arn:aws:secretsmanager:*:${AccountId}:secret:*kobo-pipeline-staging*"
                )
            }
        )
    }
    
    # Production policy (most restrictive)
    $productionPolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Sid = "S3ProductionReadAccess"
                Effect = "Allow"
                Action = @(
                    "s3:GetObject",
                    "s3:ListBucket"
                )
                Resource = @(
                    "arn:aws:s3:::kobo-pipeline-prod*",
                    "arn:aws:s3:::kobo-pipeline-prod*/*"
                )
            },
            @{
                Sid = "S3ProductionWriteAccess"
                Effect = "Allow"
                Action = @(
                    "s3:PutObject"
                )
                Resource = @(
                    "arn:aws:s3:::kobo-pipeline-prod*/data/*",
                    "arn:aws:s3:::kobo-pipeline-prod*/logs/*"
                )
                Condition = @{
                    StringEquals = @{
                        "s3:x-amz-server-side-encryption" = "AES256"
                    }
                }
            },
            @{
                Sid = "RDSProductionReadAccess"
                Effect = "Allow"
                Action = @(
                    "rds:DescribeDBInstances",
                    "rds:DescribeDBClusters"
                )
                Resource = @(
                    "arn:aws:rds:*:${AccountId}:db:*kobo-pipeline-prod*"
                )
            },
            @{
                Sid = "LambdaProductionAccess"
                Effect = "Allow"
                Action = @(
                    "lambda:GetFunction",
                    "lambda:InvokeFunction"
                )
                Resource = @(
                    "arn:aws:lambda:*:${AccountId}:function:*kobo-pipeline-prod*"
                )
            },
            @{
                Sid = "CloudWatchProductionAccess"
                Effect = "Allow"
                Action = @(
                    "logs:DescribeLogGroups",
                    "logs:FilterLogEvents",
                    "cloudwatch:GetMetricData"
                )
                Resource = "*"
            },
            @{
                Sid = "SecretsManagerProductionAccess"
                Effect = "Allow"
                Action = @(
                    "secretsmanager:GetSecretValue"
                )
                Resource = @(
                    "arn:aws:secretsmanager:*:${AccountId}:secret:*kobo-pipeline-prod*"
                )
            }
        )
    }
    
    # Convert to JSON and save files
    $devPolicy | ConvertTo-Json -Depth 10 | Out-File -FilePath "iam-policy-development.json" -Encoding UTF8
    $stagingPolicy | ConvertTo-Json -Depth 10 | Out-File -FilePath "iam-policy-staging.json" -Encoding UTF8  
    $productionPolicy | ConvertTo-Json -Depth 10 | Out-File -FilePath "iam-policy-production.json" -Encoding UTF8
    
    Write-Success "Policy documents created"
}

# Create IAM policies
function New-IAMPolicies {
    if ($SkipPolicies) {
        Write-Info "Skipping policy creation"
        return
    }
    
    Write-Info "Creating IAM policies..."
    
    $policies = @(
        @{ Name = "KoboPipelineDevelopmentPolicy"; File = "iam-policy-development.json"; Description = "Policy for Kobo Pipeline Development Environment" },
        @{ Name = "KoboPipelineStagingPolicy"; File = "iam-policy-staging.json"; Description = "Policy for Kobo Pipeline Staging Environment" },
        @{ Name = "KoboPipelineProductionPolicy"; File = "iam-policy-production.json"; Description = "Policy for Kobo Pipeline Production Environment" }
    )
    
    foreach ($policy in $policies) {
        try {
            if ($DryRun) {
                Write-Info "Would create policy: $($policy.Name)"
                continue
            }
            
            # Check if policy already exists
            try {
                aws iam get-policy --policy-arn "arn:aws:iam::${AccountId}:policy/$($policy.Name)" 2>$null | Out-Null
                Write-Warning "Policy $($policy.Name) already exists, skipping"
                continue
            } catch {
                # Policy doesn't exist, create it
            }
            
            $result = aws iam create-policy `
                --policy-name $policy.Name `
                --policy-document "file://$($policy.File)" `
                --description $policy.Description `
                --output json | ConvertFrom-Json
                
            Write-Success "Created policy: $($policy.Name)"
            Write-Info "Policy ARN: $($result.Policy.Arn)"
        } catch {
            Write-Error "Failed to create policy $($policy.Name): $_"
        }
    }
}

# Create IAM users
function New-IAMUsers {
    Write-Info "Creating IAM users..."
    
    $users = @(
        @{ Name = "kobo-pipeline-dev"; Environment = "Development" },
        @{ Name = "kobo-pipeline-staging"; Environment = "Staging" },
        @{ Name = "kobo-pipeline-prod"; Environment = "Production" }
    )
    
    foreach ($user in $users) {
        try {
            if ($DryRun) {
                Write-Info "Would create user: $($user.Name)"
                continue
            }
            
            # Check if user already exists
            try {
                aws iam get-user --user-name $user.Name 2>$null | Out-Null
                Write-Warning "User $($user.Name) already exists, skipping"
                continue
            } catch {
                # User doesn't exist, create it
            }
            
            aws iam create-user `
                --user-name $user.Name `
                --tags "Key=Environment,Value=$($user.Environment)" "Key=Project,Value=KoboPipeline" "Key=CreatedBy,Value=PowerShellScript" | Out-Null
                
            Write-Success "Created user: $($user.Name)"
        } catch {
            Write-Error "Failed to create user $($user.Name): $_"
        }
    }
}

# Attach policies to users
function Set-UserPolicies {
    Write-Info "Attaching policies to users..."
    
    $userPolicies = @(
        @{ User = "kobo-pipeline-dev"; Policy = "KoboPipelineDevelopmentPolicy" },
        @{ User = "kobo-pipeline-staging"; Policy = "KoboPipelineStagingPolicy" },
        @{ User = "kobo-pipeline-prod"; Policy = "KoboPipelineProductionPolicy" }
    )
    
    foreach ($userPolicy in $userPolicies) {
        try {
            if ($DryRun) {
                Write-Info "Would attach policy $($userPolicy.Policy) to user $($userPolicy.User)"
                continue
            }
            
            aws iam attach-user-policy `
                --user-name $userPolicy.User `
                --policy-arn "arn:aws:iam::${AccountId}:policy/$($userPolicy.Policy)" | Out-Null
                
            Write-Success "Attached policy $($userPolicy.Policy) to user $($userPolicy.User)"
        } catch {
            Write-Error "Failed to attach policy to user $($userPolicy.User): $_"
        }
    }
}

# Create access keys
function New-AccessKeys {
    Write-Info "Creating access keys..."
    
    $users = @("kobo-pipeline-dev", "kobo-pipeline-staging", "kobo-pipeline-prod")
    $credentials = @{}
    
    foreach ($user in $users) {
        try {
            if ($DryRun) {
                Write-Info "Would create access key for user: $user"
                continue
            }
            
            # Check if user already has access keys
            $existingKeys = aws iam list-access-keys --user-name $user --output json | ConvertFrom-Json
            if ($existingKeys.AccessKeyMetadata.Count -gt 0) {
                Write-Warning "User $user already has access keys"
                $overwrite = Read-Host "Create new access key anyway? This will require manual cleanup of old keys (y/N)"
                if ($overwrite -ne "y" -and $overwrite -ne "Y") {
                    continue
                }
            }
            
            $keyResult = aws iam create-access-key --user-name $user --output json | ConvertFrom-Json
            $credentials[$user] = $keyResult.AccessKey
            
            Write-Success "Created access key for user: $user"
            Write-Info "Access Key ID: $($keyResult.AccessKey.AccessKeyId)"
        } catch {
            Write-Error "Failed to create access key for user $user`: $_"
        }
    }
    
    return $credentials
}

# Update AWS CLI profiles
function Update-AWSProfiles {
    param($Credentials)
    
    if ($DryRun) {
        Write-Info "Would update AWS CLI profiles with new credentials"
        return
    }
    
    Write-Info "Updating AWS CLI profiles..."
    
    $profileMappings = @{
        "kobo-pipeline-dev" = @{ Profile = "development"; Region = "us-west-2" }
        "kobo-pipeline-staging" = @{ Profile = "staging"; Region = "us-east-1" }
        "kobo-pipeline-prod" = @{ Profile = "production"; Region = "us-east-1" }
    }
    
    foreach ($user in $Credentials.Keys) {
        $mapping = $profileMappings[$user]
        $cred = $Credentials[$user]
        
        try {
            aws configure set aws_access_key_id $cred.AccessKeyId --profile $mapping.Profile
            aws configure set aws_secret_access_key $cred.SecretAccessKey --profile $mapping.Profile
            aws configure set region $mapping.Region --profile $mapping.Profile
            aws configure set output json --profile $mapping.Profile
            
            Write-Success "Updated profile: $($mapping.Profile)"
        } catch {
            Write-Error "Failed to update profile $($mapping.Profile): $_"
        }
    }
}

# Test the setup
function Test-Setup {
    Write-Info "Testing IAM setup..."
    
    $profiles = @("development", "staging", "production")
    
    foreach ($profile in $profiles) {
        try {
            if ($DryRun) {
                Write-Info "Would test profile: $profile"
                continue
            }
            
            $identity = aws sts get-caller-identity --profile $profile --output json | ConvertFrom-Json
            Write-Success "Profile $profile - User: $($identity.Arn.Split('/')[-1])"
        } catch {
            Write-Error "Failed to test profile $profile`: $_"
        }
    }
}

# Display summary
function Show-Summary {
    param($Credentials)
    
    Write-Info "`n" + "="*50
    Write-Info "IAM SETUP SUMMARY"
    Write-Info "="*50
    
    if ($DryRun) {
        Write-Warning "DRY RUN MODE - No resources were actually created"
        return
    }
    
    Write-Info "Account ID: $AccountId"
    Write-Info "Created IAM Policies:"
    Write-Info "  - KoboPipelineDevelopmentPolicy"
    Write-Info "  - KoboPipelineStagingPolicy" 
    Write-Info "  - KoboPipelineProductionPolicy"
    
    Write-Info "`nCreated IAM Users:"
    Write-Info "  - kobo-pipeline-dev (Development)"
    Write-Info "  - kobo-pipeline-staging (Staging)"
    Write-Info "  - kobo-pipeline-prod (Production)"
    
    Write-Info "`nAWS CLI Profiles Updated:"
    Write-Info "  - development (us-west-2)"
    Write-Info "  - staging (us-east-1)"
    Write-Info "  - production (us-east-1)"
    
    if ($Credentials.Count -gt 0) {
        Write-Warning "`nSECURE THESE CREDENTIALS:"
        foreach ($user in $Credentials.Keys) {
            $cred = $Credentials[$user]
            Write-Info "$user"
            Write-Info "  Access Key ID: $($cred.AccessKeyId)"
            Write-Info "  Secret Key: $($cred.SecretAccessKey)"
        }
        Write-Warning "`nStore these credentials securely and delete from console output!"
    }
    
    Write-Info "`nNext Steps:"
    Write-Info "1. Test each profile: aws sts get-caller-identity --profile [PROFILE]"
    Write-Info "2. Create S3 buckets for each environment"
    Write-Info "3. Set up RDS databases with environment naming"
    Write-Info "4. Deploy Lambda functions with environment-specific names"
    Write-Info "5. Configure Secrets Manager for each environment"
}

# Main execution
function Main {
    Write-Info "Starting IAM Users Setup for Kobo Pipeline"
    Write-Info "Account ID: $AccountId"
    if ($DryRun) { Write-Warning "DRY RUN MODE - No resources will be created" }
    
    try {
        Test-Prerequisites
        New-PolicyDocuments
        New-IAMPolicies
        New-IAMUsers
        Set-UserPolicies
        $credentials = New-AccessKeys
        Update-AWSProfiles -Credentials $credentials
        Test-Setup
        Show-Summary -Credentials $credentials
        
        Write-Success "`nIAM setup completed successfully!"
    } catch {
        Write-Error "Setup failed: $_"
        exit 1
    }
}

# Run the script
Main