#!/usr/bin/env python3
"""
Test Script for CloudWatch Metrics Emission

This script tests the custom metrics emission functionality
for the Kobo ETL monitoring system.
"""

import boto3
import json
import time
import random
from datetime import datetime, timezone
from typing import Dict, Any

class MetricsTestSuite:
    """Test suite for CloudWatch metrics emission"""
    
    def __init__(self, region: str = 'us-east-1'):
        """Initialize the test suite
        
        Args:
            region: AWS region for CloudWatch
        """
        self.cloudwatch = boto3.client('cloudwatch', region_name=region)
        self.region = region
    
    def test_lambda_metrics(self, function_name: str) -> bool:
        """Test Lambda function metrics emission
        
        Args:
            function_name: Name of the Lambda function
            
        Returns:
            True if test passes
        """
        
        print("🧪 Testing Lambda metrics emission...")
        
        try:
            # Simulate Lambda execution metrics
            test_metrics = [
                {
                    'MetricName': 'TestDuration',
                    'Value': random.uniform(1000, 5000),
                    'Unit': 'Milliseconds',
                    'Dimensions': [
                        {
                            'Name': 'FunctionName',
                            'Value': function_name
                        },
                        {
                            'Name': 'TestRun',
                            'Value': 'metrics-test'
                        }
                    ]
                },
                {
                    'MetricName': 'TestMemoryUsage',
                    'Value': random.uniform(50, 95),
                    'Unit': 'Percent',
                    'Dimensions': [
                        {
                            'Name': 'FunctionName',
                            'Value': function_name
                        },
                        {
                            'Name': 'TestRun',
                            'Value': 'metrics-test'
                        }
                    ]
                }
            ]
            
            response = self.cloudwatch.put_metric_data(
                Namespace='KoboETL/Test/Lambda',
                MetricData=test_metrics
            )
            
            print("✅ Lambda metrics test passed")
            return True
            
        except Exception as e:
            print(f"❌ Lambda metrics test failed: {str(e)}")
            return False
    
    def test_etl_processing_metrics(self) -> bool:
        """Test ETL processing metrics emission
        
        Returns:
            True if test passes
        """
        
        print("🧪 Testing ETL processing metrics emission...")
        
        try:
            # Simulate ETL processing metrics
            test_metrics = [
                {
                    'MetricName': 'RecordsProcessed',
                    'Value': random.randint(100, 1000),
                    'Unit': 'Count',
                    'Dimensions': [
                        {
                            'Name': 'SurveyId',
                            'Value': 'test-survey-123'
                        }
                    ]
                },
                {
                    'MetricName': 'ValidationErrors',
                    'Value': random.randint(0, 10),
                    'Unit': 'Count',
                    'Dimensions': [
                        {
                            'Name': 'ErrorType',
                            'Value': 'schema_validation'
                        }
                    ]
                },
                {
                    'MetricName': 'ProcessingDuration',
                    'Value': random.uniform(5000, 30000),
                    'Unit': 'Milliseconds'
                }
            ]
            
            response = self.cloudwatch.put_metric_data(
                Namespace='KoboETL/Test/Processing',
                MetricData=test_metrics
            )
            
            print("✅ ETL processing metrics test passed")
            return True
            
        except Exception as e:
            print(f"❌ ETL processing metrics test failed: {str(e)}")
            return False
    
    def test_data_quality_metrics(self) -> bool:
        """Test data quality metrics emission
        
        Returns:
            True if test passes
        """
        
        print("🧪 Testing data quality metrics emission...")
        
        try:
            # Simulate data quality metrics
            test_metrics = [
                {
                    'MetricName': 'DataQualityScore',
                    'Value': random.uniform(80, 99),
                    'Unit': 'Percent',
                    'Dimensions': [
                        {
                            'Name': 'SurveyId',
                            'Value': 'test-survey-123'
                        }
                    ]
                },
                {
                    'MetricName': 'CompletionRate',
                    'Value': random.uniform(75, 95),
                    'Unit': 'Percent'
                },
                {
                    'MetricName': 'DuplicateRate',
                    'Value': random.uniform(0, 5),
                    'Unit': 'Percent'
                },
                {
                    'MetricName': 'GeospatialDataQuality',
                    'Value': random.uniform(85, 98),
                    'Unit': 'Percent'
                }
            ]
            
            response = self.cloudwatch.put_metric_data(
                Namespace='KoboETL/Test/DataQuality',
                MetricData=test_metrics
            )
            
            print("✅ Data quality metrics test passed")
            return True
            
        except Exception as e:
            print(f"❌ Data quality metrics test failed: {str(e)}")
            return False
    
    def test_database_metrics(self) -> bool:
        """Test database metrics emission
        
        Returns:
            True if test passes
        """
        
        print("🧪 Testing database metrics emission...")
        
        try:
            # Simulate database metrics
            test_metrics = [
                {
                    'MetricName': 'ConnectionPoolSize',
                    'Value': random.randint(5, 20),
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'ActiveConnections',
                    'Value': random.randint(1, 15),
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'QueryExecutionTime',
                    'Value': random.uniform(10, 500),
                    'Unit': 'Milliseconds',
                    'Dimensions': [
                        {
                            'Name': 'QueryType',
                            'Value': 'INSERT'
                        }
                    ]
                },
                {
                    'MetricName': 'TableSize',
                    'Value': random.uniform(100, 1000),
                    'Unit': 'Megabytes',
                    'Dimensions': [
                        {
                            'Name': 'TableName',
                            'Value': 'survey_submissions'
                        }
                    ]
                }
            ]
            
            response = self.cloudwatch.put_metric_data(
                Namespace='KoboETL/Test/Database',
                MetricData=test_metrics
            )
            
            print("✅ Database metrics test passed")
            return True
            
        except Exception as e:
            print(f"❌ Database metrics test failed: {str(e)}")
            return False
    
    def test_business_metrics(self) -> bool:
        """Test business metrics emission
        
        Returns:
            True if test passes
        """
        
        print("🧪 Testing business metrics emission...")
        
        try:
            # Simulate business metrics
            test_metrics = [
                {
                    'MetricName': 'SurveySubmissionRate',
                    'Value': random.uniform(50, 200),
                    'Unit': 'Count/Hour'
                },
                {
                    'MetricName': 'DataFreshness',
                    'Value': random.uniform(1, 60),
                    'Unit': 'Minutes'
                },
                {
                    'MetricName': 'ResponseCompleteness',
                    'Value': random.uniform(80, 98),
                    'Unit': 'Percent'
                },
                {
                    'MetricName': 'UserEngagement',
                    'Value': random.uniform(60, 90),
                    'Unit': 'Percent',
                    'Dimensions': [
                        {
                            'Name': 'Region',
                            'Value': 'test-region'
                        }
                    ]
                }
            ]
            
            response = self.cloudwatch.put_metric_data(
                Namespace='KoboETL/Test/Business',
                MetricData=test_metrics
            )
            
            print("✅ Business metrics test passed")
            return True
            
        except Exception as e:
            print(f"❌ Business metrics test failed: {str(e)}")
            return False
    
    def verify_metrics_availability(self, namespace: str, metric_name: str, 
                                  start_time: datetime, end_time: datetime) -> bool:
        """Verify that metrics are available in CloudWatch
        
        Args:
            namespace: CloudWatch namespace
            metric_name: Name of the metric to verify
            start_time: Start time for metric query
            end_time: End time for metric query
            
        Returns:
            True if metrics are available
        """
        
        try:
            response = self.cloudwatch.get_metric_statistics(
                Namespace=namespace,
                MetricName=metric_name,
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Average']
            )
            
            datapoints = response.get('Datapoints', [])
            return len(datapoints) > 0
            
        except Exception as e:
            print(f"❌ Error verifying metric {metric_name}: {str(e)}")
            return False
    
    def run_comprehensive_test(self, function_name: str) -> Dict[str, bool]:
        """Run comprehensive metrics test suite
        
        Args:
            function_name: Name of the Lambda function
            
        Returns:
            Dictionary of test results
        """
        
        print("🚀 Starting comprehensive metrics test suite...")
        print(f"📅 Test timestamp: {datetime.now(timezone.utc).isoformat()}")
        print(f"🌍 Region: {self.region}")
        print(f"⚡ Function: {function_name}")
        print()
        
        test_results = {}
        
        # Run all tests
        test_results['lambda_metrics'] = self.test_lambda_metrics(function_name)
        test_results['etl_processing'] = self.test_etl_processing_metrics()
        test_results['data_quality'] = self.test_data_quality_metrics()
        test_results['database_metrics'] = self.test_database_metrics()
        test_results['business_metrics'] = self.test_business_metrics()
        
        # Wait for metrics to propagate
        print("\n⏳ Waiting for metrics to propagate (60 seconds)...")
        time.sleep(60)
        
        # Verify metrics availability
        print("\n🔍 Verifying metrics availability...")
        
        end_time = datetime.now(timezone.utc)
        start_time = datetime.fromtimestamp(
            end_time.timestamp() - 3600, tz=timezone.utc
        )
        
        verification_tests = [
            ('KoboETL/Test/Lambda', 'TestDuration'),
            ('KoboETL/Test/Processing', 'RecordsProcessed'),
            ('KoboETL/Test/DataQuality', 'DataQualityScore'),
            ('KoboETL/Test/Database', 'ConnectionPoolSize'),
            ('KoboETL/Test/Business', 'SurveySubmissionRate')
        ]
        
        for namespace, metric_name in verification_tests:
            available = self.verify_metrics_availability(
                namespace, metric_name, start_time, end_time
            )
            
            if available:
                print(f"✅ Verified: {namespace}/{metric_name}")
            else:
                print(f"⚠️  Pending: {namespace}/{metric_name}")
        
        return test_results
    
    def generate_test_report(self, test_results: Dict[str, bool]) -> None:
        """Generate and display test report
        
        Args:
            test_results: Dictionary of test results
        """
        
        print("\n" + "="*60)
        print("📊 METRICS TEST REPORT")
        print("="*60)
        
        passed_tests = sum(test_results.values())
        total_tests = len(test_results)
        success_rate = (passed_tests / total_tests) * 100
        
        print(f"🎯 Success Rate: {success_rate:.1f}% ({passed_tests}/{total_tests})")
        print()
        
        for test_name, result in test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{status} {test_name.replace('_', ' ').title()}")
        
        print("\n" + "="*60)
        
        if success_rate == 100:
            print("🎉 All tests passed! Metrics system is working correctly.")
        elif success_rate >= 80:
            print("⚠️  Most tests passed. Check failed tests for issues.")
        else:
            print("🚨 Multiple test failures. Metrics system needs attention.")
        
        print("\n📈 Next steps:")
        print("1. Check CloudWatch console for test metrics")
        print("2. Verify dashboard displays test data")
        print("3. Test alarm triggering with threshold breaches")
        print("4. Review application logs for metric emission")

def main():
    """Main function to run metrics tests"""
    
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python test_metrics.py <function_name> [region]")
        print("Example: python test_metrics.py kobo-data-processor us-east-1")
        sys.exit(1)
    
    function_name = sys.argv[1]
    region = sys.argv[2] if len(sys.argv) > 2 else 'us-east-1'
    
    try:
        test_suite = MetricsTestSuite(region)
        test_results = test_suite.run_comprehensive_test(function_name)
        test_suite.generate_test_report(test_results)
        
    except Exception as e:
        print(f"❌ Test suite failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()