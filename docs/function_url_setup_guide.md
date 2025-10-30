# Lambda Function URL Setup Guide

## Overview

This guide shows how to configure AWS Lambda Function URLs for the Kobo data pipeline, replacing API Gateway for optimal webhook processing.

## Why Function URL is Perfect for Kobo Webhooks

✅ **Cost-effective**: $0 additional charges (vs $3.50/million for API Gateway)  
✅ **Low latency**: Direct Lambda invocation (50-100ms faster than API Gateway)  
✅ **Simple setup**: Enable with one configuration  
✅ **Webhook optimized**: Designed exactly for this use case  
✅ **Built-in HTTPS**: Secure by default  
✅ **CORS support**: Handle cross-origin requests  
✅ **No size limits**: Handle large Kobo form submissions  

## Implementation Steps

### Step 1: Deploy with Function URL (Automatic)

The CloudFormation template automatically configures Function URLs:

```bash
# Deploy the stack
sam deploy --guided --config-file samconfig.toml

# Stack outputs will include Function URLs:
# - WebhookFunctionUrl: For receiving Kobo data
# - HealthCheckFunctionUrl: For monitoring
```

### Step 2: Get Function URLs

After deployment, retrieve the Function URLs:

```bash
# Get webhook URL
aws cloudformation describe-stacks \
    --stack-name kobo-pipeline-development \
    --query 'Stacks[0].Outputs[?OutputKey==`WebhookFunctionUrl`].OutputValue' \
    --output text

# Get health check URL  
aws cloudformation describe-stacks \
    --stack-name kobo-pipeline-development \
    --query 'Stacks[0].Outputs[?OutputKey==`HealthCheckFunctionUrl`].OutputValue' \
    --output text
```

**Example URLs:**
```
Webhook: https://abc123def456.lambda-url.us-east-1.on.aws/
Health:  https://ghi789jkl012.lambda-url.us-west-2.on.aws/
```

### Step 3: Configure Kobo Webhook

**In Kobo Toolkit:**

1. **Go to your form** → **Settings** → **REST Services**
2. **Add new service:**
   ```
   Name: AWS Lambda Pipeline
   URL: https://abc123def456.lambda-url.us-east-1.on.aws/
   Method: POST
   Format: JSON
   ```
3. **Configure headers** (optional for security):
   ```
   X-Kobo-Webhook-Secret: your-secret-key-here
   Content-Type: application/json
   ```

### Step 4: Test the Integration

**Test health endpoint:**
```bash
curl https://ghi789jkl012.lambda-url.us-west-2.on.aws/
```

**Expected response:**
```json
{
    "status": "healthy",
    "timestamp": "2025-10-29T10:00:00Z",
    "version": "1.0.0",
    "database": "connected",
    "environment": "development"
}
```

**Test webhook endpoint:**
```bash
curl -X POST https://abc123def456.lambda-url.us-east-1.on.aws/ \
     -H "Content-Type: application/json" \
     -H "X-Kobo-Webhook-Secret: your-secret-key" \
     -d '{
       "_id": 123,
       "start": "2025-10-29T10:00:00Z",
       "form_data": {"name": "Test Submission"}
     }'
```

**Expected response:**
```json
{
    "statusCode": 200,
    "message": "Data processed successfully",
    "records_processed": 1,
    "processing_time": "0.85s"
}
```

## Security Configuration

### Option 1: Webhook Secret Validation (Recommended)

**Environment variable:**
```bash
KOBO_WEBHOOK_SECRET=your-super-secret-key-here
```

**Lambda handler validation:**
```python
def lambda_handler(event, context):
    # Extract webhook secret from headers
    headers = event.get('headers', {})
    webhook_secret = headers.get('x-kobo-webhook-secret') or headers.get('X-Kobo-Webhook-Secret')
    
    # Validate secret
    expected_secret = os.environ.get('KOBO_WEBHOOK_SECRET')
    if webhook_secret != expected_secret:
        return {
            "statusCode": 401,
            "body": json.dumps({"error": "Unauthorized: Invalid webhook secret"})
        }
    
    # Process valid request
    return process_kobo_data(event, context)
```

**Kobo configuration:**
```
Headers:
X-Kobo-Webhook-Secret: your-super-secret-key-here
```

### Option 2: IP Allowlisting

