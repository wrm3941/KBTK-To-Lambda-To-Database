#!/usr/bin/env python3
"""
Optimized AWS Lambda deployment package creator.
Removes unnecessary files and dependencies to minimize package size.
"""

import os
import shutil
import zipfile
import subprocess
import sys
import tempfile
from pathlib import Path
import fnmatch

class OptimizedLambdaPackageBuilder:
    """Creates size-optimized Lambda deployment packages."""
    
    def __init__(self):
        """Initialize the package builder."""
        self.project_root = Path(__file__).parent.parent
        self.src_dir = self.project_root / "src"
        self.requirements_file = self.project_root / "requirements-production.txt"
        self.output_file = self.project_root / "kobo-pipeline-optimized.zip"
        
    def create_optimized_package(self):
        """Create size-optimized deployment package."""
        
        print("🚀 Creating optimized AWS Lambda deployment package...")
        print(f"📁 Project root: {self.project_root}")
        print(f"📦 Output: {self.output_file}")
        
        # Remove existing package
        if self.output_file.exists():
            self.output_file.unlink()
            print("🗑️  Removed existing package")
        
        # Create temporary directory
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Copy source code
            self._copy_source_code(temp_path)
            
            # Install optimized dependencies
            self._install_optimized_dependencies(temp_path)
            
            # Optimize installed packages
            self._optimize_packages(temp_path)
            
            # Create ZIP package
            self._create_zip_package(temp_path)
        
        package_size = self._get_file_size(self.output_file)
        package_size_mb = self._get_file_size_mb(self.output_file)
        
        print(f"✅ Optimized package created: {self.output_file}")
        print(f"📊 Package size: {package_size}")
        
        if package_size_mb <= 50:
            print("🎉 Package meets 50MB direct upload limit!")
        else:
            print("⚠️  Package still exceeds 50MB - consider Lambda Layers")
        
        return self.output_file
    
    def _copy_source_code(self, temp_path: Path):
        """Copy source code to temporary directory."""
        print("📋 Copying source code...")
        
        dest_src = temp_path / "src"
        shutil.copytree(self.src_dir, dest_src)
        
        # Remove __pycache__ directories
        self._remove_pycache(dest_src)
        
        print(f"✅ Source code copied")
    
    def _install_optimized_dependencies(self, temp_path: Path):
        """Install dependencies with optimization flags."""
        print("📦 Installing optimized dependencies...")
        
        if not self.requirements_file.exists():
            print("⚠️  Production requirements file not found, using main requirements")
            self.requirements_file = self.project_root / "requirements.txt"
        
        pip_target = temp_path / "python"
        
        try:
            # Install with optimization flags
            subprocess.run([
                sys.executable, "-m", "pip", "install",
                "-r", str(self.requirements_file),
                "-t", str(pip_target),
                "--no-deps",  # Don't install sub-dependencies
                "--no-compile",  # Don't compile .pyc files yet
                "--disable-pip-version-check"
            ], check=True, capture_output=True, text=True)
            
            print(f"✅ Dependencies installed")
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install dependencies: {e}")
            print(f"stdout: {e.stdout}")
            print(f"stderr: {e.stderr}")
            raise
    
    def _optimize_packages(self, temp_path: Path):
        """Remove unnecessary files from installed packages."""
        print("🔧 Optimizing package contents...")
        
        python_dir = temp_path / "python"
        if not python_dir.exists():
            return
        
        # Patterns of files/directories to remove
        remove_patterns = [
            # Test files
            "*/tests/*", "*/test/*", "*test*.py", "*Test*.py",
            # Documentation
            "*/docs/*", "*/doc/*", "README*", "CHANGELOG*", "LICENSE*", "COPYING*",
            # Examples and samples
            "*/examples/*", "*/example/*", "*/samples/*", "*/demo/*",
            # Development tools
            "*/setuptools/*", "*/pip/*", "*/wheel/*", "*/distutils/*",
            # Type stubs
            "*.pyi", "py.typed", "*/stubs/*",
            # Compiled files that will be regenerated
            "__pycache__/*", "*.pyc", "*.pyo",
            # Binary executables (usually not needed in Lambda)
            "*/bin/*", "*.exe",
            # Large data files in moto (testing library)
            "*/moto/*/resources/*",
            # Unnecessary numpy test data
            "*/numpy/*/tests/*",
            # Large locale data
            "*/babel/locale-data/*",
            # Pandas test data
            "*/pandas/tests/*"
        ]
        
        removed_size = 0
        removed_count = 0
        
        for pattern in remove_patterns:
            for file_path in python_dir.rglob("*"):
                if file_path.is_file() and fnmatch.fnmatch(str(file_path.relative_to(python_dir)), pattern):
                    try:
                        file_size = file_path.stat().st_size
                        file_path.unlink()
                        removed_size += file_size
                        removed_count += 1
                    except (OSError, PermissionError):
                        pass
                elif file_path.is_dir() and fnmatch.fnmatch(str(file_path.relative_to(python_dir)), pattern):
                    try:
                        dir_size = sum(f.stat().st_size for f in file_path.rglob("*") if f.is_file())
                        shutil.rmtree(file_path)
                        removed_size += dir_size
                        removed_count += 1
                    except (OSError, PermissionError):
                        pass
        
        print(f"🗑️  Removed {removed_count} files/directories ({removed_size / (1024*1024):.1f} MB)")
        
        # Specific optimizations for large libraries
        self._optimize_numpy(python_dir)
        self._optimize_pandas(python_dir) 
        self._optimize_moto(python_dir)
    
    def _optimize_numpy(self, python_dir: Path):
        """Optimize numpy package."""
        numpy_dir = python_dir / "numpy"
        if not numpy_dir.exists():
            return
        
        print("🔧 Optimizing numpy...")
        
        # Remove test directories
        test_dirs = list(numpy_dir.rglob("tests"))
        for test_dir in test_dirs:
            if test_dir.is_dir():
                shutil.rmtree(test_dir, ignore_errors=True)
        
        # Remove large development files
        dev_files = [
            "numpy/distutils",
            "numpy/f2py/tests",
            "numpy/testing",
        ]
        
        for dev_file in dev_files:
            dev_path = python_dir / dev_file
            if dev_path.exists():
                if dev_path.is_dir():
                    shutil.rmtree(dev_path, ignore_errors=True)
                else:
                    dev_path.unlink(missing_ok=True)
    
    def _optimize_pandas(self, python_dir: Path):
        """Optimize pandas package."""
        pandas_dir = python_dir / "pandas"
        if not pandas_dir.exists():
            return
        
        print("🔧 Optimizing pandas...")
        
        # Remove test directories and files
        test_paths = [
            "pandas/tests",
            "pandas/io/clipboard",  # Clipboard functionality not needed in Lambda
            "pandas/plotting",      # Plotting not typically needed
        ]
        
        for test_path in test_paths:
            full_path = python_dir / test_path
            if full_path.exists():
                if full_path.is_dir():
                    shutil.rmtree(full_path, ignore_errors=True)
                else:
                    full_path.unlink(missing_ok=True)
    
    def _optimize_moto(self, python_dir: Path):
        """Optimize or remove moto package (testing library)."""
        moto_dir = python_dir / "moto"
        if not moto_dir.exists():
            return
        
        print("🗑️  Removing moto (testing library not needed in production)...")
        shutil.rmtree(moto_dir, ignore_errors=True)
    
    def _remove_pycache(self, directory: Path):
        """Remove __pycache__ directories recursively."""
        for pycache_dir in directory.rglob("__pycache__"):
            if pycache_dir.is_dir():
                shutil.rmtree(pycache_dir, ignore_errors=True)
    
    def _create_zip_package(self, temp_path: Path):
        """Create ZIP file from temporary directory contents."""
        print("🗜️  Creating optimized ZIP package...")
        
        with zipfile.ZipFile(self.output_file, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zipf:
            for root, dirs, files in os.walk(temp_path):
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(temp_path)
                    zipf.write(file_path, arcname)
        
        print(f"✅ Optimized ZIP package created")
    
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

def main():
    """Main execution function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Create optimized Lambda deployment package")
    parser.add_argument("--analyze", action="store_true", help="Analyze package after creation")
    
    args = parser.parse_args()
    
    try:
        builder = OptimizedLambdaPackageBuilder()
        package_file = builder.create_optimized_package()
        
        if args.analyze:
            print(f"\n📊 Analyzing optimized package...")
            # Import and run analysis
            import sys
            sys.path.append(str(Path(__file__).parent))
            from analyze_package_size import analyze_package
            analyze_package(str(package_file))
        
        print(f"\n💡 Next steps:")
        print(f"1. Test deployment: aws lambda update-function-code --function-name YOUR_FUNCTION --zip-file fileb://{package_file.name}")
        print(f"2. Monitor function performance")
        print(f"3. Consider Lambda Layers for even better optimization")
        
    except Exception as e:
        print(f"❌ Error creating optimized package: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()