"""
Setup Verification Script
Checks if all dependencies are installed correctly
"""

import sys

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ required. Current version:", sys.version)
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def check_dependencies():
    """Check if all required packages are installed"""
    required_packages = [
        'torch',
        'torchvision',
        'diffusers',
        'transformers',
        'accelerate',
        'flask',
        'flask_cors',
        'PIL',
        'numpy'
    ]
    
    missing = []
    for package in required_packages:
        try:
            if package == 'PIL':
                __import__('PIL')
            else:
                __import__(package)
            print(f"✅ {package} installed")
        except ImportError:
            print(f"❌ {package} NOT installed")
            missing.append(package)
    
    return len(missing) == 0, missing

def check_torch():
    """Check PyTorch installation and CUDA availability"""
    try:
        import torch
        print(f"✅ PyTorch version: {torch.__version__}")
        
        if torch.cuda.is_available():
            print(f"✅ CUDA available: {torch.cuda.get_device_name(0)}")
            print(f"✅ CUDA version: {torch.version.cuda}")
        else:
            print("⚠️  CUDA not available (will use CPU - slower)")
        
        return True
    except ImportError:
        print("❌ PyTorch not installed")
        return False

def main():
    """Run all checks"""
    print("=" * 50)
    print("AI Image Generator - Setup Verification")
    print("=" * 50)
    print()
    
    all_ok = True
    
    # Check Python version
    print("Checking Python version...")
    if not check_python_version():
        all_ok = False
    print()
    
    # Check dependencies
    print("Checking dependencies...")
    deps_ok, missing = check_dependencies()
    if not deps_ok:
        all_ok = False
        print(f"\n⚠️  Missing packages: {', '.join(missing)}")
        print("Install with: pip install -r requirements.txt")
    print()
    
    # Check PyTorch
    print("Checking PyTorch...")
    if not check_torch():
        all_ok = False
    print()
    
    # Summary
    print("=" * 50)
    if all_ok:
        print("✅ All checks passed! You're ready to run the application.")
        print("Run: python app.py  (or use flask run)")
    else:
        print("❌ Some checks failed. Please install missing dependencies.")
    print("=" * 50)

if __name__ == "__main__":
    main()




