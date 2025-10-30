"""
Integration tests for the Kobo Toolkit data pipeline.
Tests the complete flow from Lambda handler to database.
"""

import pytest
import json
import os
import sys
from unittest.mock import Mock, patch, MagicMock

# Mock external dependencies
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

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from handlers.lambda_handler import lambda_handler, parse_input, process_kobo_data


class TestLambdaHandler:
    """Test cases for the Lambda handler."""
    
    def setup_method(self):
        """Setup for each test method."""
        self.sample_event = {
            'httpMethod': 'POST',
            'body': json.dumps([{
                '_id': 123456,
                '_uuid': '550e8400-e29b-41d4-a716-446655440000',
                '_submission_time': '2024-10-29T10:30:00.000Z',
                '_submitted_by': 'surveyor_001',
                '_xform_id_string': 'test_survey'
            }])
        }
        
        self.mock_context = Mock()
        self.mock_context.function_name = 'test-function'
        self.mock_context.function_version = '1.0'
        self.mock_context.invoked_function_arn = 'arn:aws:lambda:us-east-1:123456789012:function:test'
        self.mock_context.memory_limit_in_mb = 512
        self.mock_context.aws_request_id = 'test-request-id'
        self.mock_context.get_remaining_time_in_millis = Mock(return_value=300000)
    
    def test_parse_api_gateway_event(self):
        """Test parsing API Gateway event."""
        event = {
            'httpMethod': 'POST',
            'body': json.dumps([{'_id': 123, '_uuid': 'test-uuid'}])
        }
        
        records = parse_input(event)
        
        assert len(records) == 1
        assert records[0]['_id'] == 123
        assert records[0]['_uuid'] == 'test-uuid'
    
    def test_parse_sqs_event(self):
        """Test parsing SQS event."""
        event = {
            'Records': [
                {
                    'body': json.dumps({'_id': 123, '_uuid': 'test-uuid'})
                },
                {
                    'body': json.dumps({'_id': 456, '_uuid': 'test-uuid-2'})
                }
            ]
        }
        
        records = parse_input(event)
        
        assert len(records) == 2
        assert records[0]['_id'] == 123
        assert records[1]['_id'] == 456
    
    def test_parse_sns_event(self):
        """Test parsing SNS event."""
        event = {
            'Records': [
                {
                    'Sns': {
                        'Message': json.dumps([
                            {'_id': 123, '_uuid': 'test-uuid'},
                            {'_id': 456, '_uuid': 'test-uuid-2'}
                        ])
                    }
                }
            ]
        }
        
        records = parse_input(event)
        
        assert len(records) == 2
        assert records[0]['_id'] == 123
        assert records[1]['_id'] == 456
    
    def test_parse_direct_invocation(self):
        """Test parsing direct invocation."""
        event = {
            'records': [
                {'_id': 123, '_uuid': 'test-uuid'},
                {'_id': 456, '_uuid': 'test-uuid-2'}
            ]
        }
        
        records = parse_input(event)
        
        assert len(records) == 2
        assert records[0]['_id'] == 123
        assert records[1]['_id'] == 456
    
    def test_parse_invalid_json(self):
        """Test parsing invalid JSON."""
        event = {
            'httpMethod': 'POST',
            'body': 'invalid json'
        }
        
        with pytest.raises(ValueError, match="Invalid JSON"):
            parse_input(event)
    
    def test_parse_empty_records(self):
        """Test parsing empty records."""
        event = {
            'httpMethod': 'POST',
            'body': json.dumps([])
        }
        
        records = parse_input(event)
        assert len(records) == 0
    
    @patch('handlers.lambda_handler.db_manager')
    @patch('handlers.lambda_handler.etl_processor')
    def test_lambda_handler_success(self, mock_etl, mock_db):
        """Test successful Lambda handler execution."""
        # Mock ETL processor
        mock_etl.process_batch.return_value = {
            'stats': {'processed': 1, 'valid': 1, 'invalid': 0},
            'surveys': [{'survey_id': 'test'}],
            'submissions': [{'kobo_id': 123}],
            'ratings': [],
            'attachments': [],
            'validation_errors': []
        }
        
        # Mock database manager
        mock_db.test_connection.return_value = True
        
        # Mock repositories
        mock_survey_repo = Mock()
        mock_submission_repo = Mock()
        mock_submission_repo.bulk_create_submissions.return_value = 1
        
        with patch('handlers.lambda_handler.survey_repo', mock_survey_repo), \
             patch('handlers.lambda_handler.submission_repo', mock_submission_repo):
            
            response = lambda_handler(self.sample_event, self.mock_context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['processed_records'] == 1
        assert body['loaded_records'] == 1
        assert 'pipeline_id' in body
    
    @patch('handlers.lambda_handler.db_manager')
    def test_lambda_handler_database_error(self, mock_db):
        """Test Lambda handler with database error."""
        # Mock database connection failure
        mock_db.test_connection.return_value = False
        
        response = lambda_handler(self.sample_event, self.mock_context)
        
        assert response['statusCode'] == 500
        body = json.loads(response['body'])
        assert 'error' in body
    
    def test_lambda_handler_invalid_input(self):
        """Test Lambda handler with invalid input."""
        invalid_event = {
            'httpMethod': 'POST',
            'body': 'invalid json'
        }
        
        response = lambda_handler(invalid_event, self.mock_context)
        
        assert response['statusCode'] == 500
        body = json.loads(response['body'])
        assert 'error' in body


class TestEndToEndFlow:
    """End-to-end integration tests."""
    
    @patch('handlers.lambda_handler.db_manager')
    @patch('handlers.lambda_handler.survey_repo')
    @patch('handlers.lambda_handler.submission_repo')
    def test_complete_pipeline_flow(self, mock_submission_repo, mock_survey_repo, mock_db):
        """Test complete pipeline from input to database."""
        # Setup mocks
        mock_db.test_connection.return_value = True
        mock_db.bulk_insert.return_value = 1
        mock_survey_repo.get_or_create_survey.return_value = Mock()
        mock_submission_repo.bulk_create_submissions.return_value = 1
        
        # Create comprehensive test data
        test_data = [
            {
                '_id': 123456789,
                '_uuid': '550e8400-e29b-41d4-a716-446655440000',
                '_submission_time': '2024-10-29T10:30:00.000Z',
                '_submitted_by': 'surveyor_001',
                '_validation_status': {},
                '_status': 'submitted_via_web',
                '_attachments': [
                    {
                        'id': 1,
                        'filename': 'photo1.jpg',
                        'mimetype': 'image/jpeg'
                    }
                ],
                '_geolocation': [40.7128, -74.0060],
                'start': '2024-10-29T10:25:00.000Z',
                'end': '2024-10-29T10:30:00.000Z',
                'today': '2024-10-29',
                'deviceid': 'mobile_device_001',
                'survey_type': 'health_assessment',
                'location': {
                    'region': 'North America',
                    'country': 'United States',
                    'state': 'New York',
                    'city': 'New York City'
                },
                'demographics': {
                    'age': 35,
                    'gender': 'female',
                    'education_level': 'college',
                    'income_range': '50000-75000'
                },
                'responses': {
                    'question_1': 'Yes',
                    'question_2': 8,
                    'question_3': 'Very satisfied'
                },
                'ratings': {
                    'overall_satisfaction': 9,
                    'service_quality': 8,
                    'value_for_money': 7
                },
                '_xform_id_string': 'health_survey_2024'
            }
        ]
        
        event = {
            'httpMethod': 'POST',
            'body': json.dumps(test_data)
        }
        
        context = Mock()
        context.function_name = 'kobo-pipeline'
        context.aws_request_id = 'test-request-123'
        context.get_remaining_time_in_millis = Mock(return_value=300000)
        
        response = lambda_handler(event, context)
        
        # Verify response
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['processed_records'] == 1
        assert 'duration_seconds' in body
        
        # Verify database operations were called
        mock_survey_repo.get_or_create_survey.assert_called()
        mock_submission_repo.bulk_create_submissions.assert_called()
        mock_db.bulk_insert.assert_called()  # For ratings and attachments
    
    def test_batch_processing_performance(self):
        """Test performance with larger batches."""
        # Create a large batch of test data
        large_batch = []
        for i in range(100):
            record = {
                '_id': 123456000 + i,
                '_uuid': f'550e8400-e29b-41d4-a716-44665544{i:04d}',
                '_submission_time': '2024-10-29T10:30:00.000Z',
                '_submitted_by': f'surveyor_{i:03d}',
                '_xform_id_string': 'performance_test_survey',
                'survey_type': 'performance_test',
                'responses': {
                    'question_1': f'Response {i}',
                    'question_2': i % 10
                }
            }
            large_batch.append(record)
        
        # Process the batch
        from etl.processor import ETLProcessor
        processor = ETLProcessor()
        
        import time
        start_time = time.time()
        result = processor.process_batch(large_batch)
        duration = time.time() - start_time
        
        # Verify results
        assert result['stats']['processed'] == 100
        assert result['stats']['valid'] == 100
        assert len(result['submissions']) == 100
        
        # Performance check (should process 100 records in reasonable time)
        assert duration < 10.0  # Should complete within 10 seconds
        
        print(f"Processed 100 records in {duration:.2f} seconds")
        print(f"Rate: {100/duration:.1f} records/second")


class TestErrorHandling:
    """Test error handling scenarios."""
    
    def test_malformed_data_handling(self):
        """Test handling of malformed data."""
        malformed_records = [
            {
                '_id': 'not_an_integer',
                '_uuid': 'invalid-uuid',
                '_submission_time': 'not-a-timestamp',
                '_submitted_by': None
            },
            {
                # Missing required fields
                'some_field': 'some_value'
            },
            {
                '_id': 123,
                '_uuid': '550e8400-e29b-41d4-a716-446655440000',
                '_submission_time': '2024-10-29T10:30:00.000Z',
                '_submitted_by': 'surveyor_001',
                '_geolocation': [200, -200]  # Invalid coordinates
            }
        ]
        
        from etl.processor import ETLProcessor
        processor = ETLProcessor()
        
        result = processor.process_batch(malformed_records)
        
        # Should process all but reject invalid ones
        assert result['stats']['processed'] == 3
        assert result['stats']['invalid'] > 0
        assert len(result['validation_errors']) > 0
    
    @patch('handlers.lambda_handler.etl_processor')
    def test_etl_processor_exception(self, mock_etl):
        """Test handling of ETL processor exceptions."""
        # Mock ETL processor to raise exception
        mock_etl.process_batch.side_effect = Exception("ETL processing failed")
        
        event = {
            'httpMethod': 'POST',
            'body': json.dumps([{'_id': 123, '_uuid': 'test'}])
        }
        
        context = Mock()
        context.aws_request_id = 'test-request'
        context.get_remaining_time_in_millis = Mock(return_value=300000)
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 500
        body = json.loads(response['body'])
        assert 'error' in body


if __name__ == '__main__':
    pytest.main([__file__, '-v'])