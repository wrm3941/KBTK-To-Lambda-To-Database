# Database Table Definitions and Schema Documentation

This document provides detailed information about the PostgreSQL database schema used by the Kobo Toolkit data pipeline.

## Table of Contents

1. [Overview](#overview)
2. [Core Tables](#core-tables)
3. [Lookup and Reference Tables](#lookup-and-reference-tables)
4. [Audit and Logging Tables](#audit-and-logging-tables)
5. [Views for Analytics](#views-for-analytics)
6. [Indexes and Performance](#indexes-and-performance)
7. [Data Types and Constraints](#data-types-and-constraints)
8. [Relationships](#relationships)
9. [Sample Queries](#sample-queries)

## Overview

The database schema is designed to:
- Support high-performance analytics and reporting
- Provide normalized storage for survey data
- Enable efficient querying for Apache Superset dashboards
- Track data quality and processing metadata
- Support geographic and demographic analysis

## Core Tables

### 1. surveys

Stores metadata about survey forms and configurations.

```sql
CREATE TABLE surveys (
    id                  SERIAL PRIMARY KEY,
    survey_id          VARCHAR(255) UNIQUE NOT NULL,
    form_id            VARCHAR(255) NOT NULL,
    title              VARCHAR(500),
    description        TEXT,
    survey_type        VARCHAR(100),
    version            VARCHAR(50),
    created_date       TIMESTAMPTZ DEFAULT NOW(),
    updated_date       TIMESTAMPTZ DEFAULT NOW(),
    is_active          BOOLEAN DEFAULT TRUE
);
```

**Purpose**: Central registry of all survey forms
**Key Fields**:
- `survey_id`: Unique identifier from Kobo (_xform_id_string)
- `form_id`: Kobo form identifier
- `survey_type`: Categorization for grouping (health, education, etc.)
- `is_active`: Controls whether survey accepts new submissions

**Sample Data**:
```sql
INSERT INTO surveys VALUES (
    1, 'health_survey_2024', 'health_form_v1', 
    'Community Health Assessment 2024', 
    'Annual health survey for rural communities',
    'health_assessment', '1.0', NOW(), NOW(), true
);
```

### 2. submissions

Main table storing individual survey responses and metadata.

```sql
CREATE TABLE submissions (
    id                  SERIAL PRIMARY KEY,
    submission_uuid     UUID UNIQUE NOT NULL,
    kobo_id            INTEGER UNIQUE NOT NULL,
    survey_id          VARCHAR(255) REFERENCES surveys(survey_id),
    
    -- Submission metadata
    submission_time    TIMESTAMPTZ NOT NULL,
    submitted_by       VARCHAR(255),
    device_id          VARCHAR(255),
    status             VARCHAR(50) DEFAULT 'submitted',
    validation_status  VARCHAR(50),
    
    -- Geographic information
    latitude           FLOAT,
    longitude          FLOAT,
    location_accuracy  FLOAT,
    
    -- Timing information
    start_time         TIMESTAMPTZ,
    end_time           TIMESTAMPTZ,
    duration_minutes   INTEGER,
    
    -- Location data (normalized)
    region             VARCHAR(100),
    country            VARCHAR(100),
    state_province     VARCHAR(100),
    city               VARCHAR(100),
    
    -- Demographics (commonly queried)
    age                INTEGER,
    gender             VARCHAR(50),
    education_level    VARCHAR(100),
    income_range       VARCHAR(100),
    
    -- Survey responses (flexible JSON storage)
    responses          JSONB,
    raw_data           JSONB,
    
    -- Pipeline metadata
    processed_date     TIMESTAMPTZ DEFAULT NOW(),
    processing_version VARCHAR(50),
    data_quality_score FLOAT
);
```

**Purpose**: Stores all survey submission data
**Key Features**:
- Combines structured fields for common queries with flexible JSON storage
- Geographic coordinates and normalized location fields
- Demographics pulled out for easy filtering
- Quality scoring for data assessment

**JSON Structure Examples**:

```json
-- responses field
{
  "question_1": "Yes",
  "question_2": 8,
  "satisfaction_rating": 9,
  "comments": "Very satisfied with service"
}

-- raw_data field (complete original record)
{
  "_id": 123456,
  "_uuid": "550e8400-e29b-41d4-a716-446655440000",
  "_submission_time": "2024-10-29T10:30:00.000Z",
  "_submitted_by": "surveyor_001",
  "all_original_fields": "preserved here"
}
```

### 3. ratings

Separated table for rating/scoring responses to enable efficient aggregation.

```sql
CREATE TABLE ratings (
    id                  SERIAL PRIMARY KEY,
    submission_id       INTEGER REFERENCES submissions(id),
    question_code       VARCHAR(255) NOT NULL,
    question_text       TEXT,
    rating_value        NUMERIC(5,2) NOT NULL,
    rating_scale_min    INTEGER,
    rating_scale_max    INTEGER,
    category            VARCHAR(100)
);
```

**Purpose**: Optimized storage for numeric ratings and scores
**Benefits**:
- Fast aggregation queries (AVG, SUM, percentiles)
- Easy filtering by question or category
- Supports different rating scales

**Sample Data**:
```sql
INSERT INTO ratings VALUES 
(1, 1001, 'overall_satisfaction', 'Overall Satisfaction', 9.0, 1, 10, 'satisfaction'),
(2, 1001, 'service_quality', 'Service Quality Rating', 8.5, 1, 10, 'quality'),
(3, 1001, 'value_for_money', 'Value for Money', 7.0, 1, 10, 'value');
```

### 4. attachments

File attachments associated with survey submissions.

```sql
CREATE TABLE attachments (
    id              SERIAL PRIMARY KEY,
    submission_id   INTEGER REFERENCES submissions(id),
    filename        VARCHAR(500) NOT NULL,
    mimetype        VARCHAR(100),
    file_size       INTEGER,
    s3_bucket       VARCHAR(255),
    s3_key          VARCHAR(1000),
    upload_date     TIMESTAMPTZ DEFAULT NOW()
);
```

**Purpose**: Tracks files uploaded with survey submissions
**Storage**: Files stored in S3, metadata in database

## Lookup and Reference Tables

These tables could be added for data normalization:

### countries
```sql
CREATE TABLE countries (
    code    VARCHAR(3) PRIMARY KEY,  -- ISO 3166-1 alpha-3
    name    VARCHAR(100) NOT NULL,
    region  VARCHAR(100)
);
```

### survey_types
```sql
CREATE TABLE survey_types (
    type_code    VARCHAR(50) PRIMARY KEY,
    description  VARCHAR(200),
    category     VARCHAR(100)
);
```

## Audit and Logging Tables

### 5. processing_logs

Detailed processing logs for ETL pipeline monitoring.

```sql
CREATE TABLE processing_logs (
    id                  SERIAL PRIMARY KEY,
    log_id             UUID UNIQUE DEFAULT gen_random_uuid(),
    timestamp          TIMESTAMPTZ DEFAULT NOW(),
    level              VARCHAR(20) NOT NULL,  -- INFO, WARNING, ERROR
    event_type         VARCHAR(100) NOT NULL,
    message            TEXT NOT NULL,
    
    -- Context information
    request_id         VARCHAR(255),
    pipeline_id        VARCHAR(255),
    operation          VARCHAR(100),
    submission_id      INTEGER REFERENCES submissions(id),
    
    -- Performance metrics
    duration_seconds   FLOAT,
    records_processed  INTEGER,
    memory_usage_mb    FLOAT,
    
    -- Error details
    error_type         VARCHAR(100),
    error_code         VARCHAR(50),
    stack_trace        TEXT,
    
    -- Additional context as JSON
    context_data       JSONB
);
```

**Purpose**: Comprehensive logging for troubleshooting and monitoring
**Key Features**:
- Structured logging with consistent format
- Performance metrics tracking
- Error categorization and stack traces
- Flexible context data in JSON

### 6. data_quality_metrics

Aggregated data quality metrics for monitoring.

```sql
CREATE TABLE data_quality_metrics (
    id                      SERIAL PRIMARY KEY,
    metric_id              UUID UNIQUE DEFAULT gen_random_uuid(),
    timestamp              TIMESTAMPTZ DEFAULT NOW(),
    survey_id              VARCHAR(255) REFERENCES surveys(survey_id),
    
    -- Quality metrics
    total_submissions      INTEGER NOT NULL,
    valid_submissions      INTEGER NOT NULL,
    invalid_submissions    INTEGER NOT NULL,
    duplicate_submissions  INTEGER DEFAULT 0,
    
    -- Validation rates
    validation_success_rate FLOAT NOT NULL,
    completeness_rate      FLOAT,
    accuracy_rate          FLOAT,
    
    -- Processing metrics
    processing_duration_seconds FLOAT,
    pipeline_version       VARCHAR(50),
    
    -- Issue summary
    common_validation_errors JSONB,
    data_anomalies         JSONB
);
```

**Purpose**: Track data quality trends over time
**Use Cases**:
- Monitoring dashboard alerts
- Quality trend analysis
- Performance optimization

## Views for Analytics

### dashboard_summary_view

High-level metrics for main dashboard.

```sql
CREATE OR REPLACE VIEW dashboard_summary_view AS
SELECT 
    s.survey_id,
    s.title as survey_title,
    s.survey_type,
    COUNT(sub.id) as total_submissions,
    MAX(sub.submission_time) as latest_submission,
    MIN(sub.submission_time) as earliest_submission,
    AVG(r.rating_value) as avg_rating,
    COUNT(DISTINCT CONCAT(sub.country, '-', sub.state_province, '-', sub.city)) as geographic_coverage,
    AVG(sub.data_quality_score) as avg_quality_score,
    COUNT(DISTINCT sub.submitted_by) as unique_submitters
FROM surveys s
LEFT JOIN submissions sub ON s.survey_id = sub.survey_id
LEFT JOIN ratings r ON sub.id = r.submission_id
WHERE s.is_active = true
GROUP BY s.survey_id, s.title, s.survey_type;
```

### submission_trends_view

Time-series data for trend analysis.

```sql
CREATE OR REPLACE VIEW submission_trends_view AS
SELECT 
    survey_id,
    DATE_TRUNC('day', submission_time) as submission_date,
    COUNT(*) as daily_submissions,
    AVG(duration_minutes) as avg_duration,
    COUNT(DISTINCT submitted_by) as unique_submitters,
    AVG(data_quality_score) as avg_quality_score
FROM submissions
WHERE submission_time >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY survey_id, DATE_TRUNC('day', submission_time)
ORDER BY submission_date DESC;
```

### geographic_distribution_view

Geographic analysis for location-based insights.

```sql
CREATE OR REPLACE VIEW geographic_distribution_view AS
SELECT 
    survey_id,
    country,
    state_province,
    city,
    COUNT(*) as submission_count,
    AVG(latitude) as avg_latitude,
    AVG(longitude) as avg_longitude,
    AVG(data_quality_score) as avg_quality_score,
    COUNT(DISTINCT submitted_by) as unique_submitters
FROM submissions
WHERE country IS NOT NULL
GROUP BY survey_id, country, state_province, city
HAVING COUNT(*) >= 5;
```

### demographics_analysis_view

Demographic breakdown for population analysis.

```sql
CREATE OR REPLACE VIEW demographics_analysis_view AS
SELECT 
    survey_id,
    age,
    gender,
    education_level,
    income_range,
    COUNT(*) as response_count,
    AVG(data_quality_score) as avg_quality_score,
    -- Age groups for easier analysis
    CASE 
        WHEN age < 18 THEN 'Under 18'
        WHEN age BETWEEN 18 AND 24 THEN '18-24'
        WHEN age BETWEEN 25 AND 34 THEN '25-34'
        WHEN age BETWEEN 35 AND 44 THEN '35-44'
        WHEN age BETWEEN 45 AND 54 THEN '45-54'
        WHEN age BETWEEN 55 AND 64 THEN '55-64'
        WHEN age >= 65 THEN '65+'
        ELSE 'Unknown'
    END as age_group
FROM submissions
WHERE age IS NOT NULL OR gender IS NOT NULL OR education_level IS NOT NULL
GROUP BY survey_id, age, gender, education_level, income_range;
```

## Indexes and Performance

### Primary Indexes

```sql
-- Core performance indexes
CREATE INDEX idx_submissions_survey_time ON submissions (survey_id, submission_time);
CREATE INDEX idx_submissions_location ON submissions (country, state_province, city);
CREATE INDEX idx_submissions_demographics ON submissions (age, gender, education_level);
CREATE INDEX idx_submissions_geolocation ON submissions (latitude, longitude);

-- Rating aggregation indexes
CREATE INDEX idx_ratings_question_value ON ratings (question_code, rating_value);
CREATE INDEX idx_ratings_category_value ON ratings (category, rating_value);
CREATE INDEX idx_ratings_submission_question ON ratings (submission_id, question_code);

-- Logging and monitoring indexes
CREATE INDEX idx_logs_timestamp_level ON processing_logs (timestamp, level);
CREATE INDEX idx_logs_event_operation ON processing_logs (event_type, operation);
CREATE INDEX idx_logs_request_pipeline ON processing_logs (request_id, pipeline_id);

-- Quality metrics indexes
CREATE INDEX idx_quality_survey_timestamp ON data_quality_metrics (survey_id, timestamp);
CREATE INDEX idx_quality_success_rate ON data_quality_metrics (validation_success_rate);
```

### Composite Indexes for Common Queries

```sql
-- Dashboard queries
CREATE INDEX idx_submissions_dashboard ON submissions (survey_id, submission_time, data_quality_score);

-- Geographic analysis
CREATE INDEX idx_submissions_geo_analysis ON submissions (country, state_province, submission_time);

-- Demographics analysis
CREATE INDEX idx_submissions_demo_analysis ON submissions (survey_id, age, gender, submission_time);
```

### Partial Indexes

```sql
-- Recent submissions (last year)
CREATE INDEX idx_submissions_recent ON submissions (submission_time, survey_id) 
WHERE submission_time >= CURRENT_DATE - INTERVAL '1 year';

-- Error logs only
CREATE INDEX idx_logs_errors ON processing_logs (timestamp, event_type) 
WHERE level IN ('ERROR', 'WARNING');

-- Active surveys only
CREATE INDEX idx_surveys_active ON surveys (survey_type, created_date) 
WHERE is_active = true;
```

## Data Types and Constraints

### Key Constraints

```sql
-- Survey constraints
ALTER TABLE surveys ADD CONSTRAINT chk_survey_type 
CHECK (survey_type IN ('health', 'education', 'agriculture', 'economic', 'social', 'environmental', 'other'));

-- Submission constraints
ALTER TABLE submissions ADD CONSTRAINT chk_latitude 
CHECK (latitude >= -90 AND latitude <= 90);

ALTER TABLE submissions ADD CONSTRAINT chk_longitude 
CHECK (longitude >= -180 AND longitude <= 180);

ALTER TABLE submissions ADD CONSTRAINT chk_quality_score 
CHECK (data_quality_score >= 0 AND data_quality_score <= 100);

ALTER TABLE submissions ADD CONSTRAINT chk_age 
CHECK (age >= 0 AND age <= 150);

-- Rating constraints
ALTER TABLE ratings ADD CONSTRAINT chk_rating_value 
CHECK (rating_value >= rating_scale_min AND rating_value <= rating_scale_max);
```

### JSONB Field Validation

```sql
-- Ensure responses field is valid JSON object
ALTER TABLE submissions ADD CONSTRAINT chk_responses_json 
CHECK (jsonb_typeof(responses) = 'object' OR responses IS NULL);

-- Ensure raw_data has required Kobo fields
ALTER TABLE submissions ADD CONSTRAINT chk_raw_data_kobo 
CHECK (raw_data ? '_id' AND raw_data ? '_uuid' OR raw_data IS NULL);
```

## Relationships

### Entity Relationship Diagram

```
surveys (1) ----< submissions (1) ----< ratings (*)
   |                    |
   |                    +----< attachments (*)
   |                    |
   |                    +----< processing_logs (*)
   |
   +----< data_quality_metrics (*)
```

### Foreign Key Constraints

```sql
-- Explicit foreign key definitions
ALTER TABLE submissions 
ADD CONSTRAINT fk_submissions_survey 
FOREIGN KEY (survey_id) REFERENCES surveys(survey_id) 
ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE ratings 
ADD CONSTRAINT fk_ratings_submission 
FOREIGN KEY (submission_id) REFERENCES submissions(id) 
ON DELETE CASCADE;

ALTER TABLE attachments 
ADD CONSTRAINT fk_attachments_submission 
FOREIGN KEY (submission_id) REFERENCES submissions(id) 
ON DELETE CASCADE;

ALTER TABLE processing_logs 
ADD CONSTRAINT fk_logs_submission 
FOREIGN KEY (submission_id) REFERENCES submissions(id) 
ON DELETE SET NULL;

ALTER TABLE data_quality_metrics 
ADD CONSTRAINT fk_quality_survey 
FOREIGN KEY (survey_id) REFERENCES surveys(survey_id) 
ON DELETE CASCADE;
```

## Sample Queries

### Common Analytics Queries

#### 1. Survey Overview Dashboard
```sql
SELECT * FROM dashboard_summary_view 
ORDER BY total_submissions DESC;
```

#### 2. Monthly Submission Trends
```sql
SELECT 
    DATE_TRUNC('month', submission_time) as month,
    COUNT(*) as submissions,
    AVG(data_quality_score) as avg_quality
FROM submissions 
WHERE submission_time >= CURRENT_DATE - INTERVAL '12 months'
GROUP BY DATE_TRUNC('month', submission_time)
ORDER BY month;
```

#### 3. Top Performing Regions
```sql
SELECT 
    country,
    state_province,
    COUNT(*) as total_submissions,
    AVG(r.rating_value) as avg_rating,
    AVG(s.data_quality_score) as avg_quality
FROM submissions s
JOIN ratings r ON s.id = r.submission_id
WHERE r.category = 'satisfaction'
GROUP BY country, state_province
HAVING COUNT(*) >= 10
ORDER BY avg_rating DESC
LIMIT 20;
```

#### 4. Data Quality Analysis
```sql
SELECT 
    survey_id,
    COUNT(*) as total_submissions,
    AVG(data_quality_score) as avg_quality,
    COUNT(*) FILTER (WHERE data_quality_score >= 90) as high_quality,
    COUNT(*) FILTER (WHERE data_quality_score < 70) as low_quality
FROM submissions
GROUP BY survey_id
ORDER BY avg_quality DESC;
```

#### 5. Demographics Breakdown
```sql
SELECT 
    gender,
    age_group,
    education_level,
    COUNT(*) as count,
    AVG(r.rating_value) as avg_satisfaction
FROM demographics_analysis_view d
JOIN ratings r ON d.survey_id = 'health_survey_2024'
WHERE r.question_code = 'overall_satisfaction'
GROUP BY gender, age_group, education_level
ORDER BY count DESC;
```

### Performance Monitoring Queries

#### 1. Processing Performance
```sql
SELECT 
    DATE_TRUNC('hour', timestamp) as hour,
    AVG(duration_seconds) as avg_duration,
    MAX(duration_seconds) as max_duration,
    SUM(records_processed) as total_processed
FROM processing_logs
WHERE event_type = 'etl_batch_processing'
AND timestamp >= NOW() - INTERVAL '24 hours'
GROUP BY DATE_TRUNC('hour', timestamp)
ORDER BY hour;
```

#### 2. Error Analysis
```sql
SELECT 
    error_type,
    COUNT(*) as error_count,
    COUNT(DISTINCT request_id) as unique_requests
FROM processing_logs
WHERE level = 'ERROR'
AND timestamp >= NOW() - INTERVAL '7 days'
GROUP BY error_type
ORDER BY error_count DESC;
```

#### 3. Data Quality Trends
```sql
SELECT 
    DATE_TRUNC('day', timestamp) as date,
    survey_id,
    AVG(validation_success_rate) as avg_success_rate,
    AVG(completeness_rate) as avg_completeness
FROM data_quality_metrics
WHERE timestamp >= NOW() - INTERVAL '30 days'
GROUP BY DATE_TRUNC('day', timestamp), survey_id
ORDER BY date DESC, survey_id;
```

---

This comprehensive schema documentation provides all the information needed to understand, query, and maintain the Kobo Toolkit data pipeline database.