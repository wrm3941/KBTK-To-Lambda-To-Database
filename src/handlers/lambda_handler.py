"""
AWS Lambda handler for processing Kobo Toolkit survey data.
Main entry point for the data pipeline.
"""

import json
import time
import uuid
from typing import Dict, Any, List
import traceback

from ..database.manager import db_manager, SurveyRepository, SubmissionRepository
from ..etl.processor import ETLProcessor
from ..utils.logger import get_logger, get_etl_logger, set_request_context, log_lambda_context, log_exception
from ..utils.config import config
from ..utils.cloudwatch import emit_processing_metrics, emit_error_metrics, flush_metrics, is_cloudwatch_enabled

# Initialize components
logger = get_logger(__name__)
etl_logger = get_etl_logger(__name__)
etl_processor = ETLProcessor()
survey_repo = SurveyRepository(db_manager)
submission_repo = SubmissionRepository(db_manager)


def lambda_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    """
    Main Lambda handler for Kobo Toolkit data processing.
    
    Expected event structure:
    {
        "httpMethod": "POST",
        "body": "[{kobo_record1}, {kobo_record2}, ...]",
        "headers": {...},
        "requestContext": {...}
    }
    """
    
    # Initialize request context
    request_id = str(uuid.uuid4())
    if hasattr(context, 'aws_request_id'):
        request_id = context.aws_request_id
    
    set_request_context(request_id)
    log_lambda_context(context)
    
    pipeline_start_time = time.time()
    
    try:
        logger.info("lambda_invocation_started",
                   function_name=context.function_name,
                   remaining_time_ms=context.get_remaining_time_in_millis())
        
        # Parse and validate input
        kobo_records = parse_input(event)
        if not kobo_records:
            return create_response(400, {"error": "No valid records found in request"})
        
        logger.info("input_parsed", record_count=len(kobo_records))
        
        # Process the data through ETL pipeline
        with etl_logger.performance.time_operation("full_pipeline_processing"):
            processing_result = process_kobo_data(kobo_records, request_id)
        
        # Log final results
        pipeline_duration = time.time() - pipeline_start_time
        
        # Emit CloudWatch metrics if enabled
        processing_stats = {
            'duration_ms': pipeline_duration * 1000,
            'records_processed': processing_result['stats']['valid'],
            'validation_errors': processing_result['stats']['invalid'],
            'quality_score': processing_result.get('avg_quality_score', 100.0)
        }
        
        emit_processing_metrics(processing_stats, request_id)
        
        etl_logger.log_etl_summary(
            pipeline_id=request_id,
            source_records=len(kobo_records),
            processed_records=processing_result['stats']['valid'],
            loaded_records=processing_result['loaded_count'],
            errors=processing_result['stats']['invalid'],
            duration=pipeline_duration
        )
        
        # Log performance metrics
        etl_logger.performance.log_metrics_summary()
        
        # Flush any batched CloudWatch metrics
        flush_metrics()
        
        # Log CloudWatch status for debugging
        if config.monitoring.enable_cloudwatch_metrics:
            logger.debug("cloudwatch_metrics_enabled", 
                        status=is_cloudwatch_enabled())
        else:
            logger.debug("cloudwatch_metrics_disabled_by_config")
        
        # Return success response
        return create_response(200, {
            "message": "Data processed successfully",
            "pipeline_id": request_id,
            "processed_records": processing_result['stats']['valid'],
            "loaded_records": processing_result['loaded_count'],
            "errors": processing_result['stats']['invalid'],
            "duration_seconds": round(pipeline_duration, 3),
            "cloudwatch_enabled": is_cloudwatch_enabled()
        })
        
    except Exception as e:
        pipeline_duration = time.time() - pipeline_start_time
        
        # Emit error metrics if CloudWatch is enabled
        emit_error_metrics(
            error_type=type(e).__name__,
            error_message=str(e),
            duration_ms=pipeline_duration * 1000,
            request_id=request_id
        )
        
        log_exception(logger, e, {
            "operation": "lambda_handler",
            "request_id": request_id,
            "duration_seconds": round(pipeline_duration, 3)
        })
        
        # Flush any batched CloudWatch metrics
        flush_metrics()
        
        return create_response(500, {
            "error": "Internal processing error",
            "pipeline_id": request_id,
            "duration_seconds": round(pipeline_duration, 3),
            "cloudwatch_enabled": is_cloudwatch_enabled()
        })


def parse_input(event: Dict[str, Any]) -> List[Dict]:
    """Parse and validate Lambda event input."""
    
    try:
        # Handle different event sources
        if event.get('httpMethod') == 'POST':
            # API Gateway event
            body = event.get('body', '[]')
            if isinstance(body, str):
                records = json.loads(body)
            else:
                records = body
                
        elif 'Records' in event:
            # SQS or SNS event
            records = []
            for record in event['Records']:
                if 'Sns' in record:
                    # SNS message
                    message = json.loads(record['Sns']['Message'])
                    if isinstance(message, list):
                        records.extend(message)
                    else:
                        records.append(message)
                elif 'body' in record:
                    # SQS message
                    message = json.loads(record['body'])
                    if isinstance(message, list):
                        records.extend(message)
                    else:
                        records.append(message)
        else:
            # Direct invocation
            records = event.get('records', event.get('data', []))
        
        # Ensure we have a list
        if not isinstance(records, list):
            records = [records] if records else []
        
        # Filter out empty records
        valid_records = [r for r in records if r and isinstance(r, dict)]
        
        logger.debug("input_parsing_completed",
                    raw_record_count=len(records) if isinstance(records, list) else 1,
                    valid_record_count=len(valid_records))
        
        return valid_records
        
    except json.JSONDecodeError as e:
        logger.error("json_parsing_failed", error=str(e))
        raise ValueError(f"Invalid JSON in request body: {str(e)}")
    except Exception as e:
        logger.error("input_parsing_failed", error=str(e))
        raise ValueError(f"Failed to parse input: {str(e)}")


