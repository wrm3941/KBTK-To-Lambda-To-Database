#!/usr/bin/env python3
"""
CloudWatch Alarms Creation Script for Kobo ETL Monitoring

This script creates comprehensive CloudWatch alarms for monitoring
the Kobo Toolkit data pipeline health and performance.
"""

import boto3
import sys
from typing import List, Dict, Any

class KoboAlarmsCreator:
    """Creates and manages CloudWatch alarms for Kobo ETL monitoring"""
    
    def __init__(self, region: str = 'us-east-1'):
        """Initialize the alarms creator
        
        Args:
            region: AWS region for CloudWatch resources
        """
        self.cloudwatch = boto3.client('cloudwatch', region_name=region)
        self.region = region
    
    def create_all_alarms(self, function_name: str, sns_topic_arn: str, 
                         db_instance_id: str = 'kobo-postgres') -> List[str]:
        """Create all monitoring alarms
        
        Args:
            function_name: Name of the Lambda function
            sns_topic_arn: SNS topic ARN for notifications
            db_instance_id: RDS instance identifier
            
        Returns:
            List of created alarm ARNs
        """
        
        created_alarms = []
        
        # Lambda function alarms
        created_alarms.extend(self._create_lambda_alarms(function_name, sns_topic_arn))
        
        # Database alarms
        created_alarms.extend(self._create_database_alarms(db_instance_id, sns_topic_arn))
        
        # ETL process alarms
        created_alarms.extend(self._create_etl_alarms(sns_topic_arn))
        
        # Data quality alarms
        created_alarms.extend(self._create_data_quality_alarms(sns_topic_arn))
        
        return created_alarms
    
    def _create_lambda_alarms(self, function_name: str, sns_topic_arn: str) -> List[str]:
        """Create Lambda function monitoring alarms"""
        
        alarms = [
            {
                'AlarmName': f'{function_name}-errors',
                'AlarmDescription': 'Alert when Lambda function errors exceed threshold',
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
                ],
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': f'{function_name}-duration',
                'AlarmDescription': 'Alert when Lambda execution time is high',
                'MetricName': 'Duration',
                'Namespace': 'AWS/Lambda',
                'Statistic': 'Average',
                'Period': 300,
                'EvaluationPeriods': 3,
                'Threshold': 30000.0,  # 30 seconds
                'ComparisonOperator': 'GreaterThanThreshold',
                'Dimensions': [
                    {
                        'Name': 'FunctionName',
                        'Value': function_name
                    }
                ],
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': f'{function_name}-throttles',
                'AlarmDescription': 'Alert when Lambda function is throttled',
                'MetricName': 'Throttles',
                'Namespace': 'AWS/Lambda',
                'Statistic': 'Sum',
                'Period': 300,
                'EvaluationPeriods': 1,
                'Threshold': 1.0,
                'ComparisonOperator': 'GreaterThanOrEqualToThreshold',
                'Dimensions': [
                    {
                        'Name': 'FunctionName',
                        'Value': function_name
                    }
                ],
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': f'{function_name}-memory-utilization',
                'AlarmDescription': 'Alert when Lambda memory usage is high',
                'MetricName': 'MemoryUtilization',
                'Namespace': 'AWS/Lambda',
                'Statistic': 'Maximum',
                'Period': 300,
                'EvaluationPeriods': 2,
                'Threshold': 85.0,
                'ComparisonOperator': 'GreaterThanThreshold',
                'Dimensions': [
                    {
                        'Name': 'FunctionName',
                        'Value': function_name
                    }
                ],
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            }
        ]
        
        return self._create_alarms_batch(alarms)
    
    def _create_database_alarms(self, db_instance_id: str, sns_topic_arn: str) -> List[str]:
        """Create database monitoring alarms"""
        
        alarms = [
            {
                'AlarmName': f'{db_instance_id}-cpu-utilization',
                'AlarmDescription': 'Alert when database CPU usage is high',
                'MetricName': 'CPUUtilization',
                'Namespace': 'AWS/RDS',
                'Statistic': 'Average',
                'Period': 300,
                'EvaluationPeriods': 3,
                'Threshold': 80.0,
                'ComparisonOperator': 'GreaterThanThreshold',
                'Dimensions': [
                    {
                        'Name': 'DBInstanceIdentifier',
                        'Value': db_instance_id
                    }
                ],
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': f'{db_instance_id}-database-connections',
                'AlarmDescription': 'Alert when database connections are high',
                'MetricName': 'DatabaseConnections',
                'Namespace': 'AWS/RDS',
                'Statistic': 'Average',
                'Period': 300,
                'EvaluationPeriods': 2,
                'Threshold': 80.0,
                'ComparisonOperator': 'GreaterThanThreshold',
                'Dimensions': [
                    {
                        'Name': 'DBInstanceIdentifier',
                        'Value': db_instance_id
                    }
                ],
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': f'{db_instance_id}-freeable-memory',
                'AlarmDescription': 'Alert when database free memory is low',
                'MetricName': 'FreeableMemory',
                'Namespace': 'AWS/RDS',
                'Statistic': 'Average',
                'Period': 300,
                'EvaluationPeriods': 2,
                'Threshold': 268435456.0,  # 256 MB in bytes
                'ComparisonOperator': 'LessThanThreshold',
                'Dimensions': [
                    {
                        'Name': 'DBInstanceIdentifier',
                        'Value': db_instance_id
                    }
                ],
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': f'{db_instance_id}-read-latency',
                'AlarmDescription': 'Alert when database read latency is high',
                'MetricName': 'ReadLatency',
                'Namespace': 'AWS/RDS',
                'Statistic': 'Average',
                'Period': 300,
                'EvaluationPeriods': 3,
                'Threshold': 0.2,  # 200ms
                'ComparisonOperator': 'GreaterThanThreshold',
                'Dimensions': [
                    {
                        'Name': 'DBInstanceIdentifier',
                        'Value': db_instance_id
                    }
                ],
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            }
        ]
        
        return self._create_alarms_batch(alarms)
    
    def _create_etl_alarms(self, sns_topic_arn: str) -> List[str]:
        """Create ETL process monitoring alarms"""
        
        alarms = [
            {
                'AlarmName': 'kobo-etl-processing-failures',
                'AlarmDescription': 'Alert when ETL processing failures increase',
                'MetricName': 'ProcessingFailures',
                'Namespace': 'KoboETL/Processing',
                'Statistic': 'Sum',
                'Period': 900,
                'EvaluationPeriods': 2,
                'Threshold': 3.0,
                'ComparisonOperator': 'GreaterThanThreshold',
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': 'kobo-etl-validation-errors',
                'AlarmDescription': 'Alert when validation errors exceed threshold',
                'MetricName': 'ValidationErrors',
                'Namespace': 'KoboETL/Processing',
                'Statistic': 'Sum',
                'Period': 900,
                'EvaluationPeriods': 2,
                'Threshold': 10.0,
                'ComparisonOperator': 'GreaterThanThreshold',
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': 'kobo-etl-processing-duration',
                'AlarmDescription': 'Alert when ETL processing takes too long',
                'MetricName': 'ProcessingDuration',
                'Namespace': 'KoboETL/Processing',
                'Statistic': 'Average',
                'Period': 900,
                'EvaluationPeriods': 3,
                'Threshold': 60000.0,  # 60 seconds
                'ComparisonOperator': 'GreaterThanThreshold',
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': 'kobo-etl-low-throughput',
                'AlarmDescription': 'Alert when ETL throughput is unusually low',
                'MetricName': 'RecordsProcessed',
                'Namespace': 'KoboETL/Processing',
                'Statistic': 'Sum',
                'Period': 3600,
                'EvaluationPeriods': 2,
                'Threshold': 10.0,
                'ComparisonOperator': 'LessThanThreshold',
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'breaching'
            }
        ]
        
        return self._create_alarms_batch(alarms)
    
    def _create_data_quality_alarms(self, sns_topic_arn: str) -> List[str]:
        """Create data quality monitoring alarms"""
        
        alarms = [
            {
                'AlarmName': 'kobo-data-quality-degradation',
                'AlarmDescription': 'Alert when overall data quality score drops',
                'MetricName': 'DataQualityScore',
                'Namespace': 'KoboETL/DataQuality',
                'Statistic': 'Average',
                'Period': 900,
                'EvaluationPeriods': 2,
                'Threshold': 85.0,
                'ComparisonOperator': 'LessThanThreshold',
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': 'kobo-completion-rate-low',
                'AlarmDescription': 'Alert when survey completion rate is low',
                'MetricName': 'CompletionRate',
                'Namespace': 'KoboETL/DataQuality',
                'Statistic': 'Average',
                'Period': 3600,
                'EvaluationPeriods': 2,
                'Threshold': 70.0,
                'ComparisonOperator': 'LessThanThreshold',
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': 'kobo-duplicate-rate-high',
                'AlarmDescription': 'Alert when duplicate submission rate is high',
                'MetricName': 'DuplicateRate',
                'Namespace': 'KoboETL/DataQuality',
                'Statistic': 'Average',
                'Period': 3600,
                'EvaluationPeriods': 2,
                'Threshold': 5.0,
                'ComparisonOperator': 'GreaterThanThreshold',
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            },
            {
                'AlarmName': 'kobo-geospatial-quality-low',
                'AlarmDescription': 'Alert when geospatial data quality is poor',
                'MetricName': 'GeospatialDataQuality',
                'Namespace': 'KoboETL/DataQuality',
                'Statistic': 'Average',
                'Period': 3600,
                'EvaluationPeriods': 2,
                'Threshold': 80.0,
                'ComparisonOperator': 'LessThanThreshold',
                'AlarmActions': [sns_topic_arn],
                'TreatMissingData': 'notBreaching'
            }
        ]
        
        return self._create_alarms_batch(alarms)
    
    def _create_alarms_batch(self, alarms: List[Dict[str, Any]]) -> List[str]:
        """Create a batch of alarms
        
        Args:
            alarms: List of alarm configurations
            
        Returns:
            List of created alarm ARNs
        """
        
        created_arns = []
        
        for alarm_config in alarms:
            try:
                response = self.cloudwatch.put_metric_alarm(**alarm_config)
                alarm_arn = f"arn:aws:cloudwatch:{self.region}:*:alarm:{alarm_config['AlarmName']}"
                created_arns.append(alarm_arn)
                print(f"✅ Created alarm: {alarm_config['AlarmName']}")
                
            except Exception as e:
                print(f"❌ Failed to create alarm {alarm_config['AlarmName']}: {str(e)}")
        
        return created_arns
    
    def create_composite_alarms(self, sns_topic_arn: str) -> List[str]:
        """Create composite alarms for higher-level monitoring
        
        Args:
            sns_topic_arn: SNS topic ARN for notifications
            
        Returns:
            List of created composite alarm ARNs
        """
        
        composite_alarms = [
            {
                'AlarmName': 'kobo-etl-system-health',
                'AlarmDescription': 'Overall system health composite alarm',
                'AlarmRule': (
                    "ALARM('kobo-data-processor-errors') OR "
                    "ALARM('kobo-etl-processing-failures') OR "
                    "ALARM('kobo-postgres-cpu-utilization')"
                ),
                'ActionsEnabled': True,
                'AlarmActions': [sns_topic_arn]
            },
            {
                'AlarmName': 'kobo-etl-performance-degradation',
                'AlarmDescription': 'Performance degradation composite alarm',
                'AlarmRule': (
                    "ALARM('kobo-data-processor-duration') OR "
                    "ALARM('kobo-etl-processing-duration') OR "
                    "ALARM('kobo-postgres-read-latency')"
                ),
                'ActionsEnabled': True,
                'AlarmActions': [sns_topic_arn]
            },
            {
                'AlarmName': 'kobo-etl-data-quality-issues',
                'AlarmDescription': 'Data quality issues composite alarm',
                'AlarmRule': (
                    "ALARM('kobo-data-quality-degradation') OR "
                    "ALARM('kobo-completion-rate-low') OR "
                    "ALARM('kobo-duplicate-rate-high')"
                ),
                'ActionsEnabled': True,
                'AlarmActions': [sns_topic_arn]
            }
        ]
        
        created_arns = []
        
        for alarm_config in composite_alarms:
            try:
                response = self.cloudwatch.put_composite_alarm(**alarm_config)
                alarm_arn = f"arn:aws:cloudwatch:{self.region}:*:alarm:{alarm_config['AlarmName']}"
                created_arns.append(alarm_arn)
                print(f"✅ Created composite alarm: {alarm_config['AlarmName']}")
                
            except Exception as e:
                print(f"❌ Failed to create composite alarm {alarm_config['AlarmName']}: {str(e)}")
        
        return created_arns

