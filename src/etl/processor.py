"""
ETL (Extract, Transform, Load) processor for Kobo Toolkit survey data.
Transforms raw Kobo JSON data into structured PostgreSQL records.
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import re

from ..utils.logger import get_etl_logger, log_function_call, log_exception
from ..utils.config import config

logger = get_etl_logger(__name__)


@dataclass
class ValidationError:
    """Represents a data validation error."""
    field: str
    value: Any
    error_message: str
    record_id: Optional[str] = None


@dataclass
class TransformationResult:
    """Result of data transformation process."""
    survey_data: Optional[Dict]
    submission_data: Optional[Dict]
    ratings_data: List[Dict]
    attachments_data: List[Dict]
    validation_errors: List[ValidationError]
    is_valid: bool


class KoboDataValidator:
    """Validates Kobo survey data against expected schemas."""
    
    REQUIRED_FIELDS = [
        '_id', '_uuid', '_submission_time', '_submitted_by'
    ]
    
    OPTIONAL_FIELDS = [
        'start', 'end', 'today', 'deviceid', '_geolocation',
        '_attachments', '_validation_status', '_status'
    ]
    
    def __init__(self):
        self.errors = []
    
    @log_function_call()
    def validate_record(self, record: Dict) -> Tuple[bool, List[ValidationError]]:
        """Validate a single Kobo record."""
        self.errors = []
        
        # Check required fields
        for field in self.REQUIRED_FIELDS:
            if field not in record or record[field] is None:
                self.errors.append(ValidationError(
                    field=field,
                    value=record.get(field),
                    error_message=f"Required field '{field}' is missing or null",
                    record_id=str(record.get('_id', 'unknown'))
                ))
        
        # Validate data types
        self._validate_data_types(record)
        
        # Validate business rules
        self._validate_business_rules(record)
        
        is_valid = len(self.errors) == 0
        
        logger.debug("record_validation_completed",
                    record_id=record.get('_id'),
                    is_valid=is_valid,
                    error_count=len(self.errors))
        
        return is_valid, self.errors.copy()
    
    def _validate_data_types(self, record: Dict):
        """Validate data types of record fields."""
        
        # Validate ID
        if '_id' in record:
            try:
                int(record['_id'])
            except (ValueError, TypeError):
                self.errors.append(ValidationError(
                    field='_id',
                    value=record['_id'],
                    error_message="ID must be a valid integer"
                ))
        
        # Validate UUID
        if '_uuid' in record:
            try:
                uuid.UUID(record['_uuid'])
            except (ValueError, TypeError):
                self.errors.append(ValidationError(
                    field='_uuid',
                    value=record['_uuid'],
                    error_message="UUID must be a valid UUID format"
                ))
        
        # Validate timestamps
        timestamp_fields = ['_submission_time', 'start', 'end']
        for field in timestamp_fields:
            if field in record and record[field]:
                if not self._is_valid_timestamp(record[field]):
                    self.errors.append(ValidationError(
                        field=field,
                        value=record[field],
                        error_message=f"Invalid timestamp format for {field}"
                    ))
        
        # Validate geolocation
        if '_geolocation' in record and record['_geolocation']:
            if not self._is_valid_geolocation(record['_geolocation']):
                self.errors.append(ValidationError(
                    field='_geolocation',
                    value=record['_geolocation'],
                    error_message="Invalid geolocation format (should be [lat, lon])"
                ))
    
    def _validate_business_rules(self, record: Dict):
        """Validate business logic rules."""
        
        # Check submission time is not in the future
        if '_submission_time' in record:
            try:
                submission_time = self._parse_timestamp(record['_submission_time'])
                if submission_time > datetime.now(timezone.utc):
                    self.errors.append(ValidationError(
                        field='_submission_time',
                        value=record['_submission_time'],
                        error_message="Submission time cannot be in the future"
                    ))
            except:
                pass  # Already caught in data type validation
        
        # Validate start/end time relationship
        if 'start' in record and 'end' in record:
            try:
                start_time = self._parse_timestamp(record['start'])
                end_time = self._parse_timestamp(record['end'])
                if start_time >= end_time:
                    self.errors.append(ValidationError(
                        field='end',
                        value=record['end'],
                        error_message="End time must be after start time"
                    ))
            except:
                pass  # Already caught in data type validation
    
    def _is_valid_timestamp(self, timestamp_str: str) -> bool:
        """Check if timestamp string is valid ISO format."""
        try:
            self._parse_timestamp(timestamp_str)
            return True
        except:
            return False
    
    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """Parse timestamp string to datetime object."""
        # Handle various timestamp formats
        formats = [
            '%Y-%m-%dT%H:%M:%S.%fZ',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d'
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(timestamp_str, fmt)
                # Add timezone if not present
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except ValueError:
                continue
        
        raise ValueError(f"Unable to parse timestamp: {timestamp_str}")
    
    def _is_valid_geolocation(self, geolocation: Any) -> bool:
        """Check if geolocation is valid [lat, lon] format."""
        try:
            if isinstance(geolocation, list) and len(geolocation) == 2:
                lat, lon = float(geolocation[0]), float(geolocation[1])
                return -90 <= lat <= 90 and -180 <= lon <= 180
            return False
        except (ValueError, TypeError, IndexError):
            return False


class KoboDataTransformer:
    """Transforms Kobo survey data into database-ready format."""
    
    def __init__(self):
        self.validator = KoboDataValidator()
    
    @log_function_call()
    def transform_record(self, record: Dict) -> TransformationResult:
        """Transform a single Kobo record into database format."""
        
        # Validate record first
        is_valid, validation_errors = self.validator.validate_record(record)
        
        if not is_valid and not config.enable_data_validation:
            logger.warning("invalid_record_processed",
                          record_id=record.get('_id'),
                          error_count=len(validation_errors))
        elif not is_valid:
            logger.error("invalid_record_rejected",
                        record_id=record.get('_id'),
                        error_count=len(validation_errors))
            return TransformationResult(
                survey_data=None,
                submission_data=None,
                ratings_data=[],
                attachments_data=[],
                validation_errors=validation_errors,
                is_valid=False
            )
        
        try:
            # Extract survey information
            survey_data = self._extract_survey_data(record)
            
            # Transform submission data
            submission_data = self._transform_submission_data(record)
            
            # Extract ratings data
            ratings_data = self._extract_ratings_data(record, submission_data['kobo_id'])
            
            # Extract attachments data
            attachments_data = self._extract_attachments_data(record)
            
            logger.debug("record_transformation_completed",
                        record_id=record.get('_id'),
                        ratings_count=len(ratings_data),
                        attachments_count=len(attachments_data))
            
            return TransformationResult(
                survey_data=survey_data,
                submission_data=submission_data,
                ratings_data=ratings_data,
                attachments_data=attachments_data,
                validation_errors=validation_errors,
                is_valid=True
            )
            
        except Exception as e:
            log_exception(logger, e, {
                "operation": "transform_record",
                "record_id": record.get('_id')
            })
            
            return TransformationResult(
                survey_data=None,
                submission_data=None,
                ratings_data=[],
                attachments_data=[],
                validation_errors=[ValidationError(
                    field="general",
                    value=str(record.get('_id')),
                    error_message=f"Transformation failed: {str(e)}"
                )],
                is_valid=False
            )
    
    def _extract_survey_data(self, record: Dict) -> Dict:
        """Extract survey metadata from record."""
        return {
            'survey_id': record.get('_xform_id_string', 'unknown'),
            'form_id': record.get('_xform_id_string', 'unknown'),
            'title': self._extract_survey_title(record),
            'survey_type': record.get('survey_type', 'general'),
            'version': record.get('__version__', '1.0'),
            'created_date': datetime.now(timezone.utc),
            'updated_date': datetime.now(timezone.utc),
            'is_active': True
        }
    
    def _extract_survey_title(self, record: Dict) -> str:
        """Extract or generate survey title."""
        # Try various fields that might contain title
        title_fields = ['title', 'survey_title', 'form_title', '_xform_id_string']
        
        for field in title_fields:
            if field in record and record[field]:
                return str(record[field])
        
        # Generate title from survey type or form ID
        survey_type = record.get('survey_type', 'Survey')
        return f"{survey_type.title()} - {record.get('_xform_id_string', 'Unknown')}"
    
    def _transform_submission_data(self, record: Dict) -> Dict:
        """Transform submission data into database format."""
        
        # Parse timestamps
        submission_time = self._safe_parse_timestamp(record.get('_submission_time'))
        start_time = self._safe_parse_timestamp(record.get('start'))
        end_time = self._safe_parse_timestamp(record.get('end'))
        
        # Calculate duration
        duration_minutes = None
        if start_time and end_time:
            duration = end_time - start_time
            duration_minutes = int(duration.total_seconds() / 60)
        
        # Extract location data
        location_data = self._extract_location_data(record)
        demographics_data = self._extract_demographics_data(record)
        
        # Extract geolocation
        geolocation = record.get('_geolocation', [])
        latitude = longitude = None
        if isinstance(geolocation, list) and len(geolocation) >= 2:
            try:
                latitude = float(geolocation[0])
                longitude = float(geolocation[1])
            except (ValueError, TypeError):
                pass
        
        # Generate UUID if not present
        submission_uuid = record.get('_uuid')
        if not submission_uuid:
            submission_uuid = str(uuid.uuid4())
        
        return {
            'submission_uuid': submission_uuid,
            'kobo_id': int(record['_id']),
            'survey_id': record.get('_xform_id_string', 'unknown'),
            'submission_time': submission_time,
            'submitted_by': record.get('_submitted_by'),
            'device_id': record.get('deviceid'),
            'status': record.get('_status', 'submitted'),
            'validation_status': self._extract_validation_status(record),
            'latitude': latitude,
            'longitude': longitude,
            'start_time': start_time,
            'end_time': end_time,
            'duration_minutes': duration_minutes,
            'region': location_data.get('region'),
            'country': location_data.get('country'),
            'state_province': location_data.get('state_province'),
            'city': location_data.get('city'),
            'age': demographics_data.get('age'),
            'gender': demographics_data.get('gender'),
            'education_level': demographics_data.get('education_level'),
            'income_range': demographics_data.get('income_range'),
            'responses': self._extract_responses_json(record),
            'raw_data': record,
            'processed_date': datetime.now(timezone.utc),
            'processing_version': '1.0',
            'data_quality_score': self._calculate_quality_score(record)
        }
    
    def _extract_location_data(self, record: Dict) -> Dict:
        """Extract normalized location data."""
        location_data = {}
        
        # Try to extract from nested location object
        if 'location' in record and isinstance(record['location'], dict):
            loc = record['location']
            location_data = {
                'region': loc.get('region'),
                'country': loc.get('country'),
                'state_province': loc.get('state', loc.get('province')),
                'city': loc.get('city')
            }
        
        # Try to extract from flat fields
        location_fields = {
            'region': ['region', 'area', 'zone'],
            'country': ['country', 'nation'],
            'state_province': ['state', 'province', 'admin1'],
            'city': ['city', 'town', 'locality', 'admin2']
        }
        
        for key, possible_fields in location_fields.items():
            if not location_data.get(key):
                for field in possible_fields:
                    if field in record and record[field]:
                        location_data[key] = str(record[field])
                        break
        
        return location_data
    
    def _extract_demographics_data(self, record: Dict) -> Dict:
        """Extract demographic information."""
        demographics = {}
        
        # Try nested demographics object first
        if 'demographics' in record and isinstance(record['demographics'], dict):
            demo = record['demographics']
            demographics = {
                'age': self._safe_int(demo.get('age')),
                'gender': demo.get('gender'),
                'education_level': demo.get('education_level', demo.get('education')),
                'income_range': demo.get('income_range', demo.get('income'))
            }
        
        # Try flat fields
        demo_fields = {
            'age': ['age', 'respondent_age'],
            'gender': ['gender', 'sex'],
            'education_level': ['education', 'education_level', 'schooling'],
            'income_range': ['income', 'income_range', 'income_level']
        }
        
        for key, possible_fields in demo_fields.items():
            if not demographics.get(key):
                for field in possible_fields:
                    if field in record and record[field]:
                        if key == 'age':
                            demographics[key] = self._safe_int(record[field])
                        else:
                            demographics[key] = str(record[field])
                        break
        
        return demographics
    
    def _extract_ratings_data(self, record: Dict, submission_id: int) -> List[Dict]:
        """Extract rating/scoring data into separate records."""
        ratings = []
        
        # Extract from ratings object
        if 'ratings' in record and isinstance(record['ratings'], dict):
            for question, value in record['ratings'].items():
                rating_value = self._safe_float(value)
                if rating_value is not None:
                    ratings.append({
                        'submission_id': submission_id,
                        'question_code': question,
                        'question_text': self._humanize_question_code(question),
                        'rating_value': rating_value,
                        'rating_scale_min': 1,
                        'rating_scale_max': 10,
                        'category': 'rating'
                    })
        
        # Extract numeric responses that look like ratings
        if 'responses' in record and isinstance(record['responses'], dict):
            for question, value in record['responses'].items():
                rating_value = self._safe_float(value)
                if rating_value is not None and 1 <= rating_value <= 10:
                    ratings.append({
                        'submission_id': submission_id,
                        'question_code': question,
                        'question_text': self._humanize_question_code(question),
                        'rating_value': rating_value,
                        'rating_scale_min': 1,
                        'rating_scale_max': 10,
                        'category': 'response_rating'
                    })
        
        return ratings
    
    def _extract_attachments_data(self, record: Dict) -> List[Dict]:
        """Extract attachment metadata."""
        attachments = []
        
        if '_attachments' in record and isinstance(record['_attachments'], list):
            for attachment in record['_attachments']:
                if isinstance(attachment, dict):
                    attachments.append({
                        'filename': attachment.get('filename', 'unknown'),
                        'mimetype': attachment.get('mimetype'),
                        'file_size': self._safe_int(attachment.get('size')),
                        's3_bucket': None,  # To be filled by file processor
                        's3_key': None,     # To be filled by file processor
                        'upload_date': datetime.now(timezone.utc)
                    })
        
        return attachments
    
    def _extract_responses_json(self, record: Dict) -> Dict:
        """Extract and clean responses data."""
        responses = {}
        
        # Include all fields that look like responses
        exclude_fields = {
            '_id', '_uuid', '_submission_time', '_submitted_by', '_validation_status',
            '_status', '_attachments', '_geolocation', '_tags', '_notes',
            'start', 'end', 'today', 'deviceid', 'meta/instanceID'
        }
        
        for key, value in record.items():
            if key not in exclude_fields and not key.startswith('_'):
                responses[key] = value
        
        return responses
    
    def _extract_validation_status(self, record: Dict) -> str:
        """Extract validation status from record."""
        validation = record.get('_validation_status', {})
        if isinstance(validation, dict):
            if validation.get('by_whom'):
                return 'validated'
            return 'pending'
        return 'not_validated'
    
    def _calculate_quality_score(self, record: Dict) -> float:
        """Calculate data quality score (0-100)."""
        score = 100.0
        
        # Check required fields
        required_fields = ['_id', '_uuid', '_submission_time', '_submitted_by']
        missing_required = sum(1 for field in required_fields if not record.get(field))
        score -= missing_required * 25  # 25 points per missing required field
        
        # Check optional useful fields
        useful_fields = ['start', 'end', 'deviceid', '_geolocation']
        missing_useful = sum(1 for field in useful_fields if not record.get(field))
        score -= missing_useful * 5  # 5 points per missing useful field
        
        # Check response completeness
        responses = record.get('responses', {})
        if isinstance(responses, dict):
            empty_responses = sum(1 for v in responses.values() if not v)
            total_responses = len(responses)
            if total_responses > 0:
                completeness = (total_responses - empty_responses) / total_responses
                score *= completeness
        
        return max(0.0, min(100.0, score))
    
    def _safe_parse_timestamp(self, timestamp_str: Any) -> Optional[datetime]:
        """Safely parse timestamp string."""
        if not timestamp_str:
            return None
        try:
            return self.validator._parse_timestamp(str(timestamp_str))
        except:
            return None
    
    def _safe_int(self, value: Any) -> Optional[int]:
        """Safely convert value to integer."""
        if value is None or value == '':
            return None
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return None
    
    def _safe_float(self, value: Any) -> Optional[float]:
        """Safely convert value to float."""
        if value is None or value == '':
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None
    
    def _humanize_question_code(self, question_code: str) -> str:
        """Convert question code to human-readable text."""
        # Replace underscores with spaces and title case
        humanized = question_code.replace('_', ' ').replace('-', ' ')
        # Remove common prefixes
        humanized = re.sub(r'^(question|q|item)[\s_-]*\d*[\s_-]*', '', humanized, flags=re.IGNORECASE)
        return humanized.title().strip()


class ETLProcessor:
    """Main ETL processor for Kobo survey data."""
    
    def __init__(self):
        self.transformer = KoboDataTransformer()
        self.stats = {
            'processed': 0,
            'valid': 0,
            'invalid': 0,
            'errors': []
        }
    
    @log_function_call()
    def process_batch(self, records: List[Dict]) -> Dict:
        """Process a batch of Kobo records."""
        
        if not records:
            return self._get_processing_results()
        
        logger.info("etl_batch_started", record_count=len(records))
        
        with logger.performance.time_operation("etl_batch_processing", 
                                              record_count=len(records)):
            
            surveys = {}
            submissions = []
            ratings = []
            attachments = []
            validation_errors = []
            
            for record in records:
                try:
                    result = self.transformer.transform_record(record)
                    
                    self.stats['processed'] += 1
                    
                    if result.is_valid:
                        self.stats['valid'] += 1
                        
                        # Collect survey data
                        survey_id = result.survey_data['survey_id']
                        if survey_id not in surveys:
                            surveys[survey_id] = result.survey_data
                        
                        # Collect other data
                        submissions.append(result.submission_data)
                        ratings.extend(result.ratings_data)
                        attachments.extend(result.attachments_data)
                    else:
                        self.stats['invalid'] += 1
                        validation_errors.extend(result.validation_errors)
                        
                except Exception as e:
                    self.stats['invalid'] += 1
                    self.stats['errors'].append({
                        'record_id': record.get('_id', 'unknown'),
                        'error': str(e)
                    })
                    log_exception(logger, e, {
                        "operation": "process_record",
                        "record_id": record.get('_id')
                    })
        
        # Log processing results
        logger.log_data_transformation(
            source_count=len(records),
            transformed_count=self.stats['valid'],
            transformation_type="kobo_to_postgresql"
        )
        
        return {
            'surveys': list(surveys.values()),
            'submissions': submissions,
            'ratings': ratings,
            'attachments': attachments,
            'validation_errors': validation_errors,
            'stats': self.stats.copy()
        }
    
    def _get_processing_results(self) -> Dict:
        """Get current processing results."""
        return {
            'surveys': [],
            'submissions': [],
            'ratings': [],
            'attachments': [],
            'validation_errors': [],
            'stats': self.stats.copy()
        }
    
    def reset_stats(self):
        """Reset processing statistics."""
        self.stats = {
            'processed': 0,
            'valid': 0,
            'invalid': 0,
            'errors': []
        }