#!/usr/bin/env python3
"""
CloudWatch Dashboard Creation Script for Kobo ETL Monitoring

This script creates a comprehensive CloudWatch dashboard for monitoring
the Kobo Toolkit data pipeline performance and health metrics.
"""

import boto3
import json
import sys
from typing import Dict, Any

class KoboDashboardCreator:
    """Creates and manages CloudWatch dashboards for Kobo ETL monitoring"""
    
    def __init__(self, region: str = 'us-east-1'):
        """Initialize the dashboard creator
        
        Args:
            region: AWS region for CloudWatch resources
        """
        self.cloudwatch = boto3.client('cloudwatch', region_name=region)
        self.region = region
    
    def create_main_dashboard(self, function_name: str = 'kobo-data-processor') -> str:
        """Create the main monitoring dashboard
        
        Args:
            function_name: Name of the Lambda function to monitor
            
        Returns:
            Dashboard ARN
        """
        
        dashboard_body = {
            "widgets": [
                self._create_lambda_performance_widget(function_name),
                self._create_etl_metrics_widget(),
                self._create_database_metrics_widget(),
                self._create_error_logs_widget(function_name),
                self._create_data_quality_widget(),
                self._create_processing_volume_widget()
            ]
        }
        
        response = self.cloudwatch.put_dashboard(
            DashboardName='KoboETL-Main-Dashboard',
            DashboardBody=json.dumps(dashboard_body)
        )
        
        return response['DashboardArn']
    
    def create_operational_dashboard(self, function_name: str = 'kobo-data-processor') -> str:
        """Create operational/troubleshooting dashboard
        
        Args:
            function_name: Name of the Lambda function to monitor
            
        Returns:
            Dashboard ARN
        """
        
        dashboard_body = {
            "widgets": [
                self._create_detailed_lambda_metrics(function_name),
                self._create_memory_cpu_widget(function_name),
                self._create_database_performance_widget(),
                self._create_validation_errors_widget(),
                self._create_processing_latency_widget(),
                self._create_custom_metrics_widget()
            ]
        }
        
        response = self.cloudwatch.put_dashboard(
            DashboardName='KoboETL-Operational-Dashboard',
            DashboardBody=json.dumps(dashboard_body)
        )
        
        return response['DashboardArn']
    
    def _create_lambda_performance_widget(self, function_name: str) -> Dict[str, Any]:
        """Create Lambda performance metrics widget"""
        return {
            "type": "metric",
            "x": 0,
            "y": 0,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["AWS/Lambda", "Duration", "FunctionName", function_name],
                    [".", "Invocations", ".", "."],
                    [".", "Errors", ".", "."],
                    [".", "Throttles", ".", "."]
                ],
                "period": 300,
                "stat": "Average",
                "region": self.region,
                "title": "Lambda Performance Overview",
                "yAxis": {
                    "left": {
                        "min": 0
                    }
                }
            }
        }
    
    def _create_etl_metrics_widget(self) -> Dict[str, Any]:
        """Create ETL processing metrics widget"""
        return {
            "type": "metric",
            "x": 12,
            "y": 0,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["KoboETL/Processing", "RecordsProcessed"],
                    [".", "ValidationErrors"],
                    [".", "ProcessingDuration"]
                ],
                "period": 300,
                "stat": "Sum",
                "region": self.region,
                "title": "ETL Processing Metrics"
            }
        }
    
    def _create_database_metrics_widget(self) -> Dict[str, Any]:
        """Create database performance metrics widget"""
        return {
            "type": "metric",
            "x": 0,
            "y": 6,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["AWS/RDS", "DatabaseConnections", "DBInstanceIdentifier", "kobo-postgres"],
                    [".", "CPUUtilization", ".", "."],
                    [".", "ReadLatency", ".", "."],
                    [".", "WriteLatency", ".", "."]
                ],
                "period": 300,
                "stat": "Average",
                "region": self.region,
                "title": "Database Performance"
            }
        }
    
    def _create_error_logs_widget(self, function_name: str) -> Dict[str, Any]:
        """Create error logs widget"""
        return {
            "type": "log",
            "x": 12,
            "y": 6,
            "width": 12,
            "height": 6,
            "properties": {
                "query": f"SOURCE '/aws/lambda/{function_name}'\n| fields @timestamp, @message, level, error_type\n| filter level = \"ERROR\"\n| sort @timestamp desc\n| limit 50",
                "region": self.region,
                "title": "Recent Errors",
                "view": "table"
            }
        }
    
    def _create_data_quality_widget(self) -> Dict[str, Any]:
        """Create data quality metrics widget"""
        return {
            "type": "metric",
            "x": 0,
            "y": 12,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["KoboETL/DataQuality", "DataQualityScore"],
                    [".", "CompletionRate"],
                    [".", "DuplicateRate"]
                ],
                "period": 900,
                "stat": "Average",
                "region": self.region,
                "title": "Data Quality Metrics",
                "yAxis": {
                    "left": {
                        "min": 0,
                        "max": 100
                    }
                }
            }
        }
    
    def _create_processing_volume_widget(self) -> Dict[str, Any]:
        """Create processing volume trends widget"""
        return {
            "type": "metric",
            "x": 12,
            "y": 12,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["KoboETL/Processing", "RecordsProcessed", {"stat": "Sum"}],
                    [".", "BatchSize", {"stat": "Average"}]
                ],
                "period": 3600,
                "region": self.region,
                "title": "Processing Volume Trends",
                "view": "timeSeries"
            }
        }
    
    def _create_detailed_lambda_metrics(self, function_name: str) -> Dict[str, Any]:
        """Create detailed Lambda metrics widget"""
        return {
            "type": "metric",
            "x": 0,
            "y": 0,
            "width": 8,
            "height": 6,
            "properties": {
                "metrics": [
                    ["AWS/Lambda", "Duration", "FunctionName", function_name, {"stat": "Average"}],
                    [".", "Duration", ".", ".", {"stat": "Maximum"}],
                    [".", "Duration", ".", ".", {"stat": "p99"}]
                ],
                "period": 300,
                "region": self.region,
                "title": "Lambda Duration Details"
            }
        }
    
    def _create_memory_cpu_widget(self, function_name: str) -> Dict[str, Any]:
        """Create memory and CPU utilization widget"""
        return {
            "type": "metric",
            "x": 8,
            "y": 0,
            "width": 8,
            "height": 6,
            "properties": {
                "metrics": [
                    ["AWS/Lambda", "MemoryUtilization", "FunctionName", function_name],
                    [".", "ProvisionedConcurrencyUtilization", ".", "."]
                ],
                "period": 300,
                "stat": "Average",
                "region": self.region,
                "title": "Resource Utilization"
            }
        }
    
    def _create_database_performance_widget(self) -> Dict[str, Any]:
        """Create detailed database performance widget"""
        return {
            "type": "metric",
            "x": 16,
            "y": 0,
            "width": 8,
            "height": 6,
            "properties": {
                "metrics": [
                    ["KoboETL/Database", "ConnectionPoolSize"],
                    [".", "ActiveConnections"],
                    [".", "QueryExecutionTime"]
                ],
                "period": 300,
                "stat": "Average",
                "region": self.region,
                "title": "Database Connection Details"
            }
        }
    
    def _create_validation_errors_widget(self) -> Dict[str, Any]:
        """Create validation errors breakdown widget"""
        return {
            "type": "metric",
            "x": 0,
            "y": 6,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["KoboETL/Processing", "ValidationErrors", "ErrorType", "schema_validation"],
                    [".", "ValidationErrors", "ErrorType", "required_fields"],
                    [".", "ValidationErrors", "ErrorType", "data_type_mismatch"],
                    [".", "ValidationErrors", "ErrorType", "constraint_violation"]
                ],
                "period": 900,
                "stat": "Sum",
                "region": self.region,
                "title": "Validation Error Breakdown"
            }
        }
    
    def _create_processing_latency_widget(self) -> Dict[str, Any]:
        """Create processing latency distribution widget"""
        return {
            "type": "metric",
            "x": 12,
            "y": 6,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["KoboETL/Processing", "ProcessingDuration", {"stat": "Average"}],
                    [".", "ProcessingDuration", {"stat": "p50"}],
                    [".", "ProcessingDuration", {"stat": "p95"}],
                    [".", "ProcessingDuration", {"stat": "p99"}]
                ],
                "period": 300,
                "region": self.region,
                "title": "Processing Latency Distribution"
            }
        }
    
    def _create_custom_metrics_widget(self) -> Dict[str, Any]:
        """Create custom business metrics widget"""
        return {
            "type": "metric",
            "x": 0,
            "y": 12,
            "width": 24,
            "height": 6,
            "properties": {
                "metrics": [
                    ["KoboETL/Business", "SurveySubmissionRate"],
                    [".", "DataFreshness"],
                    [".", "ResponseCompleteness"],
                    [".", "GeospatialDataQuality"]
                ],
                "period": 3600,
                "stat": "Average",
                "region": self.region,
                "title": "Business Metrics"
            }
        }

