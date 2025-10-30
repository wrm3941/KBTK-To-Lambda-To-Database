#!/usr/bin/env python3
"""
CloudWatch Configuration Toggle Script

This script helps you quickly switch between different CloudWatch monitoring configurations
for the Kobo data pipeline. Useful for cost management and testing different monitoring levels.
"""

import os
import shutil
import sys
import json
from pathlib import Path

class CloudWatchConfigManager:
    """Manages CloudWatch monitoring configuration profiles."""
    
    def __init__(self):
        """Initialize the configuration manager."""
        self.project_root = Path(__file__).parent.parent
        self.env_file = self.project_root / ".env"
        
        # Available configuration profiles
        self.profiles = {
            "full": {
                "file": ".env.example",
                "description": "Full CloudWatch monitoring (dashboards, metrics, logs, alarms)",
                "monthly_cost": "$9.64",
                "features": [
                    "✅ CloudWatch Metrics",
                    "✅ CloudWatch Logs", 
                    "✅ CloudWatch Dashboards",
                    "✅ CloudWatch Alarms",
                    "✅ Database Logging"
                ]
            },
            "minimal": {
                "file": ".env.cloudwatch-minimal",
                "description": "Minimal CloudWatch (metrics + alarms only)",
                "monthly_cost": "$3.64",
                "features": [
                    "✅ CloudWatch Metrics",
                    "❌ CloudWatch Logs",
                    "❌ CloudWatch Dashboards", 
                    "✅ CloudWatch Alarms",
                    "✅ Database Logging"
                ]
            },
            "disabled": {
                "file": ".env.cloudwatch-disabled",
                "description": "Database logging only (no CloudWatch)",
                "monthly_cost": "$0.00",
                "features": [
                    "❌ CloudWatch Metrics",
                    "❌ CloudWatch Logs",
                    "❌ CloudWatch Dashboards",
                    "❌ CloudWatch Alarms", 
                    "✅ Database Logging"
                ]
            }
        }
    
    def list_profiles(self):
        """List all available monitoring profiles."""
        print("📊 Available CloudWatch Monitoring Profiles:")
        print("=" * 60)
        
        for profile_name, profile_info in self.profiles.items():
            print(f"\n🎯 Profile: {profile_name.upper()}")
            print(f"📝 Description: {profile_info['description']}")
            print(f"💰 Monthly Cost: {profile_info['monthly_cost']}")
            print("📋 Features:")
            for feature in profile_info['features']:
                print(f"   {feature}")
    
    def get_current_profile(self):
        """Detect current CloudWatch configuration profile."""
        if not self.env_file.exists():
            return None
        
        # Read current .env file
        with open(self.env_file, 'r') as f:
            content = f.read()
        
        # Check configuration values
        metrics_enabled = "ENABLE_CLOUDWATCH_METRICS=true" in content
        logs_enabled = "ENABLE_CLOUDWATCH_LOGS=true" in content
        dashboards_enabled = "ENABLE_CLOUDWATCH_DASHBOARDS=true" in content
        alarms_enabled = "ENABLE_CLOUDWATCH_ALARMS=true" in content
        
        # Determine profile
        if metrics_enabled and logs_enabled and dashboards_enabled and alarms_enabled:
            return "full"
        elif metrics_enabled and alarms_enabled and not logs_enabled and not dashboards_enabled:
            return "minimal"
        elif not metrics_enabled and not logs_enabled and not dashboards_enabled and not alarms_enabled:
            return "disabled"
        else:
            return "custom"
    
    def switch_profile(self, profile_name: str):
        """Switch to a specific monitoring profile."""
        if profile_name not in self.profiles:
            print(f"❌ Error: Profile '{profile_name}' not found.")
            print(f"Available profiles: {', '.join(self.profiles.keys())}")
            return False
        
        profile = self.profiles[profile_name]
        source_file = self.project_root / profile["file"]
        
        if not source_file.exists():
            print(f"❌ Error: Profile file '{profile['file']}' not found.")
            return False
        
        # Backup current .env if it exists
        if self.env_file.exists():
            backup_file = self.env_file.with_suffix('.env.backup')
            shutil.copy2(self.env_file, backup_file)
            print(f"📁 Backed up current configuration to {backup_file}")
        
        # Copy new configuration
        shutil.copy2(source_file, self.env_file)
        
        print(f"✅ Switched to '{profile_name}' monitoring profile")
        print(f"📝 {profile['description']}")
        print(f"💰 Estimated monthly cost: {profile['monthly_cost']}")
        
        return True
    
    def validate_configuration(self):
        """Validate current CloudWatch configuration."""
        if not self.env_file.exists():
            print("❌ No .env file found. Run 'switch' command to create one.")
            return False
        
        print("🔍 Validating CloudWatch configuration...")
        
        with open(self.env_file, 'r') as f:
            content = f.read()
        
        # Check for required variables
        required_vars = [
            'ENABLE_CLOUDWATCH_METRICS',
            'ENABLE_CLOUDWATCH_LOGS', 
            'ENABLE_CLOUDWATCH_DASHBOARDS',
            'ENABLE_CLOUDWATCH_ALARMS',
            'ENABLE_DATABASE_LOGGING'
        ]
        
        missing_vars = []
        for var in required_vars:
            if var not in content:
                missing_vars.append(var)
        
        if missing_vars:
            print(f"❌ Missing configuration variables: {', '.join(missing_vars)}")
            return False
        
        # Check AWS configuration if CloudWatch is enabled
        metrics_enabled = "ENABLE_CLOUDWATCH_METRICS=true" in content
        if metrics_enabled:
            aws_vars = ['AWS_REGION']
            missing_aws = [var for var in aws_vars if var not in content]
            if missing_aws:
                print(f"⚠️  CloudWatch enabled but missing AWS config: {', '.join(missing_aws)}")
        
        print("✅ Configuration validation passed")
        return True
    
    def show_status(self):
        """Show current monitoring configuration status."""
        current_profile = self.get_current_profile()
        
        print("📊 Current CloudWatch Monitoring Status:")
        print("=" * 50)
        
        if current_profile is None:
            print("❌ No configuration file found (.env)")
            print("💡 Run 'python toggle_cloudwatch.py switch full' to create one")
            return
        
        if current_profile == "custom":
            print("🎯 Profile: CUSTOM (manually configured)")
        else:
            profile_info = self.profiles[current_profile]
            print(f"🎯 Profile: {current_profile.upper()}")
            print(f"📝 Description: {profile_info['description']}")
            print(f"💰 Estimated monthly cost: {profile_info['monthly_cost']}")
        
        # Show detailed status
        with open(self.env_file, 'r') as f:
            content = f.read()
        
        print("\n📋 Feature Status:")
        features = {
            "CloudWatch Metrics": "ENABLE_CLOUDWATCH_METRICS=true" in content,
            "CloudWatch Logs": "ENABLE_CLOUDWATCH_LOGS=true" in content,
            "CloudWatch Dashboards": "ENABLE_CLOUDWATCH_DASHBOARDS=true" in content,
            "CloudWatch Alarms": "ENABLE_CLOUDWATCH_ALARMS=true" in content,
            "Database Logging": "ENABLE_DATABASE_LOGGING=true" in content
        }
        
        for feature_name, enabled in features.items():
            status = "✅ Enabled" if enabled else "❌ Disabled"
            print(f"   {feature_name}: {status}")
    
    def test_configuration(self):
        """Test the current CloudWatch configuration."""
        print("🧪 Testing CloudWatch configuration...")
        
        try:
            # Import and test the configuration
            sys.path.insert(0, str(self.project_root / "src"))
            
            from src.utils.config import config
            from src.utils.cloudwatch import cloudwatch_manager
            
            print("✅ Configuration loaded successfully")
            
            # Show configuration status
            status = cloudwatch_manager.get_status()
            
            print(f"🔧 CloudWatch Manager Status:")
            print(f"   Enabled: {status['enabled']}")
            print(f"   Boto3 Available: {status['boto3_available']}")
            print(f"   Client Initialized: {status['client_initialized']}")
            
            print(f"\n⚙️  Configuration Settings:")
            for key, value in status['config'].items():
                print(f"   {key}: {value}")
            
            if status['enabled']:
                print(f"\n📊 Current Buffer: {status['current_buffer_size']} metrics")
            
            return True
            
        except Exception as e:
            print(f"❌ Configuration test failed: {str(e)}")
            return False

