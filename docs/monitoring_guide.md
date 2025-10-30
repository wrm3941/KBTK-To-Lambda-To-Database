# Documentation for CloudWatch Monitoring and Alerting

## CloudWatch Dashboards and Monitoring Setup

This document provides comprehensive instructions for setting up CloudWatch monitoring, custom dashboards, and alerting for the Kobo Toolkit data pipeline.

## Overview

The monitoring system provides:

- **Real-time Performance Metrics**: Lambda execution time, memory usage, error rates
- **ETL Process Monitoring**: Data quality scores, processing volumes, transformation success rates
- **Database Performance**: Connection pool metrics, query performance, storage utilization
- **Custom Business Metrics**: Survey completion rates, data freshness, processing latency
- **Automated Alerting**: Critical error notifications, performance degradation alerts, capacity warnings

## CloudWatch Dashboard Configuration

### 1. Lambda Function Metrics Dashboard

#### Key Metrics to Monitor

```json
{
  "widgets": [
    {
      "type": "metric",
      "properties": {
        "metrics": [
          ["AWS/Lambda", "Duration", "FunctionName", "kobo-data-processor"],
          [".", "Invocations", ".", "."],
          [".", "Errors", ".", "."],
          [".", "Throttles", ".", "."],
          [".", "ConcurrentExecutions", ".", "."]
        ],
        "period": 300,
        "stat": "Average",
        "region": "us-east-1",
        "title": "Lambda Performance Metrics"
      }
    }
  ]
}
```

#### Memory and Performance

```json
{
  "type": "metric",
  "properties": {
    "metrics": [
      ["AWS/Lambda", "Duration", "FunctionName", "kobo-data-processor"],
      [".", "MemoryUtilization", ".", "."]
    ],
    "period": 300,
    "stat": "Max",
    "title": "Lambda Resource Utilization",
    "yAxis": {
      "left": {
        "min": 0
      }
    }
  }
}
```

### 2. Custom ETL Metrics Dashboard

#### Data Quality Metrics

```python
# Custom CloudWatch metrics emitted by the ETL processor
import boto3

cloudwatch = boto3.client('cloudwatch')

def emit_custom_metrics(processing_stats):
    """Emit custom metrics to CloudWatch"""
    
    # Data quality metrics
    cloudwatch.put_metric_data(
        Namespace='KoboETL/DataQuality',
        MetricData=[
            {
                'MetricName': 'DataQualityScore',
                'Value': processing_stats['quality_score'],
                'Unit': 'Percent',
                'Dimensions': [
                    {
                        'Name': 'SurveyId',
                        'Value': str(processing_stats['survey_id'])
                    }
                ]
            },
            {
                'MetricName': 'RecordsProcessed',
                'Value': processing_stats['records_processed'],
                'Unit': 'Count'
            },
            {
                'MetricName': 'ProcessingDuration',
                'Value': processing_stats['duration_ms'],
                'Unit': 'Milliseconds'
            },
            {
                'MetricName': 'ValidationErrors',
                'Value': processing_stats['validation_errors'],
                'Unit': 'Count'
            }
        ]
    )
```

#### Dashboard Widget Configuration

```json
{
  "type": "metric",
  "properties": {
    "metrics": [
      ["KoboETL/DataQuality", "DataQualityScore"],
      [".", "RecordsProcessed"],
      [".", "ValidationErrors"]
    ],
    "period": 300,
    "stat": "Average",
    "title": "ETL Data Quality Metrics",
    "view": "timeSeries"
  }
}
```

### 3. Database Performance Dashboard

#### RDS Metrics

```json
{
  "type": "metric",
  "properties": {
    "metrics": [
      ["AWS/RDS", "DatabaseConnections", "DBInstanceIdentifier", "kobo-postgres"],
      [".", "CPUUtilization", ".", "."],
      [".", "FreeableMemory", ".", "."],
      [".", "ReadLatency", ".", "."],
      [".", "WriteLatency", ".", "."]
    ],
    "period": 300,
    "stat": "Average",
    "title": "Database Performance Metrics"
  }
}
```

#### Custom Database Metrics

```python
def emit_database_metrics(db_stats):
    """Emit custom database performance metrics"""
    
    cloudwatch.put_metric_data(
        Namespace='KoboETL/Database',
        MetricData=[
            {
                'MetricName': 'ConnectionPoolSize',
                'Value': db_stats['pool_size'],
                'Unit': 'Count'
            },
            {
                'MetricName': 'ActiveConnections',
                'Value': db_stats['active_connections'],
                'Unit': 'Count'
            },
            {
                'MetricName': 'QueryExecutionTime',
                'Value': db_stats['avg_query_time'],
                'Unit': 'Milliseconds'
            },
            {
                'MetricName': 'TableSize',
                'Value': db_stats['table_size_mb'],
                'Unit': 'Megabytes',
                'Dimensions': [
                    {
                        'Name': 'TableName',
                        'Value': db_stats['table_name']
                    }
                ]
            }
        ]
    )
```

