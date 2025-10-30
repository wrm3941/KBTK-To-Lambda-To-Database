# Hybrid Monitoring Strategy for Kobo Data Pipeline

## Recommended Approach: CloudWatch + Database Logging

### Use CloudWatch For:

#### 1. **Infrastructure & Performance Metrics**
```python
# Lambda performance monitoring
cloudwatch.put_metric_data(
    Namespace='KoboETL/Performance',
    MetricData=[
        {
            'MetricName': 'ProcessingDuration',
            'Value': duration_ms,
            'Unit': 'Milliseconds'
        },
        {
            'MetricName': 'MemoryUtilization',
            'Value': memory_used_mb,
            'Unit': 'Megabytes'
        }
    ]
)

# Database performance monitoring
cloudwatch.put_metric_data(
    Namespace='KoboETL/Database',
    MetricData=[
        {
            'MetricName': 'QueryExecutionTime',
            'Value': query_duration,
            'Unit': 'Milliseconds'
        },
        {
            'MetricName': 'ConnectionPoolUtilization',
            'Value': active_connections / max_connections * 100,
            'Unit': 'Percent'
        }
    ]
)
```

#### 2. **Real-Time Alerting**
```yaml
# Critical system health alerts
DataProcessingFailures:
  Type: AWS::CloudWatch::Alarm
  Properties:
    MetricName: ProcessingFailures
    Threshold: 3
    Period: 300
    EvaluationPeriods: 2
    ComparisonOperator: GreaterThanThreshold
    AlarmActions:
      - !Ref CriticalAlertsTopicArn

# Performance degradation alerts  
HighLatencyAlarm:
  Type: AWS::CloudWatch::Alarm
  Properties:
    MetricName: ProcessingDuration
    Statistic: Average
    Threshold: 30000  # 30 seconds
    ComparisonOperator: GreaterThanThreshold
```

#### 3. **Operational Dashboards**
```python
# Executive dashboard metrics
def emit_business_metrics(survey_stats):
    cloudwatch.put_metric_data(
        Namespace='KoboETL/Business',
        MetricData=[
            {
                'MetricName': 'SurveyCompletionRate',
                'Value': survey_stats['completion_rate'],
                'Unit': 'Percent'
            },
            {
                'MetricName': 'DataQualityScore',
                'Value': survey_stats['quality_score'],
                'Unit': 'Percent'
            },
            {
                'MetricName': 'ResponsesPerHour',
                'Value': survey_stats['responses_per_hour'],
                'Unit': 'Count/Second'
            }
        ]
    )
```

### Use Database Logging For:

#### 1. **Detailed Audit Trail**
```python
# Comprehensive processing logs for audit and debugging
class ProcessingLog:
    def __init__(self):
        self.session = get_db_session()
    
    def log_processing_event(self, event_data):
        log_entry = ProcessingLogEntry(
            timestamp=datetime.utcnow(),
            request_id=event_data['request_id'],
            survey_id=event_data['survey_id'],
            submission_id=event_data.get('submission_id'),
            event_type=event_data['event_type'],  # 'received', 'validated', 'transformed', 'stored'
            status=event_data['status'],  # 'success', 'warning', 'error'
            details=event_data.get('details', {}),
            processing_duration_ms=event_data.get('duration_ms'),
            records_processed=event_data.get('records_processed'),
            validation_errors=event_data.get('validation_errors', []),
            data_quality_score=event_data.get('quality_score'),
            error_message=event_data.get('error_message'),
            stack_trace=event_data.get('stack_trace')
        )
        self.session.add(log_entry)
        self.session.commit()
```

#### 2. **Business Intelligence & Analytics**
```sql
-- Complex business analytics queries
-- Survey completion trends by region
SELECT 
    s.region,
    DATE_TRUNC('day', pl.timestamp) as date,
    COUNT(CASE WHEN pl.event_type = 'completed' THEN 1 END) as completed_surveys,
    COUNT(CASE WHEN pl.event_type = 'abandoned' THEN 1 END) as abandoned_surveys,
    AVG(pl.data_quality_score) as avg_quality_score
FROM processing_logs pl
JOIN surveys s ON pl.survey_id = s.id
WHERE pl.timestamp >= NOW() - INTERVAL '30 days'
GROUP BY s.region, DATE_TRUNC('day', pl.timestamp)
ORDER BY date DESC, s.region;

-- Data quality analysis by question type
SELECT 
    sq.question_type,
    sq.question_text,
    COUNT(*) as total_responses,
    COUNT(CASE WHEN pl.validation_errors::text LIKE '%' || sq.question_id || '%' 
          THEN 1 END) as validation_failures,
    AVG(CASE WHEN pl.validation_errors::text NOT LIKE '%' || sq.question_id || '%' 
          THEN pl.data_quality_score END) as avg_quality_when_valid
FROM processing_logs pl
JOIN survey_questions sq ON pl.survey_id = sq.survey_id
WHERE pl.event_type = 'validated'
GROUP BY sq.question_type, sq.question_text
HAVING COUNT(*) > 100  -- Only questions with significant data
ORDER BY validation_failures DESC;
```