def main():
    """Main CLI interface."""
    manager = CloudWatchConfigManager()
    
    if len(sys.argv) < 2:
        print("CloudWatch Configuration Manager")
        print("=" * 40)
        print("Usage:")
        print("  python toggle_cloudwatch.py list          - List available profiles")
        print("  python toggle_cloudwatch.py status        - Show current status")
        print("  python toggle_cloudwatch.py switch <profile> - Switch to profile")
        print("  python toggle_cloudwatch.py validate      - Validate configuration")
        print("  python toggle_cloudwatch.py test          - Test configuration")
        print()
        print("Available profiles: full, minimal, disabled")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == "list":
        manager.list_profiles()
    
    elif command == "status":
        manager.show_status()
    
    elif command == "switch":
        if len(sys.argv) < 3:
            print("❌ Error: Please specify a profile to switch to")
            print("Available profiles: full, minimal, disabled")
            sys.exit(1)
        
        profile = sys.argv[2].lower()
        success = manager.switch_profile(profile)
        
        if success:
            print("\n💡 Next steps:")
            print("1. Update any credentials in the .env file")
            print("2. Restart your Lambda function to pick up changes")
            print("3. Test with: python toggle_cloudwatch.py test")
        
        sys.exit(0 if success else 1)
    
    elif command == "validate":
        success = manager.validate_configuration()
        sys.exit(0 if success else 1)
    
    elif command == "test":
        success = manager.test_configuration()
        sys.exit(0 if success else 1)
    
    else:
        print(f"❌ Error: Unknown command '{command}'")
        print("Available commands: list, status, switch, validate, test")
        sys.exit(1)

if __name__ == "__main__":
    main()