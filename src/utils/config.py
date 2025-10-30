"""
Configuration management for the Kobo Toolkit to AWS Lambda data pipeline.
Handles environment-specific settings and secrets management.
"""

import os
import json
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum


class Environment(Enum):
    """Environment types for the application."""
    LOCAL = "local"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


@dataclass
class DatabaseConfig:
    """Database configuration settings."""
    host: str
    port: int
    database: str
    username: str
    password: str
    ssl_mode: str = "require"
    connection_timeout: int = 30
    max_connections: int = 10
    
    @property
    def connection_string(self) -> str:
        """Generate PostgreSQL connection string."""
        return (
            f"postgresql://{self.username}:{self.password}@"
            f"{self.host}:{self.port}/{self.database}?sslmode={self.ssl_mode}"
        )


@dataclass
class KoboConfig:
    """Kobo Toolkit API configuration."""
    api_url: str
    username: str
    password: str
    webhook_secret: Optional[str] = None
    timeout: int = 30
    retry_attempts: int = 3


@dataclass
class AWSConfig:
    """AWS service configuration."""
    region: str
    cloudwatch_log_group: str
    s3_bucket: Optional[str] = None
    kms_key_id: Optional[str] = None


@dataclass
class MonitoringConfig:
    """Monitoring and observability configuration."""
    enable_cloudwatch_metrics: bool = True
    enable_cloudwatch_logs: bool = True
    enable_cloudwatch_dashboards: bool = True
    enable_cloudwatch_alarms: bool = True
    enable_database_logging: bool = True
    metrics_namespace: str = "KoboETL"
    batch_metrics: bool = True
    metrics_batch_size: int = 20
    metrics_emit_interval: int = 60  # seconds


@dataclass
class LoggingConfig:
    """Logging configuration settings."""
    level: str = "INFO"
    format: str = "json"
    include_request_id: bool = True
    log_sql_queries: bool = False