## CloudWatch Alarms Configuration

### 1. Critical Error Alerts

#### Lambda Function Errors

```yaml
# CloudFormation template for Lambda error alarm
LambdaErrorAlarm:
  Type: AWS::CloudWatch::Alarm
  Properties:
    AlarmName: kobo-processor-errors
    AlarmDescription: Alert when Lambda function errors exceed threshold
    MetricName: Errors
    Namespace: AWS/Lambda
    Statistic: Sum
    Period: 300
    EvaluationPeriods: 2
    Threshold: 5
    ComparisonOperator: GreaterThanThreshold
    Dimensions:
      - Name: FunctionName
        Value: !Ref KoboDataProcessorFunction
    AlarmActions:
      - !Ref SNSTopicArn
```

#### Database Connection Failures

```yaml
DatabaseConnectionAlarm:
  Type: AWS::CloudWatch::Alarm
  Properties:
    AlarmName: kobo-database-connection-failures
    AlarmDescription: Alert when database connections fail
    MetricName: DatabaseConnections
    Namespace: AWS/RDS
    Statistic: Average
    Period: 300
    EvaluationPeriods: 3
    Threshold: 80
    ComparisonOperator: GreaterThanThreshold
    Dimensions:
      - Name: DBInstanceIdentifier
        Value: !Ref DatabaseInstance
```

### 2. Performance Degradation Alerts

#### Lambda Duration Alert

```yaml
LambdaDurationAlarm:
  Type: AWS::CloudWatch::Alarm
  Properties:
    AlarmName: kobo-processor-duration
    AlarmDescription: Alert when Lambda execution time is high
    MetricName: Duration
    Namespace: AWS/Lambda
    Statistic: Average
    Period: 300
    EvaluationPeriods: 3
    Threshold: 30000  # 30 seconds
    ComparisonOperator: GreaterThanThreshold
    Dimensions:
      - Name: FunctionName
        Value: !Ref KoboDataProcessorFunction
```

#### Data Quality Alert

```yaml
DataQualityAlarm:
  Type: AWS::CloudWatch::Alarm
  Properties:
    AlarmName: kobo-data-quality-degradation
    AlarmDescription: Alert when data quality score drops
    MetricName: DataQualityScore
    Namespace: KoboETL/DataQuality
    Statistic: Average
    Period: 900
    EvaluationPeriods: 2
    Threshold: 85
    ComparisonOperator: LessThanThreshold
```

### 3. Capacity and Resource Alerts

#### Memory Utilization

```yaml
MemoryUtilizationAlarm:
  Type: AWS::CloudWatch::Alarm
  Properties:
    AlarmName: kobo-processor-memory
    AlarmDescription: Alert when Lambda memory usage is high
    MetricName: MemoryUtilization
    Namespace: AWS/Lambda
    Statistic: Maximum
    Period: 300
    EvaluationPeriods: 2
    Threshold: 85
    ComparisonOperator: GreaterThanThreshold
```

## Log Insights Queries

### 1. ETL Performance Analysis

```sql
-- Query to analyze ETL processing performance
fields @timestamp, @message, processing_duration, records_processed, data_quality_score
| filter @message like /ETL processing completed/
| stats avg(processing_duration) as avg_duration, 
        avg(records_processed) as avg_records,
        avg(data_quality_score) as avg_quality
  by bin(5m)
```

### 2. Error Analysis

```sql
-- Query to analyze error patterns
fields @timestamp, @message, error_type, survey_id
| filter @message like /ERROR/
| stats count() as error_count by error_type, survey_id
| sort error_count desc
```

### 3. Data Validation Issues

```sql
-- Query to track data validation issues
fields @timestamp, validation_errors, validation_details
| filter validation_errors > 0
| stats sum(validation_errors) as total_errors by bin(1h)
```

## Automated Monitoring Setup

### 1. CloudWatch Dashboard Creation Script

