"""
Database connection and operations manager for the Kobo Toolkit data pipeline.
Handles PostgreSQL connections, transactions, and data access operations.
"""

import os
import time
from contextlib import contextmanager
from typing import Optional, Dict, Any, List, Union
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
import psycopg2
from psycopg2.extras import RealDictCursor

from .models import Base, Survey, Submission, Rating, Attachment, ProcessingLog, DataQualityMetric
from ..utils.config import config
from ..utils.logger import get_logger, log_exception, log_function_call

logger = get_logger(__name__)


class DatabaseManager:
    """
    Database connection and operations manager.
    Handles connection pooling, transactions, and common database operations.
    """
    
    def __init__(self):
        """Initialize database manager with configuration."""
        self.engine = None
        self.session_factory = None
        self._initialize_engine()
    
    def _initialize_engine(self):
        """Initialize SQLAlchemy engine with connection pooling."""
        try:
            # Build connection string
            connection_string = config.database.connection_string
            
            # Engine configuration
            engine_config = {
                'echo': config.logging.log_sql_queries,
                'pool_size': config.database.max_connections,
                'max_overflow': 20,
                'pool_timeout': config.database.connection_timeout,
                'pool_recycle': 3600,  # Recycle connections after 1 hour
                'pool_pre_ping': True,  # Validate connections before use
            }
            
            # Special handling for local development
            if config.is_local():
                engine_config.update({
                    'poolclass': StaticPool,
                    'connect_args': {
                        'connect_timeout': config.database.connection_timeout,
                        'sslmode': config.database.ssl_mode
                    }
                })
            
            self.engine = create_engine(connection_string, **engine_config)
            self.session_factory = sessionmaker(bind=self.engine)
            
            logger.info(
                "database_engine_initialized",
                host=config.database.host,
                database=config.database.database,
                pool_size=config.database.max_connections
            )
            
        except Exception as e:
            logger.error(
                "database_engine_initialization_failed",
                error=str(e),
                host=config.database.host,
                database=config.database.database
            )
            raise
    
    @contextmanager
    def get_session(self):
        """
        Context manager for database sessions with automatic transaction management.
        """
        session = self.session_factory()
        try:
            yield session
            session.commit()
            logger.debug("database_session_committed")
        except Exception as e:
            session.rollback()
            logger.error("database_session_rollback", error=str(e))
            raise
        finally:
            session.close()
    
    @contextmanager
    def get_raw_connection(self):
        """
        Context manager for raw psycopg2 connections for bulk operations.
        """
        connection = None
        try:
            connection = psycopg2.connect(
                host=config.database.host,
                port=config.database.port,
                database=config.database.database,
                user=config.database.username,
                password=config.database.password,
                sslmode=config.database.ssl_mode,
                connect_timeout=config.database.connection_timeout
            )
            yield connection
            connection.commit()
        except Exception as e:
            if connection:
                connection.rollback()
            raise
        finally:
            if connection:
                connection.close()
    
    @log_function_call()
    def test_connection(self) -> bool:
        """Test database connectivity."""
        try:
            with self.get_session() as session:
                session.execute(text("SELECT 1"))
                logger.info("database_connection_test_successful")
                return True
        except Exception as e:
            log_exception(logger, e, {"operation": "test_connection"})
            return False
    
    @log_function_call()
    def create_tables(self, drop_existing: bool = False):
        """Create all database tables."""
        try:
            if drop_existing:
                logger.warning("dropping_all_tables")
                Base.metadata.drop_all(self.engine)
            
            Base.metadata.create_all(self.engine)
            
            # Create views and indexes
            self._create_views_and_indexes()
            
            logger.info("database_tables_created", drop_existing=drop_existing)
            
        except Exception as e:
            log_exception(logger, e, {"operation": "create_tables"})
            raise
    
    def _create_views_and_indexes(self):
        """Create database views and performance indexes."""
        try:
            with self.get_session() as session:
                # Import the SQL from models
                from .models import DASHBOARD_VIEWS_SQL, PERFORMANCE_INDEXES_SQL
                
                # Execute views
                for statement in DASHBOARD_VIEWS_SQL.split(';'):
                    if statement.strip():
                        session.execute(text(statement))
                
                # Execute indexes (with error handling for existing indexes)
                for statement in PERFORMANCE_INDEXES_SQL.split(';'):
                    if statement.strip():
                        try:
                            session.execute(text(statement))
                        except SQLAlchemyError as e:
                            if "already exists" not in str(e).lower():
                                logger.warning("index_creation_failed", 
                                             statement=statement[:100], 
                                             error=str(e))
                
                logger.info("database_views_and_indexes_created")
                
        except Exception as e:
            log_exception(logger, e, {"operation": "create_views_and_indexes"})
            # Don't raise - views and indexes are not critical for basic operation
    
    @log_function_call()
    def execute_query(self, query: str, parameters: Optional[Dict] = None) -> List[Dict]:
        """Execute a raw SQL query and return results."""
        try:
            with self.get_raw_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(query, parameters or {})
                    if cursor.description:
                        results = [dict(row) for row in cursor.fetchall()]
                        logger.debug("query_executed", 
                                   query=query[:100], 
                                   result_count=len(results))
                        return results
                    return []
        except Exception as e:
            log_exception(logger, e, {
                "operation": "execute_query",
                "query": query[:100]
            })
            raise
    
    @log_function_call()
    def bulk_insert(self, table_name: str, records: List[Dict], 
                   batch_size: int = 1000) -> int:
        """
        Perform bulk insert operations for large datasets.
        """
        if not records:
            return 0
        
        try:
            inserted_count = 0
            
            with self.get_raw_connection() as conn:
                with conn.cursor() as cursor:
                    # Process in batches
                    for i in range(0, len(records), batch_size):
                        batch = records[i:i + batch_size]
                        
                        # Generate placeholders and values
                        columns = list(batch[0].keys())
                        placeholders = ', '.join(['%s'] * len(columns))
                        column_names = ', '.join(columns)
                        
                        query = f"""
                        INSERT INTO {table_name} ({column_names})
                        VALUES ({placeholders})
                        ON CONFLICT DO NOTHING
                        """
                        
                        # Prepare batch data
                        batch_data = [
                            [record.get(col) for col in columns]
                            for record in batch
                        ]
                        
                        cursor.executemany(query, batch_data)
                        batch_inserted = cursor.rowcount
                        inserted_count += batch_inserted
                        
                        logger.debug("bulk_insert_batch_completed",
                                   table=table_name,
                                   batch_size=len(batch),
                                   batch_inserted=batch_inserted)
            
            logger.info("bulk_insert_completed",
                       table=table_name,
                       total_records=len(records),
                       inserted_count=inserted_count)
            
            return inserted_count
            
        except Exception as e:
            log_exception(logger, e, {
                "operation": "bulk_insert",
                "table": table_name,
                "record_count": len(records)
            })
            raise