def main():
    """Main function to create alarms"""
    
    if len(sys.argv) < 3:
        print("Usage: python create_alarms.py <function_name> <sns_topic_arn> [region] [db_instance_id]")
        print("Example: python create_alarms.py kobo-data-processor arn:aws:sns:us-east-1:123456789012:kobo-alerts us-east-1 kobo-postgres")
        sys.exit(1)
    
    function_name = sys.argv[1]
    sns_topic_arn = sys.argv[2]
    region = sys.argv[3] if len(sys.argv) > 3 else 'us-east-1'
    db_instance_id = sys.argv[4] if len(sys.argv) > 4 else 'kobo-postgres'
    
    print(f"Creating CloudWatch alarms for:")
    print(f"  Function: {function_name}")
    print(f"  SNS Topic: {sns_topic_arn}")
    print(f"  Region: {region}")
    print(f"  Database: {db_instance_id}")
    print()
    
    try:
        creator = KoboAlarmsCreator(region)
        
        # Create all basic alarms
        basic_alarms = creator.create_all_alarms(function_name, sns_topic_arn, db_instance_id)
        print(f"\n✅ Created {len(basic_alarms)} basic alarms")
        
        # Create composite alarms
        composite_alarms = creator.create_composite_alarms(sns_topic_arn)
        print(f"✅ Created {len(composite_alarms)} composite alarms")
        
        total_alarms = len(basic_alarms) + len(composite_alarms)
        print(f"\n🎯 Successfully created {total_alarms} alarms total!")
        print(f"📊 View alarms: https://{region}.console.aws.amazon.com/cloudwatch/home?region={region}#alarmsV2:")
        
    except Exception as e:
        print(f"❌ Error creating alarms: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()