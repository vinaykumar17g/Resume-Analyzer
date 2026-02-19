"""
Quick training script - Simplified version for quick model training
Run this to quickly train a model with synthetic data
"""

import os
import sys

def check_dependencies():
    """Check if all required dependencies are installed"""
    missing = []
    try:
        import numpy
    except ImportError:
        missing.append("numpy")
    
    try:
        import sklearn
    except ImportError:
        missing.append("scikit-learn")
    
    try:
        import sentence_transformers
    except ImportError:
        missing.append("sentence-transformers")
    
    if missing:
        print("Missing dependencies:")
        for dep in missing:
            print(f"  - {dep}")
        print("\nPlease install: pip install -r requirements_training.txt")
        return False
    return True

if __name__ == '__main__':
    print("Checking dependencies...")
    if not check_dependencies():
        sys.exit(1)
    
    print("All dependencies found. Starting training...")
    print("=" * 60)
    
    # Import and run main training
    from train_model import main
    main()