class SurveyRepository:
    """Repository for survey-related database operations."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    @log_function_call()
    def get_or_create_survey(self, survey_data: Dict) -> Survey:
        """Get existing survey or create new one."""
        try:
            with self.db.get_session() as session:
                survey = session.query(Survey).filter(
                    Survey.survey_id == survey_data['survey_id']
                ).first()
                
                if not survey:
                    survey = Survey(**survey_data)
                    session.add(survey)
                    session.flush()
                    logger.info("survey_created", survey_id=survey_data['survey_id'])
                else:
                    # Update if needed
                    for key, value in survey_data.items():
                        if hasattr(survey, key) and key != 'id':
                            setattr(survey, key, value)
                    logger.debug("survey_updated", survey_id=survey_data['survey_id'])
                
                return survey
                
        except Exception as e:
            log_exception(logger, e, {
                "operation": "get_or_create_survey",
                "survey_id": survey_data.get('survey_id')
            })
            raise
    
    @log_function_call()
    def get_survey_stats(self, survey_id: str) -> Dict:
        """Get statistics for a specific survey."""
        try:
            query = """
            SELECT 
                s.survey_id,
                s.title,
                COUNT(sub.id) as total_submissions,
                MAX(sub.submission_time) as latest_submission,
                MIN(sub.submission_time) as earliest_submission,
                AVG(sub.duration_minutes) as avg_duration,
                COUNT(DISTINCT sub.submitted_by) as unique_submitters
            FROM surveys s
            LEFT JOIN submissions sub ON s.survey_id = sub.survey_id
            WHERE s.survey_id = %(survey_id)s
            GROUP BY s.survey_id, s.title
            """
            
            results = self.db.execute_query(query, {"survey_id": survey_id})
            return results[0] if results else {}
            
        except Exception as e:
            log_exception(logger, e, {
                "operation": "get_survey_stats",
                "survey_id": survey_id
            })
            raise


class SubmissionRepository:
    """Repository for submission-related database operations."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    @log_function_call()
    def create_submission(self, submission_data: Dict) -> Submission:
        """Create a new submission record."""
        try:
            with self.db.get_session() as session:
                submission = Submission(**submission_data)
                session.add(submission)
                session.flush()
                
                logger.info("submission_created", 
                           submission_uuid=str(submission.submission_uuid),
                           kobo_id=submission.kobo_id)
                
                return submission
                
        except IntegrityError as e:
            if "unique" in str(e).lower():
                logger.warning("submission_already_exists", 
                             kobo_id=submission_data.get('kobo_id'))
                # Return existing submission
                with self.db.get_session() as session:
                    return session.query(Submission).filter(
                        Submission.kobo_id == submission_data['kobo_id']
                    ).first()
            raise
        except Exception as e:
            log_exception(logger, e, {
                "operation": "create_submission",
                "kobo_id": submission_data.get('kobo_id')
            })
            raise
    
    @log_function_call()
    def bulk_create_submissions(self, submissions: List[Dict]) -> int:
        """Bulk create submission records."""
        try:
            return self.db.bulk_insert('submissions', submissions)
        except Exception as e:
            log_exception(logger, e, {
                "operation": "bulk_create_submissions",
                "count": len(submissions)
            })
            raise
    
    @log_function_call()
    def get_recent_submissions(self, survey_id: str, days: int = 30) -> List[Dict]:
        """Get recent submissions for a survey."""
        try:
            query = """
            SELECT *
            FROM submissions
            WHERE survey_id = %(survey_id)s
            AND submission_time >= CURRENT_DATE - INTERVAL '%(days)s days'
            ORDER BY submission_time DESC
            """
            
            return self.db.execute_query(query, {
                "survey_id": survey_id,
                "days": days
            })
            
        except Exception as e:
            log_exception(logger, e, {
                "operation": "get_recent_submissions",
                "survey_id": survey_id
            })
            raise


# Global database manager instance
db_manager = DatabaseManager()