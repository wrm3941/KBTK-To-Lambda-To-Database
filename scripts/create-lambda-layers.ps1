#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Create Lambda Layers for Kobo Pipeline Dependencies
    
.DESCRIPTION
    Separates large dependencies into Lambda Layers to reduce main deployment package size.
    This allows the main package to stay under 50MB for direct upload.
    
.PARAMETER LayerName
    Name for the Lambda layer
    
.PARAMETER AwsProfile
    AWS CLI profile to use
    
.PARAMETER Region
    AWS region for deployment
    
.EXAMPLE
    .\create-lambda-layers.ps1 -LayerName kobo-pipeline-dependencies -AwsProfile development
#>

param(
    [string]$LayerName = "kobo-pipeline-dependencies",
    [string]$AwsProfile = "development", 
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"

function Write-Success { param($Message) Write-Host "✅ $Message" -ForegroundColor Green }
function Write-Info { param($Message) Write-Host "ℹ️  $Message" -ForegroundColor Cyan }
function Write-Warning { param($Message) Write-Host "⚠️  $Message" -ForegroundColor Yellow }

Write-Info "Creating Lambda Layer for dependencies..."

# Create temporary directory for layer
$TempDir = New-TemporaryFile | ForEach-Object { Remove-Item $_; New-Item -ItemType Directory -Path $_ }
$LayerDir = Join-Path $TempDir "python"
New-Item -ItemType Directory -Path $LayerDir -Force

Write-Info "Installing dependencies to layer directory..."

try {
    # Install dependencies to layer directory
    pip install -r requirements.txt -t $LayerDir --no-deps
    Write-Success "Dependencies installed to layer"
    
    # Remove unnecessary files to reduce size
    Write-Info "Optimizing layer size..."
    
    # Remove test files and documentation
    Get-ChildItem $LayerDir -Recurse -Include "*.pyc", "*.pyo", "*test*", "*tests*", "*.egg-info" | Remove-Item -Recurse -Force
    Get-ChildItem $LayerDir -Recurse -Directory -Name "__pycache__" | ForEach-Object { Remove-Item (Join-Path $LayerDir $_) -Recurse -Force }
    
    # Remove large unnecessary packages
    $unnecessaryDirs = @("boto3*", "botocore*", "setuptools*", "pip*", "wheel*")
    foreach ($dir in $unnecessaryDirs) {
        Get-ChildItem $LayerDir -Directory -Name $dir | ForEach-Object { 
            Remove-Item (Join-Path $LayerDir $_) -Recurse -Force 
            Write-Info "Removed unnecessary directory: $_"
        }
    }
    
    # Calculate layer size
    $LayerSize = (Get-ChildItem $LayerDir -Recurse | Measure-Object -Property Length -Sum).Sum
    $LayerSizeMB = [math]::Round($LayerSize / 1MB, 2)
    Write-Info "Layer size: ${LayerSizeMB}MB"
    
    # Create layer ZIP
    $LayerZip = "kobo-pipeline-layer.zip"
    Write-Info "Creating layer ZIP file..."
    
    # Change to temp directory and create ZIP
    Push-Location $TempDir
    Compress-Archive -Path "python" -DestinationPath $LayerZip -Force
    Pop-Location
    
    # Move ZIP to project directory
    Move-Item (Join-Path $TempDir $LayerZip) $LayerZip -Force
    Write-Success "Created layer ZIP: $LayerZip"
    
    # Upload layer to AWS
    Write-Info "Publishing Lambda layer..."
    $layerResult = aws lambda publish-layer-version `
        --layer-name $LayerName `
        --zip-file "fileb://$LayerZip" `
        --compatible-runtimes python3.9 python3.10 python3.11 python3.12 `
        --description "Kobo Pipeline Dependencies Layer" `
        --profile $AwsProfile `
        --region $Region `
        --output json | ConvertFrom-Json
    
    Write-Success "Published layer version: $($layerResult.Version)"
    Write-Success "Layer ARN: $($layerResult.LayerArn)"
    Write-Success "Layer Version ARN: $($layerResult.LayerVersionArn)"
    
    # Clean up
    Remove-Item $TempDir -Recurse -Force
    
    Write-Info "Layer created successfully!"
    Write-Info "Use this ARN when creating your Lambda function: $($layerResult.LayerVersionArn)"
    
    return $layerResult.LayerVersionArn
    
} catch {
    Write-Error "Failed to create layer: $_"
    # Clean up on error
    if (Test-Path $TempDir) {
        Remove-Item $TempDir -Recurse -Force
    }
    exit 1
}