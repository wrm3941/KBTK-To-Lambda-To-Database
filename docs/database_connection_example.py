# Database Connection Management Script

import boto3
import json
from sqlalchemy import create_engine

class DatabaseConnection:
    """Secure database connection using AWS Secrets Manager."""
    
    def __init__(self, secret_arn: str, region: str = 'us-east-1'):
        self.secret_arn = secret_arn
        self.region = region
        self._connection_string = None
    
    def get_credentials(self):
        """Retrieve database credentials from Secrets Manager."""
        client = boto3.client('secretsmanager', region_name=self.region)
        
        try:
            response = client.get_secret_value(SecretId=self.secret_arn)
            return json.loads(response['SecretString'])
        except Exception as e:
            raise Exception(f"Failed to retrieve database credentials: {e}")
    
    def get_connection_string(self):
        """Build secure connection string."""
        if not self._connection_string:
            creds = self.get_credentials()
            self._connection_string = (
                f"postgresql://{creds['username']}:{creds['password']}@"
                f"{creds['host']}:{creds['port']}/{creds['dbname']}"
                f"?sslmode=require&sslcert=rds-ca-2019-root.pem"
            )
        return self._connection_string
    
    def get_engine(self, **kwargs):
        """Create SQLAlchemy engine with optimal settings."""
        return create_engine(
            self.get_connection_string(),
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_recycle=3600,
            **kwargs
        )

# Usage example
if __name__ == "__main__":
    # Initialize with your secret ARN
    db = DatabaseConnection(
        secret_arn="arn:aws:secretsmanager:us-east-1:123456789012:secret:kobo-pipeline/database/credentials",
        region="us-east-1"
    )
    
    # Get engine for database operations
    engine = db.get_engine()
    
    # Test connection
    with engine.connect() as conn:
        result = conn.execute("SELECT version()")
        print(f"Connected to: {result.scalar()}")