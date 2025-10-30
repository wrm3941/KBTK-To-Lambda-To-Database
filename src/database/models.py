"""
Database models and schemas for the Kobo Toolkit data pipeline.
Defines PostgreSQL tables optimized for Apache Superset dashboard creation.
"""

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, JSON, 
    Numeric, Float, Index, ForeignKey, UniqueConstraint
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime, timezone
import uuid

Base = declarative_base()


class Survey(Base):
    """
    Main survey table containing survey metadata and configuration.
    One record per unique survey form.
    """
    __tablename__ = 'surveys'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    survey_id = Column(String(255), unique=True, nullable=False, index=True)
    form_id = Column(String(255), nullable=False, index=True)
    title = Column(String(500))
    description = Column(Text)
    survey_type = Column(String(100), index=True)
    version = Column(String(50))
    created_date = Column(DateTime(timezone=True), default=datetime.now(timezone.utc))
    updated_date = Column(DateTime(timezone=True), default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc))
    is_active = Column(Boolean, default=True, index=True)
    
    # Relationships
    submissions = relationship("Submission", back_populates="survey")
    
    __table_args__ = (
        Index('idx_survey_form_type', 'form_id', 'survey_type'),
    )


class Submission(Base):
    """
    Main submissions table containing individual survey responses.
    Optimized for dashboard queries and analytics.
    """
    __tablename__ = 'submissions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    submission_uuid = Column(UUID(as_uuid=True), unique=True, nullable=False, index=True)
    kobo_id = Column(Integer, unique=True, nullable=False, index=True)
    survey_id = Column(String(255), ForeignKey('surveys.survey_id'), nullable=False, index=True)
    
    # Submission metadata
    submission_time = Column(DateTime(timezone=True), nullable=False, index=True)
    submitted_by = Column(String(255), index=True)
    device_id = Column(String(255), index=True)
    status = Column(String(50), default='submitted', index=True)
    validation_status = Column(String(50), index=True)
    
    # Geographic information
    latitude = Column(Float)
    longitude = Column(Float)
    location_accuracy = Column(Float)
    
    # Timing information
    start_time = Column(DateTime(timezone=True))
    end_time = Column(DateTime(timezone=True))
    duration_minutes = Column(Integer)
    
    # Location data (normalized)
    region = Column(String(100), index=True)
    country = Column(String(100), index=True)
    state_province = Column(String(100), index=True)
    city = Column(String(100), index=True)
    
    # Demographics (commonly used for filtering)
    age = Column(Integer, index=True)
    gender = Column(String(50), index=True)
    education_level = Column(String(100), index=True)
    income_range = Column(String(100), index=True)
    
    # Survey responses (flexible JSON storage)
    responses = Column(JSONB)
    raw_data = Column(JSONB)  # Complete original data
    
    # Pipeline metadata
    processed_date = Column(DateTime(timezone=True), default=datetime.now(timezone.utc), index=True)
    processing_version = Column(String(50))
    data_quality_score = Column(Float)
    
    # Relationships
    survey = relationship("Survey", back_populates="submissions")
    attachments = relationship("Attachment", back_populates="submission")
    ratings = relationship("Rating", back_populates="submission")
    
    __table_args__ = (
        Index('idx_submission_time_survey', 'submission_time', 'survey_id'),
        Index('idx_submission_location', 'country', 'state_province', 'city'),
        Index('idx_submission_demographics', 'age', 'gender', 'education_level'),
        Index('idx_submission_geolocation', 'latitude', 'longitude'),
    )


class Rating(Base):
    """
    Separate table for rating/scoring responses to enable easy aggregation.
    Optimized for dashboard charts and KPI calculations.
    """
    __tablename__ = 'ratings'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    submission_id = Column(Integer, ForeignKey('submissions.id'), nullable=False, index=True)
    question_code = Column(String(255), nullable=False, index=True)
    question_text = Column(Text)
    rating_value = Column(Numeric(5, 2), nullable=False, index=True)
    rating_scale_min = Column(Integer)
    rating_scale_max = Column(Integer)
    category = Column(String(100), index=True)
    
    # Relationships
    submission = relationship("Submission", back_populates="ratings")
    
    __table_args__ = (
        Index('idx_rating_question_value', 'question_code', 'rating_value'),
        Index('idx_rating_category_value', 'category', 'rating_value'),
    )


class Attachment(Base):
    """
    File attachments associated with survey submissions.
    """
    __tablename__ = 'attachments'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    submission_id = Column(Integer, ForeignKey('submissions.id'), nullable=False, index=True)
    filename = Column(String(500), nullable=False)
    mimetype = Column(String(100))
    file_size = Column(Integer)
    s3_bucket = Column(String(255))
    s3_key = Column(String(1000))
    upload_date = Column(DateTime(timezone=True), default=datetime.now(timezone.utc))
    
    # Relationships
    submission = relationship("Submission", back_populates="attachments")


class ProcessingLog(Base):
    """
    Detailed processing logs for ETL pipeline monitoring and debugging.
    """
    __tablename__ = 'processing_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    log_id = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, index=True)
    timestamp = Column(DateTime(timezone=True), default=datetime.now(timezone.utc), index=True)
    level = Column(String(20), nullable=False, index=True)  # INFO, WARNING, ERROR
    event_type = Column(String(100), nullable=False, index=True)
    message = Column(Text, nullable=False)
    
    # Context information
    request_id = Column(String(255), index=True)
    pipeline_id = Column(String(255), index=True)
    operation = Column(String(100), index=True)
    submission_id = Column(Integer, ForeignKey('submissions.id'), index=True)
    
    # Performance metrics
    duration_seconds = Column(Float)
    records_processed = Column(Integer)
    memory_usage_mb = Column(Float)
    
    # Error details
    error_type = Column(String(100))
    error_code = Column(String(50))
    stack_trace = Column(Text)
    
    # Additional context as JSON
    context_data = Column(JSONB)
    
    __table_args__ = (
        Index('idx_log_timestamp_level', 'timestamp', 'level'),
        Index('idx_log_event_operation', 'event_type', 'operation'),
        Index('idx_log_request_pipeline', 'request_id', 'pipeline_id'),
    )


