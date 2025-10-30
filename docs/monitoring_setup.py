# Custom CloudWatch Dashboard for PostgreSQL Monitoring

import boto3
import json

def create_rds_dashboard(db_instance_id, region='us-east-1'):
    """Create comprehensive CloudWatch dashboard for RDS PostgreSQL."""
    
    cloudwatch = boto3.client('cloudwatch', region_name=region)
    
    dashboard_body = {
        "widgets": [
            {
                "type": "metric",
                "properties": {
                    "metrics": [
                        ["AWS/RDS", "CPUUtilization", "DBInstanceIdentifier", db_instance_id],
                        [".", "DatabaseConnections", ".", "."],
                        [".", "FreeableMemory", ".", "."]
                    ],
                    "period": 300,
                    "stat": "Average",
                    "region": region,
                    "title": "Database Performance"
                }
            },
            {
                "type": "metric", 
                "properties": {
                    "metrics": [
                        ["AWS/RDS", "ReadIOPS", "DBInstanceIdentifier", db_instance_id],
                        [".", "WriteIOPS", ".", "."],
                        [".", "ReadLatency", ".", "."],
                        [".", "WriteLatency", ".", "."]
                    ],
                    "period": 300,
                    "stat": "Average",
                    "region": region,
                    "title": "I/O Performance"
                }
            },
            {
                "type": "metric",
                "properties": {
                    "metrics": [
                        ["AWS/RDS", "FreeStorageSpace", "DBInstanceIdentifier", db_instance_id],
                        [".", "SwapUsage", ".", "."]
                    ],
                    "period": 300,
                    "stat": "Average", 
                    "region": region,
                    "title": "Storage & Memory"
                }
            },
            {
                "type": "log",
                "properties": {
                    "query": f"""SOURCE '/aws/rds/instance/{db_instance_id}/postgresql' 
| fields @timestamp, @message
| filter @message like /ERROR/
| sort @timestamp desc
| limit 20""",
                    "region": region,
                    "title": "Recent Errors",
                    "view": "table"
                }
            }
        ]
    }
    
    try:
        response = cloudwatch.put_dashboard(
            DashboardName=f'{db_instance_id}-postgresql-dashboard',
            DashboardBody=json.dumps(dashboard_body)
        )
        print(f"Dashboard created: {response}")
        return True
    except Exception as e:
        print(f"Failed to create dashboard: {e}")
        return False

# Create alarms for critical metrics
def create_database_alarms(db_instance_id, sns_topic_arn, region='us-east-1'):
    """Create CloudWatch alarms for database monitoring."""
    
    cloudwatch = boto3.client('cloudwatch', region_name=region)
    
    alarms = [
        {
            'AlarmName': f'{db_instance_id}-cpu-high',
            'MetricName': 'CPUUtilization',
            'Threshold': 80.0,
            'ComparisonOperator': 'GreaterThanThreshold'
        },
        {
            'AlarmName': f'{db_instance_id}-connections-high', 
            'MetricName': 'DatabaseConnections',
            'Threshold': 150.0,
            'ComparisonOperator': 'GreaterThanThreshold'
        },
        {
            'AlarmName': f'{db_instance_id}-storage-low',
            'MetricName': 'FreeStorageSpace',
            'Threshold': 10000000000,  # 10GB in bytes
            'ComparisonOperator': 'LessThanThreshold'
        }
    ]
    
    for alarm_config in alarms:
        try:
            cloudwatch.put_metric_alarm(
                AlarmName=alarm_config['AlarmName'],
                ComparisonOperator=alarm_config['ComparisonOperator'],
                EvaluationPeriods=2,
                MetricName=alarm_config['MetricName'],
                Namespace='AWS/RDS',
                Period=300,
                Statistic='Average',
                Threshold=alarm_config['Threshold'],
                ActionsEnabled=True,
                AlarmActions=[sns_topic_arn],
                AlarmDescription=f'Alarm for {alarm_config["MetricName"]}',
                Dimensions=[
                    {
                        'Name': 'DBInstanceIdentifier',
                        'Value': db_instance_id
                    }
                ]
            )
            print(f"Created alarm: {alarm_config['AlarmName']}")
        except Exception as e:
            print(f"Failed to create alarm {alarm_config['AlarmName']}: {e}")

if __name__ == "__main__":
    # Example usage
    DB_INSTANCE_ID = "kobo-pipeline-prod"
    SNS_TOPIC_ARN = "arn:aws:sns:us-east-1:123456789012:database-alerts"
    
    create_rds_dashboard(DB_INSTANCE_ID)
    create_database_alarms(DB_INSTANCE_ID, SNS_TOPIC_ARN)