```python
#!/usr/bin/env python3
"""
Script to create CloudWatch dashboard for Kobo ETL monitoring
"""

import boto3
import json

def create_kobo_etl_dashboard():
    """Create comprehensive CloudWatch dashboard"""
    
    cloudwatch = boto3.client('cloudwatch')
    
    dashboard_body = {
        "widgets": [
            {
                "type": "metric",
                "x": 0,
                "y": 0,
                "width": 12,
                "height": 6,
                "properties": {
                    "metrics": [
                        ["AWS/Lambda", "Duration", "FunctionName", "kobo-data-processor"],
                        [".", "Invocations", ".", "."],
                        [".", "Errors", ".", "."]
                    ],
                    "period": 300,
                    "stat": "Average",
                    "region": "us-east-1",
                    "title": "Lambda Performance"
                }
            },
            {
                "type": "metric",
                "x": 12,
                "y": 0,
                "width": 12,
                "height": 6,
                "properties": {
                    "metrics": [
                        ["KoboETL/DataQuality", "DataQualityScore"],
                        [".", "RecordsProcessed"],
                        [".", "ValidationErrors"]
                    ],
                    "period": 300,
                    "stat": "Average",
                    "title": "ETL Data Quality"
                }
            },
            {
                "type": "log",
                "x": 0,
                "y": 6,
                "width": 24,
                "height": 6,
                "properties": {
                    "query": "SOURCE '/aws/lambda/kobo-data-processor'\n| fields @timestamp, @message\n| filter @message like /ERROR/\n| sort @timestamp desc\n| limit 20",
                    "region": "us-east-1",
                    "title": "Recent Errors"
                }
            }
        ]
    }
    
    response = cloudwatch.put_dashboard(
        DashboardName='KoboETL-Monitoring',
        DashboardBody=json.dumps(dashboard_body)
    )
    
    print(f"Dashboard created: {response['DashboardArn']}")

if __name__ == "__main__":
    create_kobo_etl_dashboard()
```

### 2. Alarm Setup Script

```python
#!/usr/bin/env python3
"""
Script to create CloudWatch alarms for Kobo ETL monitoring
"""

import boto3

def create_kobo_etl_alarms(sns_topic_arn, function_name):
    """Create comprehensive CloudWatch alarms"""
    
    cloudwatch = boto3.client('cloudwatch')
    
    alarms = [
        {
            'AlarmName': 'kobo-processor-errors',
            'AlarmDescription': 'Lambda function errors',
            'MetricName': 'Errors',
            'Namespace': 'AWS/Lambda',
            'Statistic': 'Sum',
            'Period': 300,
            'EvaluationPeriods': 2,
            'Threshold': 5.0,
            'ComparisonOperator': 'GreaterThanThreshold',
            'Dimensions': [
                {
                    'Name': 'FunctionName',
                    'Value': function_name
                }
            ]
        },
        {
            'AlarmName': 'kobo-processor-duration',
            'AlarmDescription': 'Lambda execution duration',
            'MetricName': 'Duration',
            'Namespace': 'AWS/Lambda',
            'Statistic': 'Average',
            'Period': 300,
            'EvaluationPeriods': 3,
            'Threshold': 30000.0,
            'ComparisonOperator': 'GreaterThanThreshold',
            'Dimensions': [
                {
                    'Name': 'FunctionName',
                    'Value': function_name
                }
            ]
        },
        {
            'AlarmName': 'kobo-data-quality',
            'AlarmDescription': 'Data quality score degradation',
            'MetricName': 'DataQualityScore',
            'Namespace': 'KoboETL/DataQuality',
            'Statistic': 'Average',
            'Period': 900,
            'EvaluationPeriods': 2,
            'Threshold': 85.0,
            'ComparisonOperator': 'LessThanThreshold'
        }
    ]
    
    for alarm_config in alarms:
        alarm_config['AlarmActions'] = [sns_topic_arn]
        cloudwatch.put_metric_alarm(**alarm_config)
        print(f"Created alarm: {alarm_config['AlarmName']}")

if __name__ == "__main__":
    # Update these values for your environment
    SNS_TOPIC_ARN = "arn:aws:sns:us-east-1:123456789012:kobo-alerts"
    FUNCTION_NAME = "kobo-data-processor"
    
    create_kobo_etl_alarms(SNS_TOPIC_ARN, FUNCTION_NAME)
```

## Monitoring Best Practices

### 1. Metric Collection Strategy

- **High Frequency Metrics**: Collect Lambda and database metrics every 1-5 minutes
- **Business Metrics**: Collect data quality and processing metrics every 15 minutes
- **Cost Optimization**: Use appropriate retention periods (1 day for detailed, 15 months for aggregated)

### 2. Alert Configuration

- **Escalation Levels**: Info → Warning → Critical with different notification channels
- **Alert Fatigue Prevention**: Use composite alarms and anomaly detection
- **Maintenance Windows**: Configure alarm suppression during deployments

### 3. Dashboard Design

- **Executive Summary**: High-level KPIs and health indicators
- **Operational Details**: Technical metrics for troubleshooting
- **Trend Analysis**: Historical data and capacity planning metrics

## Integration with Lambda Function

### 1. Enhanced Logging for Monitoring