**Lambda handler IP validation:**
```python
def lambda_handler(event, context):
    # Extract source IP
    source_ip = event.get('requestContext', {}).get('http', {}).get('sourceIp')
    
    # Allowed IP ranges (Kobo's IPs)
    allowed_ips = [
        '192.168.1.0/24',  # Replace with actual Kobo IP ranges
        '10.0.0.0/16'      # Your organization's IPs
    ]
    
    if not is_ip_allowed(source_ip, allowed_ips):
        return {
            "statusCode": 403,
            "body": json.dumps({"error": "Forbidden: IP not allowed"})
        }
    
    return process_kobo_data(event, context)
```

### Option 3: AWS IAM Authentication

**CloudFormation configuration:**
```yaml
FunctionUrlConfig:
  AuthType: AWS_IAM  # Requires signed requests
  Cors:
    AllowCredentials: true
    AllowMethods: [POST]
    AllowOrigins: ["https://kf.kobotoolbox.org"]
```

**Note:** Requires Kobo to sign requests with AWS credentials (complex setup).

## Event Structure

**Function URL event format:**
```json
{
    "version": "2.0",
    "routeKey": "$default",
    "rawPath": "/",
    "rawQueryString": "",
    "headers": {
        "content-type": "application/json",
        "user-agent": "KoboToolbox/1.0",
        "x-kobo-webhook-secret": "secret-key"
    },
    "requestContext": {
        "accountId": "123456789012",
        "apiId": "abc123def456",
        "domainName": "abc123def456.lambda-url.us-east-1.on.aws",
        "http": {
            "method": "POST",
            "path": "/",
            "protocol": "HTTP/1.1",
            "sourceIp": "192.168.1.100",
            "userAgent": "KoboToolbox/1.0"
        },
        "requestId": "request-id-here",
        "time": "29/Oct/2025:10:00:00 +0000",
        "timeEpoch": 1730196000
    },
    "body": "{\"_id\": 123, \"form_data\": {...}}",
    "isBase64Encoded": false
}
```

## Handler Implementation

**Updated Lambda handler for Function URL:**

```python
import json
import os
from typing import Dict, Any

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle Function URL events for Kobo webhook processing.
    
    Supports:
    - GET requests: Health checks
    - POST requests: Webhook data processing
    - OPTIONS requests: CORS preflight
    """
    
    # Extract HTTP method
    http_method = event.get('requestContext', {}).get('http', {}).get('method', 'GET')
    
    # Route based on HTTP method
    if http_method == 'GET':
        return handle_health_check(event, context)
    
    elif http_method == 'POST':
        return handle_webhook_data(event, context)
    
    elif http_method == 'OPTIONS':
        return handle_cors_preflight(event, context)
    
    else:
        return {
            "statusCode": 405,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({"error": f"Method {http_method} not allowed"})
        }

def handle_health_check(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Handle GET requests for health checking."""
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps({
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "version": "1.0.0",
            "function": context.function_name,
            "environment": os.environ.get('ENVIRONMENT', 'development')
        })
    }

def handle_webhook_data(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Handle POST requests with Kobo webhook data."""
    
    # Validate webhook secret
    if not validate_webhook_secret(event):
        return {
            "statusCode": 401,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({"error": "Unauthorized"})
        }
    
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        
        # Process Kobo data
        result = process_kobo_submission(body)
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({
                "message": "Data processed successfully",
                "records_processed": result.get('records_count', 0),
                "processing_time": f"{result.get('duration', 0):.2f}s"
            })
        }
        
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({"error": "Internal server error"})
        }

def handle_cors_preflight(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Handle OPTIONS requests for CORS preflight."""
    return {
        "statusCode": 200,
        "headers": {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, X-Kobo-Webhook-Secret",
            "Access-Control-Max-Age": "86400"
        },
        "body": ""
    }

def validate_webhook_secret(event: Dict[str, Any]) -> bool:
    """Validate webhook secret from request headers."""
    headers = event.get('headers', {})
    
    # Try different header case variations
    webhook_secret = (
        headers.get('x-kobo-webhook-secret') or 
        headers.get('X-Kobo-Webhook-Secret') or
        headers.get('X-KOBO-WEBHOOK-SECRET')
    )
    
    expected_secret = os.environ.get('KOBO_WEBHOOK_SECRET')
    
    # Skip validation if no secret configured
    if not expected_secret:
        return True
    
    return webhook_secret == expected_secret
```

