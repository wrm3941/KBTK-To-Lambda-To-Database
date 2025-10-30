# Kobo Toolkit to PostgreSQL Data Pipeline

A comprehensive, production-ready AWS Lambda-based data pipeline for processing Kobo Toolkit survey data and storing it in PostgreSQL for Apache Superset dashboards.

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Features](#features)
4. [Prerequisites](#prerequisites)
5. [Installation & Setup](#installation--setup)
6. [Configuration](#configuration)
7. [Deployment](#deployment)
8. [Local Testing](#local-testing)
9. [Database Schema](#database-schema)
10. [API Documentation](#api-documentation)
11. [Monitoring & Logging](#monitoring--logging)
12. [Troubleshooting](#troubleshooting)
13. [Performance](#performance)
14. [Security](#security)
15. [Contributing](#contributing)

## Overview

This data pipeline processes survey responses from Kobo Toolkit, transforms the data into a structured format optimized for analytics, and stores it in PostgreSQL. The system is designed for high availability, scalability, and real-time processing using AWS serverless architecture.

### Key Benefits

- **Real-time Processing**: Processes survey submissions as they arrive via webhooks
- **Scalable Architecture**: Automatically scales to handle varying loads
- **Data Quality**: Comprehensive validation and quality scoring
- **Dashboard Ready**: Pre-optimized schema for Apache Superset
- **Monitoring**: Built-in logging, metrics, and alerting
- **Cost Effective**: Serverless architecture minimizes costs

## Architecture

```
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│   Kobo Toolkit  │───▶│  API Gateway │───▶│  Lambda Handler │
│                 │    │              │    │                 │
└─────────────────┘    └──────────────┘    └─────────────────┘
                                                     │
                                                     ▼
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│ Apache Superset │◀───│ PostgreSQL   │◀───│ ETL Processor   │
│   Dashboards    │    │   Database   │    │                 │
└─────────────────┘    └──────────────┘    └─────────────────┘
                                                     │
                                                     ▼
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│   CloudWatch    │◀───│ S3 Storage   │◀───│ File Processor  │
│   Monitoring    │    │ (Attachments)│    │                 │
└─────────────────┘    └──────────────┘    └─────────────────┘
```

### Component Details

- **API Gateway**: Receives webhooks from Kobo Toolkit with authentication
- **Lambda Handler**: Main processing function that orchestrates the pipeline
- **ETL Processor**: Validates, transforms, and enriches survey data
- **PostgreSQL**: Stores structured data optimized for analytics
- **S3 Storage**: Handles file attachments and backups
- **CloudWatch**: Monitoring, logging, and alerting

## Features

### Data Processing
- ✅ Real-time webhook processing
- ✅ Comprehensive data validation
- ✅ Automatic data type conversion
- ✅ Quality scoring and metrics
- ✅ Duplicate detection and handling
- ✅ Error handling and retry logic

### Database Design
- ✅ Normalized schema for analytics
- ✅ Pre-built views for dashboards
- ✅ Performance-optimized indexes
- ✅ Audit trails and processing logs
- ✅ Geographic and demographic dimensions

### Monitoring & Operations
- ✅ Structured JSON logging
- ✅ Performance metrics tracking
- ✅ CloudWatch dashboards
- ✅ Automated alerting
- ✅ Health check endpoints

### Security
- ✅ API key authentication
- ✅ Data encryption at rest and in transit
- ✅ IAM role-based access control
- ✅ Secrets management
- ✅ VPC network isolation

## Prerequisites

### Software Requirements
- Python 3.9 or higher
- AWS CLI v2
- AWS SAM CLI
- PostgreSQL 13+ (local or RDS)
- Git

### AWS Services
- AWS Lambda
- Amazon API Gateway
- Amazon RDS (PostgreSQL)
- Amazon S3
- AWS Secrets Manager
- Amazon CloudWatch
- AWS KMS

### Kobo Toolkit Requirements
- Kobo Toolkit account with API access
- Project with REST service webhook capability
- Valid API credentials

## Installation & Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd kobo-pipeline
```

### 2. Install Dependencies

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt
```

### 3. Configure AWS CLI

```bash
aws configure
# Enter your AWS Access Key ID, Secret Access Key, and preferred region
```

### 4. Install SAM CLI

Follow the [AWS SAM CLI installation guide](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-install.html) for your operating system.

## Configuration

### Environment Configuration

Create parameter files for each environment:

#### Development Environment
```json
// infrastructure/parameters-development.json
[
  {
    "ParameterKey": "Environment",
    "ParameterValue": "development"
  },
  {
    "ParameterKey": "DBHost",
    "ParameterValue": "your-dev-db-host"
  },
  {
    "ParameterKey": "DBName",
    "ParameterValue": "kobo_pipeline_dev"
  },
  {
    "ParameterKey": "DBUsername",
    "ParameterValue": "pipeline_user"
  },
  {
    "ParameterKey": "DBPassword",
    "ParameterValue": "secure-password"
  },
  {
    "ParameterKey": "KoboUsername",
    "ParameterValue": "your-kobo-username"
  },
  {
    "ParameterKey": "KoboPassword",
    "ParameterValue": "your-kobo-password"
  }
]
```

#### Production Environment
```json
// infrastructure/parameters-production.json
[
  {
    "ParameterKey": "Environment",
    "ParameterValue": "production"
  },
  {
    "ParameterKey": "DBHost",
    "ParameterValue": "your-prod-rds-endpoint"
  },
  // ... other production parameters
]
```

### Environment Variables

The application supports the following environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | Deployment environment | `local` |
| `DB_HOST` | PostgreSQL host | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_NAME` | Database name | `kobo_pipeline` |
| `DB_USERNAME` | Database username | `postgres` |
| `DB_PASSWORD` | Database password | - |
| `LOG_LEVEL` | Logging level | `INFO` |
| `BATCH_SIZE` | Processing batch size | `100` |
| `ENABLE_DATA_VALIDATION` | Enable strict validation | `true` |

## Deployment

### Quick Deployment

```bash
# Deploy to development environment
./scripts/deploy.sh development

# Deploy to production environment
./scripts/deploy.sh production my-prod-stack
```

### Manual Deployment

1. **Create Deployment Bucket**
   ```bash
   aws s3 mb s3://my-deployment-bucket --region us-east-1
   ```

2. **Build and Package**
   ```bash
   sam build
   sam package --s3-bucket my-deployment-bucket --output-template-file packaged-template.yaml
   ```

3. **Deploy Stack**
   ```bash
   sam deploy \
     --template-file packaged-template.yaml \
     --stack-name kobo-pipeline-dev \
     --parameter-overrides file://infrastructure/parameters-development.json \
     --capabilities CAPABILITY_IAM
   ```

4. **Initialize Database**
   ```bash
   python scripts/init_database.py --secret-arn arn:aws:secretsmanager:region:account:secret:name
   ```

### Post-Deployment Setup

After successful deployment, configure the webhook in Kobo Toolkit:

1. Get the webhook URL and API key from stack outputs
2. Log into your Kobo Toolkit project
3. Navigate to Settings → REST Services
4. Add a new REST service with:
   - **Endpoint URL**: `https://your-api-gateway-url/webhook`
   - **HTTP Header**: `x-api-key: your-api-key-value`
   - **Format**: JSON

## Local Testing

### Setup Local Environment

```bash
# Set environment variables
export ENVIRONMENT=local
export DB_HOST=localhost
export DB_NAME=kobo_pipeline_local
export DB_USERNAME=postgres
export DB_PASSWORD=your-password

# Start local PostgreSQL (using Docker)
docker run --name postgres-local -e POSTGRES_DB=kobo_pipeline_local -e POSTGRES_PASSWORD=your-password -p 5432:5432 -d postgres:13
```

### Initialize Local Database

```bash
python scripts/init_database.py --connection-string "postgresql://postgres:your-password@localhost:5432/kobo_pipeline_local"
```

### Run Local Tests

```bash
# Run all tests
python scripts/test_local.py --test all

# Run specific test types
python scripts/test_local.py --test validation
python scripts/test_local.py --test transformation
python scripts/test_local.py --test etl

# Run performance benchmarks
python scripts/test_local.py --benchmark

# Test with custom data
python scripts/test_local.py --data path/to/your/test_data.json
```

### Unit and Integration Tests

```bash
# Run unit tests
pytest tests/unit/ -v

# Run integration tests
pytest tests/integration/ -v

# Run all tests with coverage
pytest tests/ --cov=src --cov-report=html
```

### Manual Testing

```bash
# Test the Lambda handler directly
python src/handlers/lambda_handler.py
```

## Database Schema

### Core Tables

#### surveys
Stores survey metadata and configuration.

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Primary key |
| `survey_id` | VARCHAR(255) | Unique survey identifier |
| `form_id` | VARCHAR(255) | Kobo form identifier |
| `title` | VARCHAR(500) | Survey title |
| `survey_type` | VARCHAR(100) | Type of survey |
| `created_date` | TIMESTAMP | Creation timestamp |
| `is_active` | BOOLEAN | Active status |

#### submissions
Main table storing individual survey responses.

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Primary key |
| `submission_uuid` | UUID | Unique submission identifier |
| `kobo_id` | INTEGER | Kobo submission ID |
| `survey_id` | VARCHAR(255) | Foreign key to surveys |
| `submission_time` | TIMESTAMP | When submitted |
| `submitted_by` | VARCHAR(255) | Submitter identifier |
| `latitude` | FLOAT | Geographic latitude |
| `longitude` | FLOAT | Geographic longitude |
| `country` | VARCHAR(100) | Country name |
| `state_province` | VARCHAR(100) | State/province |
| `city` | VARCHAR(100) | City name |
| `age` | INTEGER | Respondent age |
| `gender` | VARCHAR(50) | Gender |
| `responses` | JSONB | Survey responses |
| `data_quality_score` | FLOAT | Data quality score (0-100) |

#### ratings
Separated rating/scoring responses for easy aggregation.

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Primary key |
| `submission_id` | INTEGER | Foreign key to submissions |
| `question_code` | VARCHAR(255) | Question identifier |
| `rating_value` | NUMERIC(5,2) | Rating value |
| `category` | VARCHAR(100) | Rating category |

### Views for Dashboards

#### dashboard_summary_view
High-level metrics for main dashboard.

```sql
SELECT 
    survey_id,
    survey_title,
    total_submissions,
    latest_submission,
    avg_rating,
    geographic_coverage
FROM dashboard_summary_view;
```

#### submission_trends_view
Time-series data for trend analysis.

```sql
SELECT 
    submission_date,
    daily_submissions,
    avg_duration,
    unique_submitters
FROM submission_trends_view
WHERE survey_id = 'your_survey_id'
ORDER BY submission_date DESC;
```

### Indexes for Performance

The system includes optimized indexes for common query patterns:

- Geographic queries (`lat`, `lon`, `country`, `state`, `city`)
- Time-based queries (`submission_time`)
- Rating aggregations (`question_code`, `rating_value`)
- Dashboard queries (composite indexes)

## API Documentation

### Webhook Endpoint

**POST** `/webhook`

Processes incoming survey data from Kobo Toolkit.

#### Request Headers
```
Content-Type: application/json
x-api-key: your-api-key
```

#### Request Body
```json
[
  {
    "_id": 123456,
    "_uuid": "550e8400-e29b-41d4-a716-446655440000",
    "_submission_time": "2024-10-29T10:30:00.000Z",
    "_submitted_by": "surveyor_001",
    "responses": {
      "question_1": "answer_1",
      "question_2": 8
    }
  }
]
```

#### Response
```json
{
  "message": "Data processed successfully",
  "pipeline_id": "request-uuid",
  "processed_records": 1,
  "loaded_records": 1,
  "errors": 0,
  "duration_seconds": 1.234
}
```

### Health Check Endpoint

**GET** `/health`

Returns system health status.

#### Response
```json
{
  "status": "healthy",
  "timestamp": 1635523200,
  "checks": {
    "database": "healthy",
    "configuration": "healthy"
  },
  "environment": "production",
  "version": "1.0"
}
```

## Monitoring & Logging

### CloudWatch Metrics

The system automatically publishes custom metrics:

- `ProcessedRecords`: Number of records processed
- `ValidationErrors`: Number of validation failures
- `ProcessingDuration`: Time taken to process batches
- `DataQualityScore`: Average data quality scores

### Log Structure

All logs use structured JSON format:

```json
{
  "timestamp": "2024-10-29T10:30:00.000Z",
  "level": "INFO",
  "event_type": "data_received",
  "request_id": "req-123",
  "pipeline_id": "pipe-456",
  "source": "kobo_toolkit",
  "record_count": 10,
  "duration_seconds": 0.5
}
```

### Alerts

Pre-configured CloudWatch alarms:

- **Lambda Errors**: Triggers when error rate > 5%
- **Queue Depth**: Triggers when SQS queue depth > 100 messages
- **Processing Duration**: Triggers when processing takes > 5 minutes
- **Data Quality**: Triggers when quality score drops below 80%

### Dashboards

CloudWatch dashboard includes:

- Request volume and success rates
- Processing performance metrics
- Error trends and distribution
- Data quality metrics
- System resource utilization

## Troubleshooting

### Common Issues

#### Database Connection Errors
```
Error: Database connection failed
```

**Solutions:**
1. Check database credentials in Secrets Manager
2. Verify database endpoint and port
3. Check VPC security groups and NACLs
4. Ensure database is running and accessible

#### Validation Errors
```
Error: Record validation failed
```

**Solutions:**
1. Check the validation errors in logs
2. Verify Kobo form structure matches expected format
3. Update validation rules if survey format changed
4. Check for missing required fields

#### Performance Issues
```
Warning: Processing duration exceeds threshold
```

**Solutions:**
1. Check CloudWatch metrics for bottlenecks
2. Increase Lambda memory allocation
3. Optimize database queries
4. Consider batch size adjustments

### Debug Mode

Enable debug logging by setting:
```bash
export LOG_LEVEL=DEBUG
export LOG_SQL_QUERIES=true
```

### Log Analysis

Use CloudWatch Insights to query logs:

```sql
-- Find processing errors
fields @timestamp, level, event_type, error
| filter level = "ERROR"
| sort @timestamp desc

-- Analyze processing performance
fields @timestamp, duration_seconds, record_count
| filter event_type = "etl_batch_processing"
| stats avg(duration_seconds), max(duration_seconds) by bin(5m)
```

## Performance

### Benchmarks

Typical performance characteristics:

| Metric | Value | Notes |
|--------|-------|-------|
| Throughput | 100-500 records/second | Depends on record complexity |
| Latency | 50-200ms per record | Including database writes |
| Memory Usage | 256-1024 MB | Scales with batch size |
| Cold Start | 2-5 seconds | First invocation only |

### Optimization Tips

1. **Batch Size**: Optimize based on record size and complexity
2. **Memory Allocation**: Increase for better performance
3. **Database Connections**: Use connection pooling
4. **Indexes**: Ensure proper indexing for query patterns
5. **Monitoring**: Use metrics to identify bottlenecks

### Scaling Considerations

- Lambda automatically scales based on demand
- Database connections may need tuning for high loads
- Consider read replicas for analytics workloads
- Use SQS for decoupling and rate limiting

## Security

### Data Protection
- All data encrypted at rest using AWS KMS
- Data in transit encrypted using TLS 1.2+
- Database passwords stored in AWS Secrets Manager
- Regular security updates and patches

### Access Control
- API authentication using API keys
- IAM roles with minimal required permissions
- VPC isolation for database access
- CloudTrail logging for audit trails

### Compliance
- GDPR-ready with data retention policies
- SOC 2 Type II compliant infrastructure
- Regular security assessments
- Data anonymization capabilities

## Contributing

### Development Setup

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Run the test suite
6. Submit a pull request

### Code Standards

- Follow PEP 8 for Python code
- Include docstrings for all functions
- Add type hints where appropriate
- Maintain test coverage above 80%
- Update documentation for new features

### Testing Guidelines

- Write unit tests for all new functions
- Include integration tests for workflows
- Test error conditions and edge cases
- Verify performance with benchmarks
- Test deployment in staging environment

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For questions, issues, or feature requests:

1. Check the [FAQ](docs/FAQ.md)
2. Search existing [Issues](../../issues)
3. Create a new issue with detailed information
4. Contact the development team

---

*Last updated: October 29, 2024*