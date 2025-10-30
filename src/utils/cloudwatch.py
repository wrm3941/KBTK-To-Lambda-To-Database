"""
Configurable CloudWatch monitoring wrapper for the Kobo data pipeline.
Provides hooks to enable/disable CloudWatch features via environment variables.
"""

import time
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
from dataclasses import dataclass, asdict

try:
    import boto3
    from botocore.exceptions import ClientError, BotoCoreError
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False

from src.utils.config import config
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class MetricData:
    """CloudWatch metric data structure."""
    metric_name: str
    value: float
    unit: str = 'None'
    dimensions: Optional[Dict[str, str]] = None
    timestamp: Optional[datetime] = None


class CloudWatchManager:
    """
    Configurable CloudWatch monitoring manager.
    Respects configuration settings to enable/disable CloudWatch features.
    """
    
    def __init__(self):
        """Initialize CloudWatch manager with configuration settings."""
        self.config = config
        self.enabled = self._check_cloudwatch_enabled()
        self.client = None
        self.metric_buffer = []
        self.last_emit_time = time.time()
        
        if self.enabled and BOTO3_AVAILABLE:
            try:
                self.client = boto3.client('cloudwatch', region_name=self.config.aws.region)
                logger.info("CloudWatch client initialized", 
                           extra={'region': self.config.aws.region})
            except Exception as e:
                logger.warning("Failed to initialize CloudWatch client", 
                             extra={'error': str(e)})
                self.enabled = False
        elif self.enabled and not BOTO3_AVAILABLE:
            logger.warning("CloudWatch metrics enabled but boto3 not available")
            self.enabled = False
        
        if not self.enabled:
            logger.info("CloudWatch monitoring disabled by configuration")
    
    def _check_cloudwatch_enabled(self) -> bool:
        """Check if any CloudWatch feature is enabled."""
        return (
            self.config.monitoring.enable_cloudwatch_metrics or
            self.config.monitoring.enable_cloudwatch_logs or
            self.config.monitoring.enable_cloudwatch_dashboards or
            self.config.monitoring.enable_cloudwatch_alarms
        )
    
    def emit_metric(self, metric_name: str, value: float, unit: str = 'None',
                   dimensions: Optional[Dict[str, str]] = None,
                   namespace: Optional[str] = None) -> bool:
        """
        Emit a single metric to CloudWatch.
        
        Args:
            metric_name: Name of the metric
            value: Metric value
            unit: Metric unit (Count, Seconds, Bytes, etc.)
            dimensions: Optional metric dimensions
            namespace: Optional custom namespace
            
        Returns:
            True if metric was emitted or queued, False if disabled
        """
        if not self.config.monitoring.enable_cloudwatch_metrics:
            logger.debug("CloudWatch metrics disabled, skipping metric emission",
                        extra={'metric_name': metric_name, 'value': value})
            return False
        
        if not self.enabled or not self.client:
            return False
        
        metric_data = MetricData(
            metric_name=metric_name,
            value=value,
            unit=unit,
            dimensions=dimensions,
            timestamp=datetime.now(timezone.utc)
        )
        
        if self.config.monitoring.batch_metrics:
            return self._add_to_batch(metric_data, namespace)
        else:
            return self._emit_single_metric(metric_data, namespace)
    
    def emit_metrics_batch(self, metrics: List[Dict[str, Any]], 
                          namespace: Optional[str] = None) -> bool:
        """
        Emit multiple metrics to CloudWatch.
        
        Args:
            metrics: List of metric dictionaries
            namespace: Optional custom namespace
            
        Returns:
            True if metrics were emitted, False if disabled
        """
        if not self.config.monitoring.enable_cloudwatch_metrics:
            return False
        
        if not self.enabled or not self.client:
            return False
        
        metric_data_list = []
        for metric in metrics:
            metric_data = {
                'MetricName': metric['metric_name'],
                'Value': metric['value'],
                'Unit': metric.get('unit', 'None')
            }
            
            if metric.get('dimensions'):
                metric_data['Dimensions'] = [
                    {'Name': k, 'Value': v} 
                    for k, v in metric['dimensions'].items()
                ]
            
            if metric.get('timestamp'):
                metric_data['Timestamp'] = metric['timestamp']
            
            metric_data_list.append(metric_data)
        
        return self._emit_batch_to_cloudwatch(metric_data_list, namespace)
    
    def _add_to_batch(self, metric_data: MetricData, namespace: Optional[str]) -> bool:
        """Add metric to batch for later emission."""
        self.metric_buffer.append({
            'data': metric_data,
            'namespace': namespace or self.config.monitoring.metrics_namespace
        })
        
        # Check if we should emit the batch
        should_emit = (
            len(self.metric_buffer) >= self.config.monitoring.metrics_batch_size or
            (time.time() - self.last_emit_time) >= self.config.monitoring.metrics_emit_interval
        )
        
        if should_emit:
            return self.flush_metrics_batch()
        
        return True
    
    def flush_metrics_batch(self) -> bool:
        """Flush all batched metrics to CloudWatch."""
        if not self.metric_buffer:
            return True
        
        # Group metrics by namespace
        namespace_groups = {}
        for item in self.metric_buffer:
            ns = item['namespace']
            if ns not in namespace_groups:
                namespace_groups[ns] = []
            namespace_groups[ns].append(item['data'])
        
        success = True
        for namespace, metrics in namespace_groups.items():
            # Convert to CloudWatch format
            metric_data_list = []
            for metric in metrics:
                metric_dict = {
                    'MetricName': metric.metric_name,
                    'Value': metric.value,
                    'Unit': metric.unit
                }
                
                if metric.dimensions:
                    metric_dict['Dimensions'] = [
                        {'Name': k, 'Value': v} 
                        for k, v in metric.dimensions.items()
                    ]
                
                if metric.timestamp:
                    metric_dict['Timestamp'] = metric.timestamp
                
                metric_data_list.append(metric_dict)
            
            # Emit in chunks of 20 (CloudWatch limit)
            for i in range(0, len(metric_data_list), 20):
                chunk = metric_data_list[i:i+20]
                if not self._emit_batch_to_cloudwatch(chunk, namespace):
                    success = False
        
        # Clear buffer and update timestamp
        self.metric_buffer = []
        self.last_emit_time = time.time()
        
        return success
    
    def _emit_single_metric(self, metric_data: MetricData, namespace: Optional[str]) -> bool:
        """Emit a single metric directly to CloudWatch."""
        metric_dict = {
            'MetricName': metric_data.metric_name,
            'Value': metric_data.value,
            'Unit': metric_data.unit
        }
        
        if metric_data.dimensions:
            metric_dict['Dimensions'] = [
                {'Name': k, 'Value': v} 
                for k, v in metric_data.dimensions.items()
            ]
        
        if metric_data.timestamp:
            metric_dict['Timestamp'] = metric_data.timestamp
        
        return self._emit_batch_to_cloudwatch([metric_dict], namespace)
    
    def _emit_batch_to_cloudwatch(self, metric_data_list: List[Dict], 
                                 namespace: Optional[str]) -> bool:
        """Actually emit metrics to CloudWatch."""
        try:
            response = self.client.put_metric_data(
                Namespace=namespace or self.config.monitoring.metrics_namespace,
                MetricData=metric_data_list
            )
            
            logger.debug("Metrics emitted to CloudWatch",
                        extra={
                            'namespace': namespace,
                            'metric_count': len(metric_data_list),
                            'response_metadata': response.get('ResponseMetadata', {})
                        })
            return True
            
        except (ClientError, BotoCoreError) as e:
            logger.error("Failed to emit metrics to CloudWatch",
                        extra={
                            'error': str(e),
                            'metric_count': len(metric_data_list),
                            'namespace': namespace
                        })
            return False
        except Exception as e:
            logger.error("Unexpected error emitting metrics",
                        extra={
                            'error': str(e),
                            'metric_count': len(metric_data_list)
                        })
            return False
    
    def create_alarm(self, alarm_config: Dict[str, Any]) -> bool:
        """
        Create a CloudWatch alarm.
        
        Args:
            alarm_config: Alarm configuration dictionary
            
        Returns:
            True if alarm was created, False if disabled or failed
        """
        if not self.config.monitoring.enable_cloudwatch_alarms:
            logger.debug("CloudWatch alarms disabled, skipping alarm creation",
                        extra={'alarm_name': alarm_config.get('AlarmName')})
            return False
        
        if not self.enabled or not self.client:
            return False
        
        try:
            self.client.put_metric_alarm(**alarm_config)
            logger.info("CloudWatch alarm created",
                       extra={'alarm_name': alarm_config.get('AlarmName')})
            return True
            
        except (ClientError, BotoCoreError) as e:
            logger.error("Failed to create CloudWatch alarm",
                        extra={
                            'error': str(e),
                            'alarm_name': alarm_config.get('AlarmName')
                        })
            return False
    
    def put_dashboard(self, dashboard_name: str, dashboard_body: Dict) -> bool:
        """
        Create or update a CloudWatch dashboard.
        
        Args:
            dashboard_name: Name of the dashboard
            dashboard_body: Dashboard configuration
            
        Returns:
            True if dashboard was created, False if disabled or failed
        """
        if not self.config.monitoring.enable_cloudwatch_dashboards:
            logger.debug("CloudWatch dashboards disabled, skipping dashboard creation",
                        extra={'dashboard_name': dashboard_name})
            return False
        
        if not self.enabled or not self.client:
            return False
        
        try:
            self.client.put_dashboard(
                DashboardName=dashboard_name,
                DashboardBody=json.dumps(dashboard_body)
            )
            logger.info("CloudWatch dashboard created",
                       extra={'dashboard_name': dashboard_name})
            return True
            
        except (ClientError, BotoCoreError) as e:
            logger.error("Failed to create CloudWatch dashboard",
                        extra={
                            'error': str(e),
                            'dashboard_name': dashboard_name
                        })
            return False
    
    def emit_processing_metrics(self, processing_stats: Dict[str, Any], 
                               request_id: Optional[str] = None) -> bool:
        """
        Emit standard processing metrics for the Kobo pipeline.
        
        Args:
            processing_stats: Processing statistics dictionary
            request_id: Optional request ID for tracking
            
        Returns:
            True if metrics were emitted, False if disabled
        """
        if not self.config.monitoring.enable_cloudwatch_metrics:
            return False
        
        base_dimensions = {}
        if request_id:
            base_dimensions['RequestId'] = request_id
        
        metrics = []
        
        # Processing duration
        if 'duration_ms' in processing_stats:
            metrics.append({
                'metric_name': 'ProcessingDuration',
                'value': processing_stats['duration_ms'],
                'unit': 'Milliseconds',
                'dimensions': base_dimensions
            })
        
        # Records processed
        if 'records_processed' in processing_stats:
            metrics.append({
                'metric_name': 'RecordsProcessed',
                'value': processing_stats['records_processed'],
                'unit': 'Count',
                'dimensions': base_dimensions
            })
        
        # Data quality score
        if 'quality_score' in processing_stats:
            metrics.append({
                'metric_name': 'DataQualityScore',
                'value': processing_stats['quality_score'],
                'unit': 'Percent',
                'dimensions': base_dimensions
            })
        
        # Validation errors
        if 'validation_errors' in processing_stats:
            metrics.append({
                'metric_name': 'ValidationErrors',
                'value': processing_stats['validation_errors'],
                'unit': 'Count',
                'dimensions': base_dimensions
            })
        
        # Survey-specific metrics
        if 'survey_id' in processing_stats:
            survey_dimensions = {**base_dimensions, 'SurveyId': str(processing_stats['survey_id'])}
            
            # Add survey-specific versions of metrics
            for metric in metrics:
                survey_metric = {**metric, 'dimensions': survey_dimensions}
                metrics.append(survey_metric)
        
        return self.emit_metrics_batch(metrics, f"{self.config.monitoring.metrics_namespace}/Processing")
    
    def emit_error_metrics(self, error_type: str, error_message: str, 
                          duration_ms: Optional[float] = None,
                          request_id: Optional[str] = None) -> bool:
        """
        Emit error metrics to CloudWatch.
        
        Args:
            error_type: Type/category of error
            error_message: Error message
            duration_ms: Processing duration before error
            request_id: Optional request ID
            
        Returns:
            True if metrics were emitted, False if disabled
        """
        if not self.config.monitoring.enable_cloudwatch_metrics:
            return False
        
        dimensions = {'ErrorType': error_type}
        if request_id:
            dimensions['RequestId'] = request_id
        
        metrics = [
            {
                'metric_name': 'ProcessingErrors',
                'value': 1,
                'unit': 'Count',
                'dimensions': dimensions
            }
        ]
        
        if duration_ms is not None:
            metrics.append({
                'metric_name': 'ErrorDuration',
                'value': duration_ms,
                'unit': 'Milliseconds',
                'dimensions': dimensions
            })
        
        return self.emit_metrics_batch(metrics, f"{self.config.monitoring.metrics_namespace}/Errors")
    
    def get_status(self) -> Dict[str, Any]:
        """Get CloudWatch manager status and configuration."""
        return {
            'enabled': self.enabled,
            'boto3_available': BOTO3_AVAILABLE,
            'client_initialized': self.client is not None,
            'config': {
                'enable_cloudwatch_metrics': self.config.monitoring.enable_cloudwatch_metrics,
                'enable_cloudwatch_logs': self.config.monitoring.enable_cloudwatch_logs,
                'enable_cloudwatch_dashboards': self.config.monitoring.enable_cloudwatch_dashboards,
                'enable_cloudwatch_alarms': self.config.monitoring.enable_cloudwatch_alarms,
                'metrics_namespace': self.config.monitoring.metrics_namespace,
                'batch_metrics': self.config.monitoring.batch_metrics,
                'metrics_batch_size': self.config.monitoring.metrics_batch_size,
                'metrics_emit_interval': self.config.monitoring.metrics_emit_interval
            },
            'current_buffer_size': len(self.metric_buffer),
            'last_emit_time': self.last_emit_time
        }


# Global CloudWatch manager instance
cloudwatch_manager = CloudWatchManager()


# Convenience functions for easy usage
def emit_metric(metric_name: str, value: float, unit: str = 'None',
               dimensions: Optional[Dict[str, str]] = None,
               namespace: Optional[str] = None) -> bool:
    """Convenience function to emit a single metric."""
    return cloudwatch_manager.emit_metric(metric_name, value, unit, dimensions, namespace)


def emit_processing_metrics(processing_stats: Dict[str, Any], 
                          request_id: Optional[str] = None) -> bool:
    """Convenience function to emit processing metrics."""
    return cloudwatch_manager.emit_processing_metrics(processing_stats, request_id)


def emit_error_metrics(error_type: str, error_message: str, 
                      duration_ms: Optional[float] = None,
                      request_id: Optional[str] = None) -> bool:
    """Convenience function to emit error metrics."""
    return cloudwatch_manager.emit_error_metrics(error_type, error_message, duration_ms, request_id)


def flush_metrics() -> bool:
    """Convenience function to flush batched metrics."""
    return cloudwatch_manager.flush_metrics_batch()


def is_cloudwatch_enabled() -> bool:
    """Check if CloudWatch monitoring is enabled."""
    return cloudwatch_manager.enabled