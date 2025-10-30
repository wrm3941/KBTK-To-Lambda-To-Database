# CloudWatch Toggle Feature - Quick Start Guide

## Overview

The Kobo data pipeline now includes configurable CloudWatch monitoring that can be easily enabled or disabled to manage costs. You can switch between different monitoring profiles without changing code.

## Quick Commands

### 🔍 Check Current Status
```bash
python scripts/toggle_cloudwatch.py status
```

### 📋 List Available Profiles  
```bash
python scripts/toggle_cloudwatch.py list
```

### 🔄 Switch Monitoring Profiles
```bash
# Full monitoring (all features)
python scripts/toggle_cloudwatch.py switch full

# Minimal monitoring (metrics + alarms only)
python scripts/toggle_cloudwatch.py switch minimal

# Database only (no CloudWatch)
python scripts/toggle_cloudwatch.py switch disabled
```

### ✅ Test Configuration
```bash
python scripts/toggle_cloudwatch.py test
```

## Monitoring Profiles

### 🎯 **Full Profile** - `$9.64/month`
- ✅ CloudWatch Metrics
- ✅ CloudWatch Logs
- ✅ CloudWatch Dashboards  
- ✅ CloudWatch Alarms
- ✅ Database Logging

**Best for**: Production environments, comprehensive monitoring

### 🎯 **Minimal Profile** - `$3.64/month`
- ✅ CloudWatch Metrics
- ❌ CloudWatch Logs
- ❌ CloudWatch Dashboards
- ✅ CloudWatch Alarms
- ✅ Database Logging

**Best for**: Cost-conscious deployments, essential monitoring only

### 🎯 **Disabled Profile** - `$0.00/month`
- ❌ CloudWatch Metrics
- ❌ CloudWatch Logs
- ❌ CloudWatch Dashboards
- ❌ CloudWatch Alarms
- ✅ Database Logging

**Best for**: Local development, extreme cost optimization

## Environment Variables

The monitoring behavior is controlled by these environment variables:

```bash
# CloudWatch Features
ENABLE_CLOUDWATCH_METRICS=true|false
ENABLE_CLOUDWATCH_LOGS=true|false
ENABLE_CLOUDWATCH_DASHBOARDS=true|false
ENABLE_CLOUDWATCH_ALARMS=true|false

# Database Logging (always recommended)
ENABLE_DATABASE_LOGGING=true|false

# CloudWatch Configuration
CLOUDWATCH_METRICS_NAMESPACE=KoboETL
BATCH_CLOUDWATCH_METRICS=true
CLOUDWATCH_METRICS_BATCH_SIZE=20
CLOUDWATCH_METRICS_EMIT_INTERVAL=60
```

## Usage Examples

### Example 1: Start with Full Monitoring
```bash
# Set up full monitoring
python scripts/toggle_cloudwatch.py switch full

# Check status
python scripts/toggle_cloudwatch.py status

# Deploy to AWS
sam deploy --guided
```

### Example 2: Switch to Cost-Optimized
```bash
# Switch to minimal monitoring  
python scripts/toggle_cloudwatch.py switch minimal

# Verify the change
python scripts/toggle_cloudwatch.py status

# Test configuration
python scripts/toggle_cloudwatch.py test

# Update Lambda deployment
sam deploy
```

### Example 3: Disable for Local Development
```bash
# Disable CloudWatch for local testing
python scripts/toggle_cloudwatch.py switch disabled

# Verify database logging still works
python scripts/toggle_cloudwatch.py test

# Run local tests
pytest tests/
```

## Code Integration

The monitoring system automatically respects the configuration settings:

```python
from src.utils.cloudwatch import emit_processing_metrics, is_cloudwatch_enabled

# This will automatically check if CloudWatch is enabled
emit_processing_metrics({
    'duration_ms': 5000,
    'records_processed': 150,
    'quality_score': 95.5
})

# Check if CloudWatch is enabled
if is_cloudwatch_enabled():
    print("CloudWatch monitoring is active")
else:
    print("Using database logging only")
```

## AWS Deployment

When deploying to AWS, the environment variables are automatically included:

```yaml
# template.yaml automatically includes monitoring configuration
Environment:
  Variables:
    ENABLE_CLOUDWATCH_METRICS: !Ref EnableCloudWatchMetrics
    ENABLE_CLOUDWATCH_LOGS: !Ref EnableCloudWatchLogs
    # ... other variables
```

You can override these during deployment:

```bash
# Deploy with CloudWatch disabled
sam deploy \
  --parameter-overrides \
    EnableCloudWatchMetrics=false \
    EnableCloudWatchLogs=false \
    EnableCloudWatchDashboards=false \
    EnableCloudWatchAlarms=false
```

## Cost Management Tips

### For 20 calls/day:

1. **Full Monitoring**: $9.64/month
   - Use for production systems
   - Great for troubleshooting and analytics

2. **Minimal Monitoring**: $3.64/month  
   - 62% cost reduction
   - Keep essential error alerting

3. **Database Only**: $0.00/month
   - 100% CloudWatch cost savings
   - Manual monitoring required

### Switching Based on Usage:

```bash
# During development phase
python scripts/toggle_cloudwatch.py switch disabled

# During testing phase  
python scripts/toggle_cloudwatch.py switch minimal

# For production launch
python scripts/toggle_cloudwatch.py switch full

# After system is stable (cost optimization)
python scripts/toggle_cloudwatch.py switch minimal
```

## Troubleshooting

### Issue: CloudWatch Not Working
```bash
# Check configuration
python scripts/toggle_cloudwatch.py validate

# Test the setup
python scripts/toggle_cloudwatch.py test

# Verify AWS credentials
aws sts get-caller-identity
```

### Issue: High CloudWatch Costs
```bash
# Switch to minimal profile
python scripts/toggle_cloudwatch.py switch minimal

# Or disable temporarily
python scripts/toggle_cloudwatch.py switch disabled

# Check current settings
python scripts/toggle_cloudwatch.py status
```

### Issue: Missing Metrics
```bash
# Ensure metrics are enabled
python scripts/toggle_cloudwatch.py switch full

# Check configuration 
python scripts/toggle_cloudwatch.py test

# Verify in AWS Console
aws cloudwatch list-metrics --namespace KoboETL
```

## Best Practices

### 1. **Development Workflow**
- Use `disabled` profile for local development
- Use `minimal` profile for staging
- Use `full` profile for production

### 2. **Cost Monitoring**
- Start with `full` profile to establish baselines
- Switch to `minimal` after system is stable
- Monitor AWS billing dashboard

### 3. **Deployment Strategy**
```bash
# Before deployment, choose profile
python scripts/toggle_cloudwatch.py switch minimal

# Deploy with explicit parameters
sam deploy --parameter-overrides EnableCloudWatchMetrics=true

# Verify after deployment
python scripts/toggle_cloudwatch.py test
```

### 4. **Emergency Procedures**
```bash
# Quickly disable CloudWatch to stop costs
python scripts/toggle_cloudwatch.py switch disabled
sam deploy

# Re-enable when needed
python scripts/toggle_cloudwatch.py switch minimal
sam deploy
```

This flexible monitoring system gives you complete control over CloudWatch costs while maintaining the option for comprehensive monitoring when needed! 🚀