#### 3. **Detailed Error Analysis**
```python
# Rich error context for debugging
def log_validation_error(submission_data, validation_results):
    error_log = ValidationErrorLog(
        timestamp=datetime.utcnow(),
        submission_id=submission_data['id'],
        survey_id=submission_data['survey_id'],
        submitter_id=submission_data.get('submitter_id'),
        submission_timestamp=submission_data.get('timestamp'),
        raw_submission=submission_data,  # Full original data
        validation_rules_applied=validation_results['rules'],
        failed_validations=validation_results['failures'],
        field_level_errors=validation_results['field_errors'],
        suggested_corrections=validation_results['suggestions'],
        data_completeness_score=validation_results['completeness'],
        geographic_accuracy=validation_results.get('geo_accuracy'),
        duplicate_probability=validation_results.get('duplicate_score')
    )
    db.session.add(error_log)
    db.session.commit()
```

#### 4. **Historical Data Analysis**
```sql
-- Long-term trend analysis for Superset dashboards
CREATE VIEW survey_performance_trends AS
SELECT 
    DATE_TRUNC('week', timestamp) as week,
    survey_id,
    COUNT(*) as total_submissions,
    AVG(processing_duration_ms) as avg_processing_time,
    AVG(data_quality_score) as avg_quality_score,
    COUNT(CASE WHEN status = 'error' THEN 1 END) as error_count,
    PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY processing_duration_ms) as p95_processing_time,
    COUNT(DISTINCT submitter_id) as unique_submitters,
    AVG(ARRAY_LENGTH(validation_errors, 1)) as avg_validation_errors
FROM processing_logs
WHERE event_type = 'completed'
GROUP BY DATE_TRUNC('week', timestamp), survey_id;
```

### Implementation Strategy

#### 1. **Dual Logging in Lambda Handler**
```python
def lambda_handler(event, context):
    start_time = time.time()
    request_id = context.aws_request_id
    
    # Initialize both logging systems
    cloudwatch_logger = CloudWatchLogger()
    db_logger = DatabaseLogger()
    
    try:
        # Process the data
        result = process_kobo_data(event, context)
        
        processing_duration = (time.time() - start_time) * 1000
        
        # CloudWatch: Real-time metrics for monitoring
        cloudwatch_logger.emit_metrics({
            'ProcessingDuration': processing_duration,
            'RecordsProcessed': result['records_processed'],
            'DataQualityScore': result['quality_score']
        })
        
        # Database: Detailed audit trail
        db_logger.log_processing_event({
            'request_id': request_id,
            'event_type': 'completed',
            'status': 'success',
            'duration_ms': processing_duration,
            'details': result,
            'records_processed': result['records_processed'],
            'quality_score': result['quality_score']
        })
        
        return create_success_response(result)
        
    except Exception as e:
        error_duration = (time.time() - start_time) * 1000
        
        # CloudWatch: Immediate alerting
        cloudwatch_logger.emit_error_metrics(str(e), error_duration)
        
        # Database: Detailed error context
        db_logger.log_processing_event({
            'request_id': request_id,
            'event_type': 'failed',
            'status': 'error',
            'duration_ms': error_duration,
            'error_message': str(e),
            'stack_trace': traceback.format_exc(),
            'input_data': event  # For debugging
        })
        
        return create_error_response(str(e), request_id)
```

#### 2. **Cost Optimization**
```python
# Intelligent metric emission to control CloudWatch costs
class SmartMetricsEmitter:
    def __init__(self):
        self.metric_buffer = []
        self.last_emit_time = time.time()
        self.emit_interval = 60  # Emit every minute
        
    def add_metric(self, metric_data):
        self.metric_buffer.append(metric_data)
        
        # Emit in batches to reduce API calls
        if (time.time() - self.last_emit_time) > self.emit_interval:
            self.emit_batch()
    
    def emit_batch(self):
        if self.metric_buffer:
            # CloudWatch supports up to 20 metrics per API call
            for i in range(0, len(self.metric_buffer), 20):
                batch = self.metric_buffer[i:i+20]
                cloudwatch.put_metric_data(
                    Namespace='KoboETL/Processing',
                    MetricData=batch
                )
            
            self.metric_buffer = []
            self.last_emit_time = time.time()
```

### Summary: What You Lose Without CloudWatch

❌ **Immediate Alerting**: No real-time notifications for system failures
❌ **AWS Integration**: No correlation with RDS, Lambda, API Gateway metrics  
❌ **Zero-Config Monitoring**: Must build custom dashboards and alerting
❌ **Operational Efficiency**: No built-in anomaly detection or scaling triggers
❌ **Cost Optimization**: Miss AWS recommendations based on usage patterns
❌ **Service Health**: No integration with AWS service health dashboards
❌ **Performance Insights**: No automatic correlation of infrastructure metrics

### Recommended Hybrid Approach

✅ **CloudWatch**: Infrastructure monitoring, real-time alerting, AWS integration
✅ **Database**: Detailed audit trails, business analytics, historical analysis
✅ **Cost Effective**: Selective metric emission, batch processing
✅ **Complete Visibility**: Real-time operations + deep business insights

This gives you the best of both worlds - immediate operational awareness through CloudWatch and rich business intelligence through your PostgreSQL logs.