def main():
    """Main function to create dashboards"""
    
    if len(sys.argv) < 2:
        print("Usage: python create_dashboard.py <function_name> [region]")
        print("Example: python create_dashboard.py kobo-data-processor us-east-1")
        sys.exit(1)
    
    function_name = sys.argv[1]
    region = sys.argv[2] if len(sys.argv) > 2 else 'us-east-1'
    
    print(f"Creating CloudWatch dashboards for function: {function_name}")
    print(f"Region: {region}")
    
    try:
        creator = KoboDashboardCreator(region)
        
        # Create main dashboard
        main_dashboard_arn = creator.create_main_dashboard(function_name)
        print(f"✅ Main dashboard created: {main_dashboard_arn}")
        
        # Create operational dashboard
        ops_dashboard_arn = creator.create_operational_dashboard(function_name)
        print(f"✅ Operational dashboard created: {ops_dashboard_arn}")
        
        print("\n📊 Dashboards created successfully!")
        print(f"📈 Main Dashboard: https://{region}.console.aws.amazon.com/cloudwatch/home?region={region}#dashboards:name=KoboETL-Main-Dashboard")
        print(f"🔧 Operational Dashboard: https://{region}.console.aws.amazon.com/cloudwatch/home?region={region}#dashboards:name=KoboETL-Operational-Dashboard")
        
    except Exception as e:
        print(f"❌ Error creating dashboards: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()