class DataQualityMetric(Base):
    """
    Data quality metrics for monitoring and dashboard alerting.
    """
    __tablename__ = 'data_quality_metrics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    metric_id = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, index=True)
    timestamp = Column(DateTime(timezone=True), default=datetime.now(timezone.utc), index=True)
    survey_id = Column(String(255), ForeignKey('surveys.survey_id'), nullable=False, index=True)
    
    # Quality metrics
    total_submissions = Column(Integer, nullable=False)
    valid_submissions = Column(Integer, nullable=False)
    invalid_submissions = Column(Integer, nullable=False)
    duplicate_submissions = Column(Integer, default=0)
    
    # Validation rates
    validation_success_rate = Column(Float, nullable=False, index=True)
    completeness_rate = Column(Float, index=True)
    accuracy_rate = Column(Float, index=True)
    
    # Processing metrics
    processing_duration_seconds = Column(Float)
    pipeline_version = Column(String(50))
    
    # Issue summary
    common_validation_errors = Column(JSONB)
    data_anomalies = Column(JSONB)
    
    __table_args__ = (
        Index('idx_quality_survey_timestamp', 'survey_id', 'timestamp'),
        Index('idx_quality_success_rate', 'validation_success_rate'),
    )


# Views for Apache Superset Dashboard Optimization

class DashboardSummaryView(Base):
    """
    Materialized view for high-level dashboard metrics.
    This would be created as a database view for performance.
    """
    __tablename__ = 'dashboard_summary_view'
    
    survey_id = Column(String(255), primary_key=True)
    survey_title = Column(String(500))
    survey_type = Column(String(100))
    total_submissions = Column(Integer)
    latest_submission = Column(DateTime(timezone=True))
    avg_rating = Column(Float)
    completion_rate = Column(Float)
    geographic_coverage = Column(Integer)  # Number of unique locations
    
    # This is a view, so we don't create it with SQLAlchemy


# Table creation SQL for views (to be executed separately)
DASHBOARD_VIEWS_SQL = """
-- Summary view for main dashboard
CREATE OR REPLACE VIEW dashboard_summary_view AS
SELECT 
    s.survey_id,
    s.title as survey_title,
    s.survey_type,
    COUNT(sub.id) as total_submissions,
    MAX(sub.submission_time) as latest_submission,
    AVG(r.rating_value) as avg_rating,
    (COUNT(sub.id)::float / NULLIF(
        (SELECT COUNT(*) FROM submissions sub2 WHERE sub2.survey_id = s.survey_id), 0
    )) * 100 as completion_rate,
    COUNT(DISTINCT CONCAT(sub.country, '-', sub.state_province, '-', sub.city)) as geographic_coverage
FROM surveys s
LEFT JOIN submissions sub ON s.survey_id = sub.survey_id
LEFT JOIN ratings r ON sub.id = r.submission_id
WHERE s.is_active = true
GROUP BY s.survey_id, s.title, s.survey_type;

-- Time series view for trends
CREATE OR REPLACE VIEW submission_trends_view AS
SELECT 
    survey_id,
    DATE_TRUNC('day', submission_time) as submission_date,
    COUNT(*) as daily_submissions,
    AVG(duration_minutes) as avg_duration,
    COUNT(DISTINCT submitted_by) as unique_submitters
FROM submissions
WHERE submission_time >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY survey_id, DATE_TRUNC('day', submission_time)
ORDER BY submission_date DESC;

-- Geographic distribution view
CREATE OR REPLACE VIEW geographic_distribution_view AS
SELECT 
    survey_id,
    country,
    state_province,
    city,
    COUNT(*) as submission_count,
    AVG(latitude) as avg_latitude,
    AVG(longitude) as avg_longitude,
    AVG(data_quality_score) as avg_quality_score
FROM submissions
WHERE country IS NOT NULL
GROUP BY survey_id, country, state_province, city
HAVING COUNT(*) >= 5;  -- Only show locations with meaningful data

-- Demographics analysis view
CREATE OR REPLACE VIEW demographics_analysis_view AS
SELECT 
    survey_id,
    age,
    gender,
    education_level,
    income_range,
    COUNT(*) as response_count,
    AVG(data_quality_score) as avg_quality_score
FROM submissions
WHERE age IS NOT NULL OR gender IS NOT NULL OR education_level IS NOT NULL
GROUP BY survey_id, age, gender, education_level, income_range;
"""

# Indexes for optimization
PERFORMANCE_INDEXES_SQL = """
-- Additional performance indexes for dashboard queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_submissions_time_partitioned 
    ON submissions (DATE_TRUNC('month', submission_time), survey_id);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ratings_aggregation 
    ON ratings (question_code, category) INCLUDE (rating_value);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_processing_logs_monitoring 
    ON processing_logs (timestamp, level, event_type) WHERE level IN ('ERROR', 'WARNING');

-- Partial indexes for active data
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_submissions_active_recent 
    ON submissions (submission_time, survey_id) 
    WHERE submission_time >= CURRENT_DATE - INTERVAL '1 year';
"""