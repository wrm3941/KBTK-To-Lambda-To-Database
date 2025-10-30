"""
Unit tests for the Kobo Toolkit data pipeline ETL processor.
"""

import pytest
import json
import uuid
from datetime import datetime, timezone
from unittest.mock import Mock, patch, MagicMock

# Mock the imports that require external dependencies
import sys
from unittest.mock import MagicMock

# Mock modules that require external dependencies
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
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from etl.processor import KoboDataValidator, KoboDataTransformer, ETLProcessor, ValidationError
from utils.config import config


class TestKoboDataValidator:
    """Test cases for KoboDataValidator."""
    
    def setup_method(self):
        """Setup for each test method."""
        self.validator = KoboDataValidator()
    
    def test_validate_valid_record(self):
        """Test validation of a valid record."""
        record = {
            '_id': 123456,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'surveyor_001',
            'start': '2024-10-29T10:25:00.000Z',
            'end': '2024-10-29T10:30:00.000Z',
            '_geolocation': [40.7128, -74.0060]
        }
        
        is_valid, errors = self.validator.validate_record(record)
        
        assert is_valid
        assert len(errors) == 0
    
    def test_validate_missing_required_fields(self):
        """Test validation with missing required fields."""
        record = {
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z'
            # Missing _id and _submitted_by
        }
        
        is_valid, errors = self.validator.validate_record(record)
        
        assert not is_valid
        assert len(errors) == 2
        assert any(error.field == '_id' for error in errors)
        assert any(error.field == '_submitted_by' for error in errors)
    
    def test_validate_invalid_uuid(self):
        """Test validation with invalid UUID."""
        record = {
            '_id': 123456,
            '_uuid': 'invalid-uuid',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'surveyor_001'
        }
        
        is_valid, errors = self.validator.validate_record(record)
        
        assert not is_valid
        assert any(error.field == '_uuid' for error in errors)
    
    def test_validate_invalid_timestamp(self):
        """Test validation with invalid timestamp."""
        record = {
            '_id': 123456,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': 'invalid-timestamp',
            '_submitted_by': 'surveyor_001'
        }
        
        is_valid, errors = self.validator.validate_record(record)
        
        assert not is_valid
        assert any(error.field == '_submission_time' for error in errors)
    
    def test_validate_invalid_geolocation(self):
        """Test validation with invalid geolocation."""
        record = {
            '_id': 123456,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'surveyor_001',
            '_geolocation': [200, -200]  # Invalid lat/lon
        }
        
        is_valid, errors = self.validator.validate_record(record)
        
        assert not is_valid
        assert any(error.field == '_geolocation' for error in errors)
    
    def test_validate_future_submission_time(self):
        """Test validation with future submission time."""
        future_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        # Add one day to make it future
        future_datetime = datetime.now(timezone.utc).replace(day=datetime.now().day + 1)
        future_time = future_datetime.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        
        record = {
            '_id': 123456,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': future_time,
            '_submitted_by': 'surveyor_001'
        }
        
        is_valid, errors = self.validator.validate_record(record)
        
        assert not is_valid
        assert any(error.field == '_submission_time' for error in errors)
    
    def test_parse_timestamp_formats(self):
        """Test various timestamp format parsing."""
        formats = [
            '2024-10-29T10:30:00.123Z',
            '2024-10-29T10:30:00Z',
            '2024-10-29T10:30:00',
            '2024-10-29 10:30:00',
            '2024-10-29'
        ]
        
        for timestamp_str in formats:
            result = self.validator._is_valid_timestamp(timestamp_str)
            assert result, f"Failed to parse timestamp: {timestamp_str}"