## Monitoring and Logging

**CloudWatch metrics automatically tracked:**
- **Invocations**: Function URL calls
- **Duration**: Request processing time  
- **Errors**: Failed requests
- **Throttles**: Concurrent execution limits

**Custom metrics:**
```python
def emit_webhook_metrics(records_count: int, processing_time: float):
    """Emit custom CloudWatch metrics."""
    cloudwatch = boto3.client('cloudwatch')
    
    cloudwatch.put_metric_data(
        Namespace='KoboETL/Webhook',
        MetricData=[
            {
                'MetricName': 'WebhookRequests',
                'Value': 1,
                'Unit': 'Count',
                'Timestamp': datetime.utcnow()
            },
            {
                'MetricName': 'RecordsProcessed',
                'Value': records_count,
                'Unit': 'Count',
                'Timestamp': datetime.utcnow()
            },
            {
                'MetricName': 'ProcessingDuration',
                'Value': processing_time,
                'Unit': 'Seconds',
                'Timestamp': datetime.utcnow()
            }
        ]
    )
```

## Cost Analysis

**Function URL vs API Gateway:**

| Feature | Function URL | API Gateway |
|---------|-------------|-------------|
| Base Cost | $0.00 | $3.50/million requests |
| Request Latency | ~50ms | ~100-150ms |
| Setup Complexity | Minimal | Moderate |
| Authentication | Basic/Custom | Advanced |
| Caching | None | Available |
| Rate Limiting | Lambda concurrency | Built-in |
| Custom Domain | Supported | Supported |

**For 20 webhook calls/day (600/month):**
- Function URL: **$0.00 additional cost**
- API Gateway: **$0.002/month** (negligible but unnecessary)

**For 1000 webhook calls/day (30K/month):**
- Function URL: **$0.00 additional cost**
- API Gateway: **$0.11/month** (still unnecessary)

## Troubleshooting

### Common Issues

**1. CORS Errors**
```
Error: Access to fetch at '...' from origin '...' has been blocked by CORS policy
```
**Solution:** Verify CORS configuration in CloudFormation template:
```yaml
FunctionUrlConfig:
  Cors:
    AllowOrigins: ["*"]  # Or specific domains
    AllowMethods: ["POST", "OPTIONS"]
    AllowHeaders: ["Content-Type", "X-Kobo-Webhook-Secret"]
```

**2. 401 Unauthorized**
```json
{"error": "Unauthorized"}
```
**Solutions:**
- Check webhook secret in environment variables
- Verify header name case sensitivity
- Test without secret validation temporarily

**3. 500 Internal Server Error**
**Debug steps:**
```bash
# Check CloudWatch logs
aws logs tail /aws/lambda/kobo-pipeline-processor-development --follow

# Check function configuration
aws lambda get-function-configuration \
    --function-name kobo-pipeline-processor-development
```

**4. Timeout Issues**
**Solutions:**
- Increase Lambda timeout (max 15 minutes)
- Optimize database connections
- Use connection pooling
- Process large batches asynchronously

### Testing Commands

**Test health endpoint:**
```bash
curl -v https://your-function-url.lambda-url.region.on.aws/
```

**Test webhook with secret:**
```bash
curl -X POST https://your-function-url.lambda-url.region.on.aws/ \
     -H "Content-Type: application/json" \
     -H "X-Kobo-Webhook-Secret: your-secret" \
     -d '{"_id": 123, "test": true}'
```

**Test CORS preflight:**
```bash
curl -X OPTIONS https://your-function-url.lambda-url.region.on.aws/ \
     -H "Origin: https://kf.kobotoolbox.org" \
     -H "Access-Control-Request-Method: POST" \
     -H "Access-Control-Request-Headers: Content-Type"
```

## Next Steps

1. **Deploy** the updated CloudFormation template
2. **Configure** Kobo webhook with Function URL
3. **Test** the integration thoroughly
4. **Monitor** with CloudWatch metrics
5. **Set up** alerts for errors and high volume

The Function URL approach provides the simplest, fastest, and most cost-effective solution for processing Kobo webhook data! 🚀