```python
# Enhanced logging in lambda_handler.py
import time
import boto3
from src.utils.logger import get_logger

logger = get_logger(__name__)
cloudwatch = boto3.client('cloudwatch')

def lambda_handler(event, context):
    """Enhanced Lambda handler with comprehensive monitoring"""
    
    start_time = time.time()
    request_id = context.aws_request_id
    
    # Initialize metrics
    metrics = {
        'records_processed': 0,
        'validation_errors': 0,
        'data_quality_score': 0,
        'processing_duration': 0
    }
    
    try:
        logger.info("Lambda invocation started", 
                   extra={'request_id': request_id})
        
        # Process data
        result = process_kobo_data(event, context)
        
        # Update metrics
        metrics.update(result.get('metrics', {}))
        
        # Calculate processing duration
        processing_duration = (time.time() - start_time) * 1000
        metrics['processing_duration'] = processing_duration
        
        # Emit custom metrics
        emit_processing_metrics(metrics, request_id)
        
        logger.info("Lambda invocation completed successfully",
                   extra={
                       'request_id': request_id,
                       'duration_ms': processing_duration,
                       'metrics': metrics
                   })
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Data processed successfully',
                'metrics': metrics
            })
        }
        
    except Exception as e:
        error_duration = (time.time() - start_time) * 1000
        
        # Emit error metrics
        emit_error_metrics(str(e), request_id, error_duration)
        
        logger.error("Lambda invocation failed",
                    extra={
                        'request_id': request_id,
                        'error': str(e),
                        'duration_ms': error_duration
                    })
        
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Processing failed',
                'request_id': request_id
            })
        }

def emit_processing_metrics(metrics, request_id):
    """Emit custom processing metrics to CloudWatch"""
    
    metric_data = []
    
    for metric_name, value in metrics.items():
        if isinstance(value, (int, float)):
            metric_data.append({
                'MetricName': metric_name.title().replace('_', ''),
                'Value': value,
                'Unit': get_metric_unit(metric_name),
                'Dimensions': [
                    {
                        'Name': 'RequestId',
                        'Value': request_id
                    }
                ]
            })
    
    if metric_data:
        cloudwatch.put_metric_data(
            Namespace='KoboETL/Processing',
            MetricData=metric_data
        )

def get_metric_unit(metric_name):
    """Get appropriate unit for metric"""
    unit_mapping = {
        'records_processed': 'Count',
        'validation_errors': 'Count',
        'data_quality_score': 'Percent',
        'processing_duration': 'Milliseconds'
    }
    return unit_mapping.get(metric_name, 'None')
```

## Troubleshooting Guide

### 1. Common Monitoring Issues

#### Missing Custom Metrics

```bash
# Check if custom metrics are being emitted
aws logs filter-log-events \
    --log-group-name /aws/lambda/kobo-data-processor \
    --filter-pattern "put_metric_data"
```

#### Dashboard Not Updating

```bash
# Check CloudWatch service status
aws cloudwatch describe-alarms --state-value ALARM

# Verify metric data availability
aws cloudwatch get-metric-statistics \
    --namespace "KoboETL/DataQuality" \
    --metric-name "DataQualityScore" \
    --start-time 2024-01-01T00:00:00Z \
    --end-time 2024-01-01T23:59:59Z \
    --period 3600 \
    --statistics Average
```

### 2. Performance Optimization

#### Reduce Monitoring Costs

```python
# Batch metric emissions to reduce API calls
def batch_emit_metrics(metrics_batch):
    """Emit metrics in batches to reduce costs"""
    
    MAX_METRICS_PER_REQUEST = 20
    
    for i in range(0, len(metrics_batch), MAX_METRICS_PER_REQUEST):
        batch = metrics_batch[i:i + MAX_METRICS_PER_REQUEST]
        
        cloudwatch.put_metric_data(
            Namespace='KoboETL/Processing',
            MetricData=batch
        )
```

#### Optimize Log Queries

```sql
-- Optimized log query for performance
fields @timestamp, @message
| filter @message like /ERROR/
| limit 100
| sort @timestamp desc
```

## Deployment Instructions

### 1. Deploy Monitoring Infrastructure

```bash
# Deploy CloudWatch resources
sam deploy \
    --template-file monitoring-template.yaml \
    --stack-name kobo-etl-monitoring \
    --parameter-overrides \
        FunctionName=kobo-data-processor \
        SNSTopicArn=arn:aws:sns:us-east-1:123456789012:kobo-alerts
```

### 2. Configure Dashboards

```bash
# Create dashboards using AWS CLI
python scripts/create_dashboard.py

# Create alarms
python scripts/create_alarms.py
```

### 3. Verify Monitoring Setup

```bash
# Test metric emission
python scripts/test_metrics.py

# Verify dashboard functionality
aws cloudwatch get-dashboard --dashboard-name KoboETL-Monitoring
```

This comprehensive monitoring setup ensures complete visibility into your Kobo Toolkit data pipeline performance, helping you maintain high availability and data quality standards.