class TestKoboDataTransformer:
    """Test cases for KoboDataTransformer."""
    
    def setup_method(self):
        """Setup for each test method."""
        self.transformer = KoboDataTransformer()
    
    def test_transform_valid_record(self):
        """Test transformation of a valid record."""
        record = {
            '_id': 123456,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'surveyor_001',
            '_xform_id_string': 'health_survey_2024',
            'start': '2024-10-29T10:25:00.000Z',
            'end': '2024-10-29T10:30:00.000Z',
            '_geolocation': [40.7128, -74.0060],
            'survey_type': 'health_assessment',
            'demographics': {
                'age': 35,
                'gender': 'female'
            },
            'ratings': {
                'overall_satisfaction': 9,
                'service_quality': 8
            },
            'responses': {
                'question_1': 'Yes',
                'question_2': 7
            }
        }
        
        result = self.transformer.transform_record(record)
        
        assert result.is_valid
        assert result.submission_data is not None
        assert result.survey_data is not None
        assert len(result.ratings_data) > 0
        
        # Check submission data
        submission = result.submission_data
        assert submission['kobo_id'] == 123456
        assert submission['survey_id'] == 'health_survey_2024'
        assert submission['latitude'] == 40.7128
        assert submission['longitude'] == -74.0060
        assert submission['duration_minutes'] == 5  # 5 minutes between start and end
    
    def test_extract_demographics_nested(self):
        """Test extraction of nested demographics data."""
        record = {
            '_id': 123456,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'surveyor_001',
            'demographics': {
                'age': 30,
                'gender': 'male',
                'education_level': 'college',
                'income_range': '50000-75000'
            }
        }
        
        demographics = self.transformer._extract_demographics_data(record)
        
        assert demographics['age'] == 30
        assert demographics['gender'] == 'male'
        assert demographics['education_level'] == 'college'
        assert demographics['income_range'] == '50000-75000'
    
    def test_extract_demographics_flat(self):
        """Test extraction of flat demographics data."""
        record = {
            '_id': 123456,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'surveyor_001',
            'age': 25,
            'gender': 'female',
            'education': 'high_school'
        }
        
        demographics = self.transformer._extract_demographics_data(record)
        
        assert demographics['age'] == 25
        assert demographics['gender'] == 'female'
        assert demographics['education_level'] == 'high_school'
    
    def test_extract_location_data(self):
        """Test extraction of location data."""
        record = {
            'location': {
                'region': 'North America',
                'country': 'United States',
                'state': 'California',
                'city': 'San Francisco'
            }
        }
        
        location = self.transformer._extract_location_data(record)
        
        assert location['region'] == 'North America'
        assert location['country'] == 'United States'
        assert location['state_province'] == 'California'
        assert location['city'] == 'San Francisco'
    
    def test_extract_ratings_data(self):
        """Test extraction of ratings data."""
        record = {
            'ratings': {
                'overall_satisfaction': 9,
                'service_quality': 8.5,
                'value_for_money': 7
            },
            'responses': {
                'question_rating': 6,
                'text_response': 'Good service'
            }
        }
        
        ratings = self.transformer._extract_ratings_data(record, 123)
        
        # Should extract 4 ratings (3 from ratings + 1 numeric from responses)
        assert len(ratings) == 4
        
        # Check specific rating
        satisfaction_rating = next(
            (r for r in ratings if r['question_code'] == 'overall_satisfaction'), 
            None
        )
        assert satisfaction_rating is not None
        assert satisfaction_rating['rating_value'] == 9
        assert satisfaction_rating['submission_id'] == 123
    
    def test_calculate_quality_score(self):
        """Test data quality score calculation."""
        # Perfect record
        perfect_record = {
            '_id': 123,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'surveyor_001',
            'start': '2024-10-29T10:25:00.000Z',
            'end': '2024-10-29T10:30:00.000Z',
            'deviceid': 'device123',
            '_geolocation': [40.7128, -74.0060],
            'responses': {
                'q1': 'answer1',
                'q2': 'answer2',
                'q3': 'answer3'
            }
        }
        
        score = self.transformer._calculate_quality_score(perfect_record)
        assert score == 100.0
        
        # Record with missing optional fields
        partial_record = {
            '_id': 123,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'surveyor_001',
            'responses': {
                'q1': 'answer1',
                'q2': '',  # Empty response
                'q3': 'answer3'
            }
        }
        
        score = self.transformer._calculate_quality_score(partial_record)
        assert score < 100.0
    
    def test_safe_type_conversions(self):
        """Test safe type conversion methods."""
        # Test safe_int
        assert self.transformer._safe_int(42) == 42
        assert self.transformer._safe_int('42') == 42
        assert self.transformer._safe_int('42.7') == 42
        assert self.transformer._safe_int('invalid') is None
        assert self.transformer._safe_int(None) is None
        
        # Test safe_float
        assert self.transformer._safe_float(42.5) == 42.5
        assert self.transformer._safe_float('42.5') == 42.5
        assert self.transformer._safe_float('invalid') is None
        assert self.transformer._safe_float(None) is None
    
    def test_humanize_question_code(self):
        """Test question code humanization."""
        test_cases = [
            ('question_1_satisfaction', 'Satisfaction'),
            ('q_overall_rating', 'Overall Rating'),
            ('item_3_quality', 'Quality'),
            ('service_rating', 'Service Rating'),
            ('very_long_question_code', 'Very Long Question Code')
        ]
        
        for code, expected in test_cases:
            result = self.transformer._humanize_question_code(code)
            assert result == expected