def process_kobo_data(records: List[Dict], pipeline_id: str) -> Dict[str, Any]:
    """Process Kobo data through the ETL pipeline."""
    
    etl_logger.log_data_received("kobo_toolkit", len(records), pipeline_id=pipeline_id)
    
    # Transform data
    with etl_logger.performance.time_operation("data_transformation"):
        transformation_result = etl_processor.process_batch(records)
    
    # Log validation results
    stats = transformation_result['stats']
    etl_logger.log_data_validation(
        record_count=stats['processed'],
        valid_count=stats['valid'],
        invalid_count=stats['invalid'],
        validation_errors=[{
            'field': err.field,
            'message': err.error_message,
            'record_id': err.record_id
        } for err in transformation_result['validation_errors'][:10]]  # First 10 errors
    )
    
    # Load data to database
    loaded_count = 0
    try:
        with etl_logger.performance.time_operation("data_loading"):
            loaded_count = load_data_to_database(transformation_result)
        
        etl_logger.log_data_load(loaded_count, "submissions", pipeline_id=pipeline_id)
        
    except Exception as e:
        log_exception(logger, e, {
            "operation": "data_loading",
            "pipeline_id": pipeline_id
        })
        raise
    
    # Store processing results
    transformation_result['loaded_count'] = loaded_count
    transformation_result['pipeline_id'] = pipeline_id
    
    return transformation_result


def load_data_to_database(transformation_result: Dict) -> int:
    """Load transformed data to the database."""
    
    loaded_count = 0
    
    try:
        # Test database connection
        if not db_manager.test_connection():
            raise Exception("Database connection test failed")
        
        # Process surveys first
        for survey_data in transformation_result['surveys']:
            survey_repo.get_or_create_survey(survey_data)
        
        logger.debug("surveys_processed", count=len(transformation_result['surveys']))
        
        # Bulk insert submissions
        if transformation_result['submissions']:
            with etl_logger.performance.time_operation("bulk_insert_submissions"):
                loaded_count = submission_repo.bulk_create_submissions(
                    transformation_result['submissions']
                )
        
        # Insert ratings data
        if transformation_result['ratings']:
            with etl_logger.performance.time_operation("bulk_insert_ratings"):
                db_manager.bulk_insert('ratings', transformation_result['ratings'])
        
        logger.debug("ratings_processed", count=len(transformation_result['ratings']))
        
        # Insert attachments data
        if transformation_result['attachments']:
            with etl_logger.performance.time_operation("bulk_insert_attachments"):
                db_manager.bulk_insert('attachments', transformation_result['attachments'])
        
        logger.debug("attachments_processed", count=len(transformation_result['attachments']))
        
        logger.info("database_loading_completed",
                   submissions=loaded_count,
                   ratings=len(transformation_result['ratings']),
                   attachments=len(transformation_result['attachments']))
        
        return loaded_count
        
    except Exception as e:
        logger.error("database_loading_failed", error=str(e))
        raise


def create_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Create standardized Lambda response."""
    
    response = {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        },
        "body": json.dumps(body, default=str)
    }
    
    logger.debug("response_created", status_code=status_code)
    
    return response


def health_check_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    """Health check endpoint for monitoring."""
    
    set_request_context(context.aws_request_id if hasattr(context, 'aws_request_id') else str(uuid.uuid4()))
    
    try:
        # Test database connection
        db_healthy = db_manager.test_connection()
        
        # Check configuration
        config_healthy = bool(
            config.database.host and 
            config.database.database and 
            config.database.username
        )
        
        overall_healthy = db_healthy and config_healthy
        
        health_data = {
            "status": "healthy" if overall_healthy else "unhealthy",
            "timestamp": time.time(),
            "checks": {
                "database": "healthy" if db_healthy else "unhealthy",
                "configuration": "healthy" if config_healthy else "unhealthy"
            },
            "environment": config.environment.value,
            "version": "1.0"
        }
        
        status_code = 200 if overall_healthy else 503
        
        logger.info("health_check_completed", 
                   status=health_data["status"],
                   db_healthy=db_healthy,
                   config_healthy=config_healthy)
        
        return create_response(status_code, health_data)
        
    except Exception as e:
        log_exception(logger, e, {"operation": "health_check"})
        
        return create_response(503, {
            "status": "unhealthy",
            "timestamp": time.time(),
            "error": str(e)
        })


# For local testing
if __name__ == "__main__":
    # Load sample data for local testing
    import os
    
    sample_file = os.path.join(
        os.path.dirname(__file__), 
        "..", "..", "sample_data", "kobo_sample_data.json"
    )
    
    if os.path.exists(sample_file):
        with open(sample_file, 'r') as f:
            sample_data = json.load(f)
        
        # Mock Lambda context
        class MockContext:
            def __init__(self):
                self.function_name = "kobo-pipeline-local"
                self.function_version = "1.0"
                self.invoked_function_arn = "arn:aws:lambda:local"
                self.memory_limit_in_mb = 512
                self.aws_request_id = str(uuid.uuid4())
            
            def get_remaining_time_in_millis(self):
                return 300000  # 5 minutes
        
        # Test with sample data
        test_event = {
            "httpMethod": "POST",
            "body": json.dumps(sample_data)
        }
        
        result = lambda_handler(test_event, MockContext())
        print(json.dumps(result, indent=2))
    else:
        print("Sample data file not found. Please ensure kobo_sample_data.json exists.")