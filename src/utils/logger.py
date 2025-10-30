"""
Comprehensive logging system for the Kobo Toolkit to AWS Lambda data pipeline.
Provides structured logging with timestamps, request tracking, and performance metrics.
"""

import os
import sys
import json
import time
import uuid
import logging
import traceback
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Union
from contextlib import contextmanager
from functools import wraps

import structlog
from structlog.processors import JSONRenderer
from structlog.stdlib import LoggerFactory, PositionalArgumentsFormatter

from .config import config


class RequestContextFilter(logging.Filter):
    """Filter to add request context to log records."""
    
    def filter(self, record):
        """Add request context to the log record."""
        # Add AWS Lambda request ID if available
        if hasattr(record, 'aws_request_id'):
            record.request_id = record.aws_request_id
        elif not hasattr(record, 'request_id'):
            record.request_id = getattr(self, '_request_id', 'local')
        
        # Add timestamp in ISO format
        record.timestamp = datetime.now(timezone.utc).isoformat()
        
        return True
    
    def set_request_id(self, request_id: str):
        """Set the request ID for this filter."""
        self._request_id = request_id


class PerformanceLogger:
    """Logger for tracking performance metrics and timing."""
    
    def __init__(self, logger):
        self.logger = logger
        self.metrics = {}
    
    @contextmanager
    def time_operation(self, operation_name: str, **extra_context):
        """Context manager to time operations."""
        start_time = time.time()
        operation_id = str(uuid.uuid4())
        
        self.logger.info(
            "operation_started",
            operation=operation_name,
            operation_id=operation_id,
            **extra_context
        )
        
        try:
            yield operation_id
            duration = time.time() - start_time
            
            self.logger.info(
                "operation_completed",
                operation=operation_name,
                operation_id=operation_id,
                duration_seconds=round(duration, 3),
                status="success",
                **extra_context
            )
            
            # Store metrics
            self.metrics[operation_name] = self.metrics.get(operation_name, [])
            self.metrics[operation_name].append(duration)
            
        except Exception as e:
            duration = time.time() - start_time
            
            self.logger.error(
                "operation_failed",
                operation=operation_name,
                operation_id=operation_id,
                duration_seconds=round(duration, 3),
                status="error",
                error=str(e),
                error_type=type(e).__name__,
                **extra_context
            )
            raise
    
    def log_metrics_summary(self):
        """Log a summary of all collected metrics."""
        if not self.metrics:
            return
        
        summary = {}
        for operation, durations in self.metrics.items():
            summary[operation] = {
                "count": len(durations),
                "avg_duration": round(sum(durations) / len(durations), 3),
                "min_duration": round(min(durations), 3),
                "max_duration": round(max(durations), 3),
                "total_duration": round(sum(durations), 3)
            }
        
        self.logger.info("performance_metrics_summary", metrics=summary)


class ETLLogger:
    """Specialized logger for ETL operations with data tracking."""
    
    def __init__(self, logger):
        self.logger = logger
        self.performance = PerformanceLogger(logger)
    
    def log_data_received(self, source: str, record_count: int, **extra_context):
        """Log data reception from source."""
        self.logger.info(
            "data_received",
            source=source,
            record_count=record_count,
            event_type="data_ingestion",
            **extra_context
        )
    
    def log_data_validation(self, record_count: int, valid_count: int, 
                          invalid_count: int, validation_errors: Optional[list] = None):
        """Log data validation results."""
        self.logger.info(
            "data_validation_completed",
            total_records=record_count,
            valid_records=valid_count,
            invalid_records=invalid_count,
            validation_success_rate=round((valid_count / record_count) * 100, 2) if record_count > 0 else 0,
            event_type="data_validation"
        )
        
        if validation_errors:
            for error in validation_errors[:10]:  # Log first 10 errors
                self.logger.warning(
                    "validation_error",
                    error_details=error,
                    event_type="data_validation"
                )
    
    def log_data_transformation(self, source_count: int, transformed_count: int, 
                              transformation_type: str, **extra_context):
        """Log data transformation results."""
        self.logger.info(
            "data_transformation_completed",
            source_record_count=source_count,
            transformed_record_count=transformed_count,
            transformation_type=transformation_type,
            transformation_success_rate=round((transformed_count / source_count) * 100, 2) if source_count > 0 else 0,
            event_type="data_transformation",
            **extra_context
        )
    
    def log_data_load(self, record_count: int, table_name: str, 
                     load_type: str = "insert", **extra_context):
        """Log data loading to database."""
        self.logger.info(
            "data_load_completed",
            record_count=record_count,
            table_name=table_name,
            load_type=load_type,
            event_type="data_load",
            **extra_context
        )
    
    def log_etl_summary(self, pipeline_id: str, source_records: int, 
                       processed_records: int, loaded_records: int, 
                       errors: int, duration: float):
        """Log ETL pipeline summary."""
        self.logger.info(
            "etl_pipeline_summary",
            pipeline_id=pipeline_id,
            source_records=source_records,
            processed_records=processed_records,
            loaded_records=loaded_records,
            error_count=errors,
            duration_seconds=round(duration, 3),
            success_rate=round((loaded_records / source_records) * 100, 2) if source_records > 0 else 0,
            event_type="etl_summary"
        )