class Config:
    """Main configuration class for the application."""
    
    def __init__(self, environment: Optional[Environment] = None):
        """Initialize configuration based on environment."""
        self.environment = environment or self._detect_environment()
        self._load_config()
    
    def _detect_environment(self) -> Environment:
        """Detect the current environment from environment variables."""
        env_name = os.getenv("ENVIRONMENT", "local").lower()
        try:
            return Environment(env_name)
        except ValueError:
            return Environment.LOCAL
    
    def _load_config(self):
        """Load configuration from environment variables and defaults."""
        self.database = self._load_database_config()
        self.kobo = self._load_kobo_config()
        self.aws = self._load_aws_config()
        self.logging = self._load_logging_config()
        self.monitoring = self._load_monitoring_config()
        
        # Application settings
        self.batch_size = int(os.getenv("BATCH_SIZE", "100"))
        self.max_retry_attempts = int(os.getenv("MAX_RETRY_ATTEMPTS", "3"))
        self.webhook_timeout = int(os.getenv("WEBHOOK_TIMEOUT", "30"))
        self.enable_data_validation = os.getenv("ENABLE_DATA_VALIDATION", "true").lower() == "true"
        
    def _load_database_config(self) -> DatabaseConfig:
        """Load database configuration from environment variables."""
        return DatabaseConfig(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME", "kobo_pipeline"),
            username=os.getenv("DB_USERNAME", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
            ssl_mode=os.getenv("DB_SSL_MODE", "require"),
            connection_timeout=int(os.getenv("DB_CONNECTION_TIMEOUT", "30")),
            max_connections=int(os.getenv("DB_MAX_CONNECTIONS", "10"))
        )
    
    def _load_kobo_config(self) -> KoboConfig:
        """Load Kobo Toolkit configuration from environment variables."""
        return KoboConfig(
            api_url=os.getenv("KOBO_API_URL", "https://kf.kobotoolbox.org/api/v2/"),
            username=os.getenv("KOBO_USERNAME", ""),
            password=os.getenv("KOBO_PASSWORD", ""),
            webhook_secret=os.getenv("KOBO_WEBHOOK_SECRET"),
            timeout=int(os.getenv("KOBO_TIMEOUT", "30")),
            retry_attempts=int(os.getenv("KOBO_RETRY_ATTEMPTS", "3"))
        )
    
    def _load_aws_config(self) -> AWSConfig:
        """Load AWS configuration from environment variables."""
        return AWSConfig(
            region=os.getenv("AWS_REGION", "us-east-1"),
            cloudwatch_log_group=os.getenv("CLOUDWATCH_LOG_GROUP", "/aws/lambda/kobo-pipeline"),
            s3_bucket=os.getenv("S3_BUCKET"),
            kms_key_id=os.getenv("KMS_KEY_ID")
        )
    
    def _load_logging_config(self) -> LoggingConfig:
        """Load logging configuration from environment variables."""
        return LoggingConfig(
            level=os.getenv("LOG_LEVEL", "INFO"),
            format=os.getenv("LOG_FORMAT", "json"),
            include_request_id=os.getenv("LOG_INCLUDE_REQUEST_ID", "true").lower() == "true",
            log_sql_queries=os.getenv("LOG_SQL_QUERIES", "false").lower() == "true"
        )
    
    def _load_monitoring_config(self) -> MonitoringConfig:
        """Load monitoring configuration from environment variables."""
        return MonitoringConfig(
            enable_cloudwatch_metrics=os.getenv("ENABLE_CLOUDWATCH_METRICS", "true").lower() == "true",
            enable_cloudwatch_logs=os.getenv("ENABLE_CLOUDWATCH_LOGS", "true").lower() == "true",
            enable_cloudwatch_dashboards=os.getenv("ENABLE_CLOUDWATCH_DASHBOARDS", "true").lower() == "true",
            enable_cloudwatch_alarms=os.getenv("ENABLE_CLOUDWATCH_ALARMS", "true").lower() == "true",
            enable_database_logging=os.getenv("ENABLE_DATABASE_LOGGING", "true").lower() == "true",
            metrics_namespace=os.getenv("CLOUDWATCH_METRICS_NAMESPACE", "KoboETL"),
            batch_metrics=os.getenv("BATCH_CLOUDWATCH_METRICS", "true").lower() == "true",
            metrics_batch_size=int(os.getenv("CLOUDWATCH_METRICS_BATCH_SIZE", "20")),
            metrics_emit_interval=int(os.getenv("CLOUDWATCH_METRICS_EMIT_INTERVAL", "60"))
        )
    
    def is_local(self) -> bool:
        """Check if running in local environment."""
        return self.environment == Environment.LOCAL
    
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == Environment.PRODUCTION
    
    def get_secret(self, secret_name: str) -> Optional[str]:
        """
        Get secret from AWS Secrets Manager or environment variables.
        In local environment, falls back to environment variables.
        """
        if self.is_local():
            return os.getenv(secret_name)
        
        # In AWS environment, use Secrets Manager
        try:
            import boto3
            from botocore.exceptions import ClientError
            
            session = boto3.session.Session()
            client = session.client(
                service_name='secretsmanager',
                region_name=self.aws.region
            )
            
            response = client.get_secret_value(SecretId=secret_name)
            secret_value = response['SecretString']
            
            # Try to parse as JSON first
            try:
                secret_dict = json.loads(secret_value)
                return secret_dict
            except json.JSONDecodeError:
                return secret_value
                
        except ClientError as e:
            # Log error and fall back to environment variable
            return os.getenv(secret_name)
        except ImportError:
            # boto3 not available, fall back to environment variable
            return os.getenv(secret_name)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary (excluding sensitive data)."""
        return {
            "environment": self.environment.value,
            "database": {
                "host": self.database.host,
                "port": self.database.port,
                "database": self.database.database,
                "ssl_mode": self.database.ssl_mode,
                "connection_timeout": self.database.connection_timeout,
                "max_connections": self.database.max_connections
            },
            "kobo": {
                "api_url": self.kobo.api_url,
                "timeout": self.kobo.timeout,
                "retry_attempts": self.kobo.retry_attempts
            },
            "aws": {
                "region": self.aws.region,
                "cloudwatch_log_group": self.aws.cloudwatch_log_group
            },
            "logging": {
                "level": self.logging.level,
                "format": self.logging.format,
                "include_request_id": self.logging.include_request_id,
                "log_sql_queries": self.logging.log_sql_queries
            },
            "monitoring": {
                "enable_cloudwatch_metrics": self.monitoring.enable_cloudwatch_metrics,
                "enable_cloudwatch_logs": self.monitoring.enable_cloudwatch_logs,
                "enable_cloudwatch_dashboards": self.monitoring.enable_cloudwatch_dashboards,
                "enable_cloudwatch_alarms": self.monitoring.enable_cloudwatch_alarms,
                "enable_database_logging": self.monitoring.enable_database_logging,
                "metrics_namespace": self.monitoring.metrics_namespace,
                "batch_metrics": self.monitoring.batch_metrics
            },
            "batch_size": self.batch_size,
            "max_retry_attempts": self.max_retry_attempts,
            "webhook_timeout": self.webhook_timeout,
            "enable_data_validation": self.enable_data_validation
        }


# Global configuration instance
config = Config()