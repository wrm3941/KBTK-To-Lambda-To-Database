#!/bin/bash

# Deployment script for Kobo Toolkit to PostgreSQL Data Pipeline
# Usage: ./deploy.sh <environment> [stack-name]

set -e

# Configuration
ENVIRONMENT=${1:-development}
STACK_NAME=${2:-kobo-pipeline-$ENVIRONMENT}
REGION=${AWS_REGION:-us-east-1}
S3_BUCKET=${DEPLOYMENT_BUCKET:-kobo-pipeline-deployments-$REGION}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_dependencies() {
    log_info "Checking dependencies..."
    
    if ! command -v aws &> /dev/null; then
        log_error "AWS CLI is not installed"
        exit 1
    fi
    
    if ! command -v sam &> /dev/null; then
        log_error "AWS SAM CLI is not installed"
        exit 1
    fi
    
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 is not installed"
        exit 1
    fi
    
    log_info "All dependencies found"
}

validate_environment() {
    case $ENVIRONMENT in
        development|staging|production)
            log_info "Environment: $ENVIRONMENT"
            ;;
        *)
            log_error "Invalid environment: $ENVIRONMENT"
            log_error "Valid environments: development, staging, production"
            exit 1
            ;;
    esac
}

create_deployment_bucket() {
    log_info "Checking deployment bucket: $S3_BUCKET"
    
    if ! aws s3 ls "s3://$S3_BUCKET" &> /dev/null; then
        log_warn "Deployment bucket does not exist. Creating..."
        aws s3 mb "s3://$S3_BUCKET" --region $REGION
        
        # Enable versioning
        aws s3api put-bucket-versioning \
            --bucket $S3_BUCKET \
            --versioning-configuration Status=Enabled
        
        log_info "Deployment bucket created: $S3_BUCKET"
    else
        log_info "Deployment bucket exists: $S3_BUCKET"
    fi
}

install_dependencies() {
    log_info "Installing Python dependencies..."
    
    # Create a temporary directory for dependencies
    TEMP_DIR=$(mktemp -d)
    
    # Install dependencies
    pip3 install -r requirements.txt -t "$TEMP_DIR" --no-deps --quiet
    
    # Copy source code
    cp -r src/* "$TEMP_DIR/"
    
    # Create deployment package
    cd "$TEMP_DIR"
    zip -r ../deployment-package.zip . > /dev/null
    cd - > /dev/null
    
    # Move package to infrastructure directory
    mv "$TEMP_DIR/../deployment-package.zip" infrastructure/
    
    # Cleanup
    rm -rf "$TEMP_DIR"
    
    log_info "Dependencies installed and packaged"
}

get_parameters() {
    log_info "Loading deployment parameters..."
    
    # Check for parameter file
    PARAM_FILE="infrastructure/parameters-$ENVIRONMENT.json"
    
    if [ ! -f "$PARAM_FILE" ]; then
        log_error "Parameter file not found: $PARAM_FILE"
        log_error "Please create the parameter file with required values"
        exit 1
    fi
    
    log_info "Using parameter file: $PARAM_FILE"
}

validate_template() {
    log_info "Validating CloudFormation template..."
    
    aws cloudformation validate-template \
        --template-body file://infrastructure/template.yaml \
        --region $REGION
    
    log_info "Template validation successful"
}

deploy_stack() {
    log_info "Deploying stack: $STACK_NAME"
    
    sam deploy \
        --template-file infrastructure/template.yaml \
        --stack-name $STACK_NAME \
        --parameter-overrides file://infrastructure/parameters-$ENVIRONMENT.json \
        --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM \
        --s3-bucket $S3_BUCKET \
        --s3-prefix $STACK_NAME \
        --region $REGION \
        --no-fail-on-empty-changeset \
        --confirm-changeset
    
    if [ $? -eq 0 ]; then
        log_info "Deployment successful!"
    else
        log_error "Deployment failed!"
        exit 1
    fi
}

get_outputs() {
    log_info "Retrieving stack outputs..."
    
    aws cloudformation describe-stacks \
        --stack-name $STACK_NAME \
        --region $REGION \
        --query 'Stacks[0].Outputs' \
        --output table
}

create_database_tables() {
    log_info "Creating database tables..."
    
    # Get database connection details from stack outputs
    DB_SECRET=$(aws cloudformation describe-stacks \
        --stack-name $STACK_NAME \
        --region $REGION \
        --query 'Stacks[0].Outputs[?OutputKey==`DatabaseSecretArn`].OutputValue' \
        --output text)
    
    if [ -n "$DB_SECRET" ]; then
        log_info "Database secret found: $DB_SECRET"
        
        # Run database initialization script
        python3 scripts/init_database.py --secret-arn "$DB_SECRET" --region $REGION
        
        log_info "Database initialization completed"
    else
        log_warn "Database secret not found. Please run database initialization manually."
    fi
}

update_kobo_webhook() {
    log_info "Kobo Toolkit webhook configuration:"
    
    WEBHOOK_URL=$(aws cloudformation describe-stacks \
        --stack-name $STACK_NAME \
        --region $REGION \
        --query 'Stacks[0].Outputs[?OutputKey==`WebhookUrl`].OutputValue' \
        --output text)
    
    API_KEY=$(aws cloudformation describe-stacks \
        --stack-name $STACK_NAME \
        --region $REGION \
        --query 'Stacks[0].Outputs[?OutputKey==`ApiKey`].OutputValue' \
        --output text)
    
    echo ""
    echo "Webhook URL: $WEBHOOK_URL"
    echo "API Key: $API_KEY"
    echo ""
    echo "Configure this webhook in your Kobo Toolkit project:"
    echo "1. Go to your Kobo project settings"
    echo "2. Navigate to REST Services"
    echo "3. Add a new service with:"
    echo "   - Endpoint URL: $WEBHOOK_URL"
    echo "   - HTTP Header: x-api-key: $API_KEY"
    echo "   - Format: JSON"
}

# Main execution
main() {
    log_info "Starting deployment of Kobo Pipeline to environment: $ENVIRONMENT"
    
    check_dependencies
    validate_environment
    create_deployment_bucket
    install_dependencies
    get_parameters
    validate_template
    deploy_stack
    get_outputs
    create_database_tables
    update_kobo_webhook
    
    log_info "Deployment completed successfully!"
}

# Show help
show_help() {
    echo "Usage: $0 <environment> [stack-name]"
    echo ""
    echo "Arguments:"
    echo "  environment    Deployment environment (development|staging|production)"
    echo "  stack-name     Optional custom stack name (default: kobo-pipeline-<environment>)"
    echo ""
    echo "Environment Variables:"
    echo "  AWS_REGION          AWS region (default: us-east-1)"
    echo "  DEPLOYMENT_BUCKET   S3 bucket for deployments (default: kobo-pipeline-deployments-<region>)"
    echo ""
    echo "Examples:"
    echo "  $0 development"
    echo "  $0 production kobo-prod-pipeline"
    echo "  AWS_REGION=eu-west-1 $0 staging"
}

# Parse command line arguments
if [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
    show_help
    exit 0
fi

if [ $# -eq 0 ]; then
    log_error "Environment argument is required"
    show_help
    exit 1
fi

# Run main function
main