def setup_logging():
    """Setup structured logging for the application."""
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            JSONRenderer() if config.logging.format == "json" else structlog.dev.ConsoleRenderer()
        ],
        context_class=dict,
        logger_factory=LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, config.logging.level.upper())
    )
    
    # Add request context filter
    request_filter = RequestContextFilter()
    
    # Get root logger and add filter
    root_logger = logging.getLogger()
    root_logger.addFilter(request_filter)
    
    return request_filter


def get_logger(name: str = None) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


def get_etl_logger(name: str = None) -> ETLLogger:
    """Get an ETL-specific logger instance."""
    logger = get_logger(name)
    return ETLLogger(logger)


def log_exception(logger, exception: Exception, context: Dict[str, Any] = None):
    """Log an exception with full context and traceback."""
    error_context = {
        "error_type": type(exception).__name__,
        "error_message": str(exception),
        "traceback": traceback.format_exc(),
        "event_type": "error"
    }
    
    if context:
        error_context.update(context)
    
    logger.error("exception_occurred", **error_context)


def log_function_call(include_args: bool = False, include_result: bool = False):
    """Decorator to log function calls with optional arguments and results."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger(func.__module__)
            function_name = f"{func.__module__}.{func.__name__}"
            
            log_context = {
                "function": function_name,
                "event_type": "function_call"
            }
            
            if include_args:
                log_context["args"] = str(args) if args else None
                log_context["kwargs"] = kwargs if kwargs else None
            
            logger.debug("function_called", **log_context)
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                result_context = {
                    "function": function_name,
                    "duration_seconds": round(duration, 3),
                    "status": "success",
                    "event_type": "function_completed"
                }
                
                if include_result and result is not None:
                    # Truncate large results
                    result_str = str(result)
                    if len(result_str) > 1000:
                        result_str = result_str[:1000] + "... (truncated)"
                    result_context["result"] = result_str
                
                logger.debug("function_completed", **result_context)
                return result
                
            except Exception as e:
                duration = time.time() - start_time
                
                logger.error(
                    "function_failed",
                    function=function_name,
                    duration_seconds=round(duration, 3),
                    error=str(e),
                    error_type=type(e).__name__,
                    status="error",
                    event_type="function_failed"
                )
                raise
        
        return wrapper
    return decorator


# Initialize logging system
_request_filter = setup_logging()


def set_request_context(request_id: str, **extra_context):
    """Set request context for logging."""
    _request_filter.set_request_id(request_id)
    
    # Log request start
    logger = get_logger("request_handler")
    logger.info(
        "request_started",
        request_id=request_id,
        event_type="request_start",
        **extra_context
    )


def log_lambda_context(context):
    """Log AWS Lambda context information."""
    logger = get_logger("lambda_handler")
    logger.info(
        "lambda_context",
        function_name=context.function_name,
        function_version=context.function_version,
        invoked_function_arn=context.invoked_function_arn,
        memory_limit_mb=context.memory_limit_in_mb,
        remaining_time_ms=context.get_remaining_time_in_millis(),
        aws_request_id=context.aws_request_id,
        event_type="lambda_context"
    )