class TestETLProcessor:
    """Test cases for ETLProcessor."""
    
    def setup_method(self):
        """Setup for each test method."""
        self.processor = ETLProcessor()
    
    def test_process_empty_batch(self):
        """Test processing an empty batch."""
        result = self.processor.process_batch([])
        
        assert result['stats']['processed'] == 0
        assert result['stats']['valid'] == 0
        assert result['stats']['invalid'] == 0
        assert len(result['surveys']) == 0
        assert len(result['submissions']) == 0
    
    def test_process_valid_batch(self):
        """Test processing a batch with valid records."""
        records = [
            {
                '_id': 123456,
                '_uuid': '550e8400-e29b-41d4-a716-446655440000',
                '_submission_time': '2024-10-29T10:30:00.000Z',
                '_submitted_by': 'surveyor_001',
                '_xform_id_string': 'test_survey',
                'survey_type': 'test'
            },
            {
                '_id': 123457,
                '_uuid': '550e8400-e29b-41d4-a716-446655440001',
                '_submission_time': '2024-10-29T11:30:00.000Z',
                '_submitted_by': 'surveyor_002',
                '_xform_id_string': 'test_survey',
                'survey_type': 'test'
            }
        ]
        
        result = self.processor.process_batch(records)
        
        assert result['stats']['processed'] == 2
        assert result['stats']['valid'] == 2
        assert result['stats']['invalid'] == 0
        assert len(result['surveys']) == 1  # Same survey ID
        assert len(result['submissions']) == 2
    
    def test_process_mixed_batch(self):
        """Test processing a batch with valid and invalid records."""
        records = [
            {
                '_id': 123456,
                '_uuid': '550e8400-e29b-41d4-a716-446655440000',
                '_submission_time': '2024-10-29T10:30:00.000Z',
                '_submitted_by': 'surveyor_001',
                '_xform_id_string': 'test_survey'
            },
            {
                '_id': 'invalid_id',  # Invalid ID
                '_uuid': 'invalid_uuid',  # Invalid UUID
                '_submission_time': 'invalid_time',  # Invalid time
                '_submitted_by': 'surveyor_002'
            }
        ]
        
        result = self.processor.process_batch(records)
        
        assert result['stats']['processed'] == 2
        assert result['stats']['valid'] == 1
        assert result['stats']['invalid'] == 1
        assert len(result['validation_errors']) > 0
    
    def test_reset_stats(self):
        """Test resetting processor statistics."""
        # Process some records first
        records = [{
            '_id': 123456,
            '_uuid': '550e8400-e29b-41d4-a716-446655440000',
            '_submission_time': '2024-10-29T10:30:00.000Z',
            '_submitted_by': 'surveyor_001'
        }]
        
        self.processor.process_batch(records)
        assert self.processor.stats['processed'] > 0
        
        # Reset stats
        self.processor.reset_stats()
        assert self.processor.stats['processed'] == 0
        assert self.processor.stats['valid'] == 0
        assert self.processor.stats['invalid'] == 0
        assert len(self.processor.stats['errors']) == 0


@pytest.fixture
def sample_kobo_record():
    """Fixture providing a sample Kobo record."""
    return {
        '_id': 123456789,
        '_uuid': '550e8400-e29b-41d4-a716-446655440000',
        '_submission_time': '2024-10-29T10:30:00.000Z',
        '_submitted_by': 'surveyor_001',
        '_validation_status': {},
        '_status': 'submitted_via_web',
        '_attachments': [],
        '_geolocation': [40.7128, -74.0060],
        '_tags': [],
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


class TestIntegration:
    """Integration tests for the complete ETL pipeline."""
    
    def test_end_to_end_processing(self, sample_kobo_record):
        """Test complete end-to-end processing."""
        processor = ETLProcessor()
        
        result = processor.process_batch([sample_kobo_record])
        
        # Verify overall processing
        assert result['stats']['processed'] == 1
        assert result['stats']['valid'] == 1
        assert result['stats']['invalid'] == 0
        
        # Verify survey data
        assert len(result['surveys']) == 1
        survey = result['surveys'][0]
        assert survey['survey_id'] == 'health_survey_2024'
        assert survey['survey_type'] == 'health_assessment'
        
        # Verify submission data
        assert len(result['submissions']) == 1
        submission = result['submissions'][0]
        assert submission['kobo_id'] == 123456789
        assert submission['latitude'] == 40.7128
        assert submission['longitude'] == -74.0060
        assert submission['age'] == 35
        assert submission['gender'] == 'female'
        assert submission['country'] == 'United States'
        
        # Verify ratings data
        assert len(result['ratings_data']) >= 3  # At least 3 ratings
        satisfaction_rating = next(
            (r for r in result['ratings_data'] 
             if r['question_code'] == 'overall_satisfaction'), None
        )
        assert satisfaction_rating is not None
        assert satisfaction_rating['rating_value'] == 9


if __name__ == '__main__':
    pytest.main([__file__, '-v'])