#!/usr/bin/env python3
"""
Analyze Lambda deployment package to identify size optimization opportunities.
"""

import zipfile
import os
from pathlib import Path
import argparse

def analyze_package(zip_path):
    """Analyze contents of deployment package and identify large files."""
    
    print(f"📦 Analyzing deployment package: {zip_path}")
    
    if not os.path.exists(zip_path):
        print(f"❌ Package not found: {zip_path}")
        return
    
    total_size = os.path.getsize(zip_path)
    print(f"📊 Total package size: {total_size / (1024*1024):.1f} MB")
    
    # Analyze ZIP contents
    file_sizes = []
    directory_sizes = {}
    
    with zipfile.ZipFile(zip_path, 'r') as zf:
        for info in zf.infolist():
            if not info.is_dir():
                file_sizes.append((info.filename, info.file_size))
                
                # Track directory sizes
                dir_path = str(Path(info.filename).parent)
                if dir_path not in directory_sizes:
                    directory_sizes[dir_path] = 0
                directory_sizes[dir_path] += info.file_size
    
    # Sort by size
    file_sizes.sort(key=lambda x: x[1], reverse=True)
    
    print(f"\n📁 Directory sizes:")
    print("-" * 60)
    for dir_path, size in sorted(directory_sizes.items(), key=lambda x: x[1], reverse=True)[:15]:
        size_mb = size / (1024*1024)
        if size_mb > 0.1:  # Only show directories > 100KB
            print(f"{size_mb:6.1f} MB  {dir_path}")
    
    print(f"\n📄 Largest files:")
    print("-" * 60)
    for filename, size in file_sizes[:20]:
        size_mb = size / (1024*1024)
        if size_mb > 0.1:  # Only show files > 100KB
            print(f"{size_mb:6.1f} MB  {filename}")
    
    # Identify optimization opportunities
    print(f"\n🔍 Optimization opportunities:")
    print("-" * 60)
    
    removable_patterns = {
        "Test files": ["test", "tests", "_test", "pytest"],
        "Documentation": ["doc", "docs", "README", "CHANGELOG", "LICENSE"],
        "Development tools": ["setuptools", "pip", "wheel", "distutils"],
        "Compiled files": [".pyc", ".pyo", "__pycache__"],
        "Examples": ["example", "examples", "sample", "demo"],
        "Type stubs": [".pyi", "py.typed", "stubs"]
    }
    
    total_removable = 0
    
    for category, patterns in removable_patterns.items():
        category_size = 0
        matching_files = []
        
        for filename, size in file_sizes:
            if any(pattern in filename.lower() for pattern in patterns):
                category_size += size
                matching_files.append(filename)
        
        if category_size > 0:
            size_mb = category_size / (1024*1024)
            total_removable += category_size
            print(f"• {category}: {size_mb:.1f} MB ({len(matching_files)} files)")
    
    # Check for large libraries
    large_libraries = {}
    for filename, size in file_sizes:
        if "python/" in filename:
            lib_name = filename.split("python/")[1].split("/")[0]
            if lib_name not in large_libraries:
                large_libraries[lib_name] = 0
            large_libraries[lib_name] += size
    
    print(f"\n📚 Largest libraries:")
    print("-" * 60)
    for lib, size in sorted(large_libraries.items(), key=lambda x: x[1], reverse=True)[:10]:
        size_mb = size / (1024*1024)
        if size_mb > 1:
            print(f"{size_mb:6.1f} MB  {lib}")
    
    # Calculate potential savings
    potential_savings = total_removable / (1024*1024)
    optimized_size = (total_size - total_removable) / (1024*1024)
    
    print(f"\n💡 Optimization summary:")
    print("-" * 60)
    print(f"Current size: {total_size / (1024*1024):.1f} MB")
    print(f"Potential savings: {potential_savings:.1f} MB")
    print(f"Optimized size: {optimized_size:.1f} MB")
    
    if optimized_size < 50:
        print("✅ Would meet 50MB direct upload limit!")
    else:
        print("⚠️  Still exceeds 50MB - consider Lambda Layers")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze Lambda deployment package")
    parser.add_argument("--package", default="kobo-pipeline-deployment.zip", 
                       help="Path to deployment package")
    
    args = parser.parse_args()
    analyze_package(args.package)