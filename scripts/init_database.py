#!/usr/bin/env python3
"""
Database initialization script for Kobo Toolkit data pipeline.
Creates tables, views, and indexes in PostgreSQL database.
"""

import argparse
import json
import sys
import os
from sqlalchemy import create_engine, text

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

try:
    import boto3
    from botocore.exceptions import ClientError
    from database.models import Base, DASHBOARD_VIEWS_SQL, PERFORMANCE_INDEXES_SQL
    from database.manager import DatabaseManager
    from utils.logger import get_logger, setup_logging
    from utils.config import Config, Environment
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Please ensure all dependencies are installed: pip install -r requirements.txt")
    sys.exit(1)

logger = get_logger(__name__)


def get_secret_value(secret_arn: str, region: str) -> dict:
    """Retrieve secret value from AWS Secrets Manager."""
    try:
        client = boto3.client('secretsmanager', region_name=region)
        response = client.get_secret_value(SecretId=secret_arn)
        return json.loads(response['SecretString'])
    except ClientError as e:
        logger.error(f"Failed to retrieve secret: {e}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse secret JSON: {e}")
        raise


def create_connection_string(db_config: dict) -> str:
    """Create PostgreSQL connection string from configuration."""
    return (
        f"postgresql://{db_config['username']}:{db_config['password']}@"
        f"{db_config['host']}:{db_config['port']}/{db_config['dbname']}?sslmode=require"
    )


def test_connection(connection_string: str) -> bool:
    """Test database connection."""
    try:
        engine = create_engine(connection_string)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


def create_database_schema(connection_string: str):
    """Create all database tables, views, and indexes."""
    try:
        engine = create_engine(connection_string)
        
        # Create tables
        logger.info("Creating database tables...")
        Base.metadata.create_all(engine)
        logger.info("Tables created successfully")
        
        # Create views
        logger.info("Creating database views...")
        with engine.connect() as conn:
            for statement in DASHBOARD_VIEWS_SQL.split(';'):
                if statement.strip():
                    try:
                        conn.execute(text(statement))
                        conn.commit()
                    except Exception as e:
                        logger.warning(f"Failed to create view: {e}")
        
        logger.info("Views created successfully")
        
        # Create indexes
        logger.info("Creating performance indexes...")
        with engine.connect() as conn:
            for statement in PERFORMANCE_INDEXES_SQL.split(';'):
                if statement.strip():
                    try:
                        conn.execute(text(statement))
                        conn.commit()
                    except Exception as e:
                        logger.warning(f"Failed to create index: {e}")
        
        logger.info("Indexes created successfully")
        
    except Exception as e:
        logger.error(f"Failed to create database schema: {e}")
        raise


def verify_schema(connection_string: str):
    """Verify that all required tables exist."""
    try:
        engine = create_engine(connection_string)
        
        required_tables = [
            'surveys', 'submissions', 'ratings', 'attachments',
            'processing_logs', 'data_quality_metrics'
        ]
        
        with engine.connect() as conn:
            for table in required_tables:
                result = conn.execute(text(
                    "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
                    "WHERE table_name = :table_name)"
                ), {"table_name": table})
                
                exists = result.scalar()
                if exists:
                    logger.info(f"Table '{table}' exists")
                else:
                    logger.error(f"Table '{table}' does not exist")
                    return False
        
        logger.info("All required tables exist")
        return True
        
    except Exception as e:
        logger.error(f"Failed to verify schema: {e}")
        return False


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description='Initialize Kobo Pipeline database schema'
    )
    parser.add_argument(
        '--secret-arn',
        help='AWS Secrets Manager ARN containing database credentials'
    )
    parser.add_argument(
        '--region',
        default='us-east-1',
        help='AWS region (default: us-east-1)'
    )
    parser.add_argument(
        '--connection-string',
        help='Direct PostgreSQL connection string (alternative to secret-arn)'
    )
    parser.add_argument(
        '--verify-only',
        action='store_true',
        help='Only verify schema, do not create'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    
    if not args.secret_arn and not args.connection_string:
        logger.error("Either --secret-arn or --connection-string must be provided")
        sys.exit(1)
    
    try:
        # Get database connection
        if args.secret_arn:
            logger.info(f"Retrieving database credentials from secret: {args.secret_arn}")
            db_config = get_secret_value(args.secret_arn, args.region)
            connection_string = create_connection_string(db_config)
        else:
            connection_string = args.connection_string
        
        # Test connection
        if not test_connection(connection_string):
            sys.exit(1)
        
        if args.verify_only:
            # Only verify schema
            if verify_schema(connection_string):
                logger.info("Schema verification successful")
                sys.exit(0)
            else:
                logger.error("Schema verification failed")
                sys.exit(1)
        else:
            # Create schema
            create_database_schema(connection_string)
            
            # Verify creation
            if verify_schema(connection_string):
                logger.info("Database initialization completed successfully")
            else:
                logger.error("Database initialization failed verification")
                sys.exit(1)
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()