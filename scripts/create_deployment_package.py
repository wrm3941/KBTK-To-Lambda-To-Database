#!/usr/bin/env python3
"""
AWS Lambda Deployment Package Creator

This script creates a deployment-ready ZIP package for the Kobo data pipeline
Lambda function, including all dependencies and proper directory structure.
"""

import os
import shutil
import zipfile
import subprocess
import sys
import tempfile
from pathlib import Path

class LambdaPackageBuilder:
    """Builds AWS Lambda deployment packages for the Kobo pipeline."""
    
    def __init__(self):
        """Initialize the package builder."""
        self.project_root = Path(__file__).parent.parent
        self.src_dir = self.project_root / "src"
        self.requirements_file = self.project_root / "requirements.txt"
        self.output_file = self.project_root / "kobo-pipeline-deployment.zip"
        
    def create_deployment_package(self, include_layers: bool = True):
        """
        Create a complete Lambda deployment package.
        
        Args:
            include_layers: Whether to include Python dependencies in package
        """
        
        print("🚀 Creating AWS Lambda deployment package...")
        print(f"📁 Project root: {self.project_root}")
        print(f"📦 Output: {self.output_file}")
        
        # Remove existing package
        if self.output_file.exists():
            self.output_file.unlink()
            print("🗑️  Removed existing deployment package")
        
        # Create temporary directory for package contents
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Copy source code
            self._copy_source_code(temp_path)
            
            # Install dependencies if requested
            if include_layers:
                self._install_dependencies(temp_path)
            
            # Copy configuration files
            self._copy_config_files(temp_path)
            
            # Create ZIP package
            self._create_zip_package(temp_path)
        
        print(f"✅ Deployment package created: {self.output_file}")
        print(f"📊 Package size: {self._get_file_size(self.output_file)}")
        
        # Verify package contents
        self._verify_package()
        
        return self.output_file
    
    def _copy_source_code(self, temp_path: Path):
        """Copy source code to temporary directory."""
        print("📋 Copying source code...")
        
        # Copy entire src directory
        dest_src = temp_path / "src"
        shutil.copytree(self.src_dir, dest_src)
        
        # Remove __pycache__ directories
        self._remove_pycache(dest_src)
        
        print(f"✅ Source code copied to {dest_src}")
    
    def _install_dependencies(self, temp_path: Path):
        """Install Python dependencies to temporary directory."""
        print("📦 Installing Python dependencies...")
        
        if not self.requirements_file.exists():
            print("⚠️  No requirements.txt found, skipping dependency installation")
            return
        
        # Install dependencies to temp directory
        pip_target = temp_path / "python"
        
        try:
            subprocess.run([
                sys.executable, "-m", "pip", "install",
                "-r", str(self.requirements_file),
                "-t", str(pip_target),
                "--no-deps"  # Avoid dependency conflicts
            ], check=True, capture_output=True, text=True)
            
            print(f"✅ Dependencies installed to {pip_target}")
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install dependencies: {e}")
            print(f"stdout: {e.stdout}")
            print(f"stderr: {e.stderr}")
            raise
    
    def _copy_config_files(self, temp_path: Path):
        """Copy configuration files to package."""
        print("⚙️  Copying configuration files...")
        
        config_files = [
            "requirements.txt",
            ".env.example",
            ".env.cloudwatch-minimal", 
            ".env.cloudwatch-disabled"
        ]
        
        for config_file in config_files:
            src_file = self.project_root / config_file
            if src_file.exists():
                dest_file = temp_path / config_file
                shutil.copy2(src_file, dest_file)
                print(f"  ✅ Copied {config_file}")
    
    def _create_zip_package(self, temp_path: Path):
        """Create ZIP file from temporary directory contents."""
        print("🗜️  Creating ZIP package...")
        
        with zipfile.ZipFile(self.output_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(temp_path):
                for file in files:
                    file_path = Path(root) / file
                    # Calculate relative path from temp directory
                    arcname = file_path.relative_to(temp_path)
                    zipf.write(file_path, arcname)
                    
        print(f"✅ ZIP package created: {self.output_file}")
    
    def _remove_pycache(self, directory: Path):
        """Remove __pycache__ directories recursively."""
        for root, dirs, files in os.walk(directory, topdown=False):
            if '__pycache__' in dirs:
                pycache_path = Path(root) / '__pycache__'
                shutil.rmtree(pycache_path)
                dirs.remove('__pycache__')
    
    def _get_file_size(self, file_path: Path) -> str:
        """Get human-readable file size."""
        size_bytes = file_path.stat().st_size
        
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        else:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
    
    def _get_file_size_mb(self, file_path: Path) -> float:
        """Get file size in MB as float."""
        size_bytes = file_path.stat().st_size
        return size_bytes / (1024 * 1024)
    
    def _verify_package(self):
        """Verify the deployment package contents."""
        print("🔍 Verifying package contents...")
        
        with zipfile.ZipFile(self.output_file, 'r') as zipf:
            files = zipf.namelist()
            
            # Check for required files
            required_files = [
                'src/handlers/lambda_handler.py',
                'src/utils/config.py',
                'src/utils/cloudwatch.py',
                'src/database/manager.py',
                'src/etl/processor.py'
            ]
            
            missing_files = []
            for required_file in required_files:
                if required_file not in files:
                    missing_files.append(required_file)
            
            if missing_files:
                print(f"❌ Missing required files: {missing_files}")
                raise Exception("Package verification failed")
            
            print(f"✅ Package verification passed ({len(files)} files)")
            
            # Show package structure
            print("\n📋 Package structure:")
            directories = set()
            for file in files[:20]:  # Show first 20 files
                if '/' in file:
                    directories.add(file.split('/')[0])
                print(f"  {file}")
            
            if len(files) > 20:
                print(f"  ... and {len(files) - 20} more files")
            
            print(f"\n📁 Top-level directories: {sorted(directories)}")

def create_lambda_layer_package():
    """Create a separate Lambda layer package for dependencies."""
    print("\n🏗️  Creating Lambda Layer package for dependencies...")
    
    project_root = Path(__file__).parent.parent
    requirements_file = project_root / "requirements.txt"
    layer_output = project_root / "kobo-pipeline-layer.zip"
    
    if not requirements_file.exists():
        print("⚠️  No requirements.txt found, skipping layer creation")
        return None
    
    # Remove existing layer package
    if layer_output.exists():
        layer_output.unlink()
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        python_dir = temp_path / "python"
        
        # Install dependencies
        subprocess.run([
            sys.executable, "-m", "pip", "install",
            "-r", str(requirements_file),
            "-t", str(python_dir)
        ], check=True)
        
        # Create layer ZIP
        with zipfile.ZipFile(layer_output, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(temp_path):
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(temp_path)
                    zipf.write(file_path, arcname)
    
    print(f"✅ Lambda layer created: {layer_output}")
    return layer_output

def main():
    """Main function for command-line usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Create AWS Lambda deployment package")
    parser.add_argument("--no-dependencies", action="store_true",
                       help="Create package without Python dependencies")
    parser.add_argument("--create-layer", action="store_true",
                       help="Create separate Lambda layer for dependencies")
    parser.add_argument("--layers-only", action="store_true",
                       help="Create only Lambda layers, skip main package")
    parser.add_argument("--optimize-size", action="store_true",
                       help="Optimize package size by removing unnecessary files")
    parser.add_argument("--output", type=str,
                       help="Custom output file name")
    
    args = parser.parse_args()
    
    try:
        builder = LambdaPackageBuilder()
        
        # Custom output file
        if args.output:
            builder.output_file = Path(args.output)
        
        # Create Lambda layer only
        if args.layers_only:
            layer_file = create_lambda_layer_package()
            print(f"\n📦 Lambda layer created: {layer_file}")
            print(f"\n💡 Next steps:")
            print(f"1. Upload layer to AWS Lambda")
            print(f"2. Create main function package with --no-dependencies")
            print(f"3. Attach layer to Lambda function")
            return
        
        # Create main deployment package
        include_deps = not args.no_dependencies
        
        # Optimize package size if requested
        if args.optimize_size:
            print("🔧 Optimizing package size...")
            include_deps = False  # Dependencies will be in layer
        
        package_file = builder.create_deployment_package(include_layers=include_deps)
        
        # Check package size and provide recommendations
        package_size_mb = builder._get_file_size_mb(package_file)
        
        if package_size_mb > 50:
            print(f"\n⚠️  Package size ({package_size_mb}MB) exceeds 50MB direct upload limit")
            print(f"📋 Deployment options:")
            print(f"1. Use S3 upload method (supports up to 250MB)")
            print(f"2. Create Lambda layers to reduce package size")
            print(f"3. Remove unnecessary dependencies")
            
            if not args.create_layer:
                print(f"\n💡 Try: python scripts/create_deployment_package.py --create-layer")
        
        # Create Lambda layer if requested
        if args.create_layer:
            layer_file = create_lambda_layer_package()
            
            print(f"\n📦 Deployment artifacts created:")
            print(f"  🚀 Lambda function: {package_file}")
            if layer_file:
                print(f"  📚 Lambda layer: {layer_file}")
        
        print(f"\n💡 Next steps:")
        if package_size_mb > 50:
            print(f"1. Use S3 upload: python scripts/deploy-lambda-s3.py")
            print(f"2. Or create layers: python scripts/create_deployment_package.py --layers-only")
        else:
            print(f"1. Upload {package_file.name} to AWS Lambda")
        print(f"2. Set handler to: src.handlers.lambda_handler.lambda_handler")
        print(f"3. Configure environment variables")
        print(f"4. Test the function")
        
        if args.create_layer and layer_file:
            print(f"5. Create Lambda layer from {layer_file.name}")
            print(f"6. Attach layer to your Lambda function")
        
    except Exception as e:
        print(f"❌ Error creating deployment package: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()