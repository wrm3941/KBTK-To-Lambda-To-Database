#!/usr/bin/env python3
"""
Local testing script for the Kobo Toolkit data pipeline.
Provides utilities for testing the pipeline locally without AWS dependencies.
"""

import os
import sys
import json
import time
from pathlib import Path

# Add src directory to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'src'))

# Mock AWS and external dependencies for local testing
from unittest.mock import MagicMock
sys.modules['boto3'] = MagicMock()
sys.modules['structlog'] = MagicMock()
sys.modules['sqlalchemy'] = MagicMock()
sys.modules['sqlalchemy.orm'] = MagicMock()
sys.modules['sqlalchemy.ext'] = MagicMock()
sys.modules['sqlalchemy.ext.declarative'] = MagicMock()
sys.modules['sqlalchemy.dialects'] = MagicMock()
sys.modules['sqlalchemy.dialects.postgresql'] = MagicMock()
sys.modules['psycopg2'] = MagicMock()
sys.modules['psycopg2.extras'] = MagicMock()

# Now import our modules
from etl.processor import ETLProcessor, KoboDataValidator, KoboDataTransformer
from handlers.lambda_handler import parse_input, process_kobo_data


class LocalTester:
    """Local testing utilities for the Kobo pipeline."""
    
    def __init__(self):
        """Initialize the local tester."""
        self.project_root = project_root
        self.sample_data_path = self.project_root / 'sample_data' / 'kobo_sample_data.json'
        self.etl_processor = ETLProcessor()
        self.validator = KoboDataValidator()
        self.transformer = KoboDataTransformer()
    
    def load_sample_data(self):
        """Load sample Kobo data from file."""
        try:
            with open(self.sample_data_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Sample data file not found: {self.sample_data_path}")
            return []
        except json.JSONDecodeError as e:
            print(f"Error parsing sample data: {e}")
            return []
    
    def test_data_validation(self, records=None):
        """Test data validation on sample records."""
        if records is None:
            records = self.load_sample_data()
        
        if not records:
            print("No records to validate")
            return
        
        print(f"\n🔍 Testing Data Validation on {len(records)} records")
        print("=" * 60)
        
        valid_count = 0
        invalid_count = 0
        
        for i, record in enumerate(records, 1):
            is_valid, errors = self.validator.validate_record(record)
            
            if is_valid:
                valid_count += 1
                print(f"✅ Record {i} (ID: {record.get('_id')}): VALID")
            else:
                invalid_count += 1
                print(f"❌ Record {i} (ID: {record.get('_id')}): INVALID")
                for error in errors[:3]:  # Show first 3 errors
                    print(f"   - {error.field}: {error.error_message}")
                if len(errors) > 3:
                    print(f"   ... and {len(errors) - 3} more errors")
        
        print(f"\n📊 Validation Summary:")
        print(f"   Valid records:   {valid_count}")
        print(f"   Invalid records: {invalid_count}")
        print(f"   Success rate:    {(valid_count / len(records)) * 100:.1f}%")
    
    def test_data_transformation(self, records=None):
        """Test data transformation on sample records."""
        if records is None:
            records = self.load_sample_data()
        
        if not records:
            print("No records to transform")
            return
        
        print(f"\n🔄 Testing Data Transformation on {len(records)} records")
        print("=" * 60)
        
        successful_transformations = 0
        
        for i, record in enumerate(records, 1):
            try:
                result = self.transformer.transform_record(record)
                
                if result.is_valid:
                    successful_transformations += 1
                    print(f"✅ Record {i}: Transformed successfully")
                    print(f"   - Survey ID: {result.survey_data['survey_id']}")
                    print(f"   - Submission UUID: {result.submission_data['submission_uuid']}")
                    print(f"   - Quality Score: {result.submission_data['data_quality_score']:.1f}")
                    print(f"   - Ratings: {len(result.ratings_data)}")
                    print(f"   - Attachments: {len(result.attachments_data)}")
                else:
                    print(f"❌ Record {i}: Transformation failed")
                    for error in result.validation_errors[:2]:
                        print(f"   - {error.error_message}")
                        
            except Exception as e:
                print(f"💥 Record {i}: Exception during transformation: {e}")
        
        print(f"\n📊 Transformation Summary:")
        print(f"   Successful: {successful_transformations}")
        print(f"   Failed:     {len(records) - successful_transformations}")
        print(f"   Success rate: {(successful_transformations / len(records)) * 100:.1f}%")
    
    def test_etl_processing(self, records=None):
        """Test complete ETL processing."""
        if records is None:
            records = self.load_sample_data()
        
        if not records:
            print("No records to process")
            return None
        
        print(f"\n⚙️  Testing Complete ETL Processing on {len(records)} records")
        print("=" * 60)
        
        start_time = time.time()
        
        try:
            result = self.etl_processor.process_batch(records)
            
            duration = time.time() - start_time
            
            print(f"✅ ETL Processing completed in {duration:.2f} seconds")
            print(f"\n📊 Processing Results:")
            print(f"   Records processed: {result['stats']['processed']}")
            print(f"   Valid records:     {result['stats']['valid']}")
            print(f"   Invalid records:   {result['stats']['invalid']}")
            print(f"   Success rate:      {(result['stats']['valid'] / result['stats']['processed']) * 100:.1f}%")
            
            print(f"\n📋 Generated Data:")
            print(f"   Surveys:     {len(result['surveys'])}")
            print(f"   Submissions: {len(result['submissions'])}")
            print(f"   Ratings:     {len(result['ratings'])}")
            print(f"   Attachments: {len(result['attachments'])}")
            
            if result['validation_errors']:
                print(f"\n⚠️  Validation Errors ({len(result['validation_errors'])}):")
                for error in result['validation_errors'][:5]:
                    print(f"   - {error.field}: {error.error_message}")
                if len(result['validation_errors']) > 5:
                    print(f"   ... and {len(result['validation_errors']) - 5} more")
            
            print(f"\n⚡ Performance:")
            print(f"   Processing rate: {result['stats']['processed'] / duration:.1f} records/second")
            
            return result
            
        except Exception as e:
            print(f"💥 ETL Processing failed: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def test_lambda_input_parsing(self):
        """Test Lambda input parsing with different event types."""
        print(f"\n📥 Testing Lambda Input Parsing")
        print("=" * 60)
        
        sample_records = self.load_sample_data()[:2]  # Use first 2 records
        
        # Test API Gateway event
        api_event = {
            'httpMethod': 'POST',
            'body': json.dumps(sample_records)
        }
        
        try:
            parsed = parse_input(api_event)
            print(f"✅ API Gateway event: Parsed {len(parsed)} records")
        except Exception as e:
            print(f"❌ API Gateway event failed: {e}")
        
        # Test SQS event
        sqs_event = {
            'Records': [
                {'body': json.dumps(record)} for record in sample_records
            ]
        }
        
        try:
            parsed = parse_input(sqs_event)
            print(f"✅ SQS event: Parsed {len(parsed)} records")
        except Exception as e:
            print(f"❌ SQS event failed: {e}")
        
        # Test direct invocation
        direct_event = {
            'records': sample_records
        }
        
        try:
            parsed = parse_input(direct_event)
            print(f"✅ Direct invocation: Parsed {len(parsed)} records")
        except Exception as e:
            print(f"❌ Direct invocation failed: {e}")
    
    def test_performance_benchmark(self, record_counts=[10, 50, 100, 500]):
        """Run performance benchmarks with different record counts."""
        print(f"\n🏃 Performance Benchmark Testing")
        print("=" * 60)
        
        base_record = self.load_sample_data()[0] if self.load_sample_data() else {
            '_id': 123456,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'test_user',
            '_xform_id_string': 'benchmark_test'
        }
        
        for count in record_counts:
            # Generate test records
            test_records = []
            for i in range(count):
                record = base_record.copy()
                record['_id'] = base_record['_id'] + i
                record['_uuid'] = f"550e8400-e29b-41d4-a716-{446655440000 + i:012d}"
                test_records.append(record)
            
            # Process and time
            start_time = time.time()
            result = self.etl_processor.process_batch(test_records)
            duration = time.time() - start_time
            
            rate = count / duration if duration > 0 else 0
            
            print(f"📊 {count:3d} records: {duration:6.2f}s | {rate:6.1f} records/sec | Success: {result['stats']['valid']}/{count}")
    
    def generate_test_report(self):
        """Generate a comprehensive test report."""
        print(f"\n📋 Kobo Pipeline Local Test Report")
        print("=" * 80)
        print(f"Project Root: {self.project_root}")
        print(f"Test Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Load sample data
        records = self.load_sample_data()
        print(f"Sample Data: {len(records)} records loaded")
        
        if not records:
            print("❌ No sample data available for testing")
            return
        
        # Run all tests
        self.test_data_validation(records)
        self.test_data_transformation(records)
        self.test_etl_processing(records)
        self.test_lambda_input_parsing()
        self.test_performance_benchmark()
        
        print(f"\n✅ Test Report Complete")
        print("=" * 80)


def main():
    """Main function for local testing."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Local testing for Kobo Pipeline')
    parser.add_argument('--test', choices=[
        'validation', 'transformation', 'etl', 'parsing', 'performance', 'all'
    ], default='all', help='Type of test to run')
    parser.add_argument('--data', help='Path to custom test data file')
    parser.add_argument('--benchmark', action='store_true', help='Run performance benchmarks')
    
    args = parser.parse_args()
    
    tester = LocalTester()
    
    # Load custom data if provided
    test_records = None
    if args.data:
        try:
            with open(args.data, 'r') as f:
                test_records = json.load(f)
            print(f"Loaded {len(test_records)} records from {args.data}")
        except Exception as e:
            print(f"Error loading custom data: {e}")
            return 1
    
    try:
        if args.test == 'validation':
            tester.test_data_validation(test_records)
        elif args.test == 'transformation':
            tester.test_data_transformation(test_records)
        elif args.test == 'etl':
            tester.test_etl_processing(test_records)
        elif args.test == 'parsing':
            tester.test_lambda_input_parsing()
        elif args.test == 'performance':
            tester.test_performance_benchmark()
        elif args.test == 'all':
            tester.generate_test_report()
        
        if args.benchmark:
            tester.test_performance_benchmark()
        
        return 0
        
    except Exception as e:
        print(f"💥 Test execution failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit(main())