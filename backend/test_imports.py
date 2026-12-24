#!/usr/bin/env python3
"""
Test backend imports for Render deployment compatibility.
Verifies that all required modules can be imported successfully.
"""

import sys

print("=" * 60)
print("Backend Import Test for Render Deployment")
print("=" * 60)
print()

# Test core Python
print(f"Python version: {sys.version}")
print()

# Test FastAPI and core dependencies
print("Testing FastAPI and core dependencies...")
try:
    import fastapi
    print(f"  ✓ fastapi: {fastapi.__version__}")
except ImportError as e:
    print(f"  ✗ fastapi: {e}")

try:
    import uvicorn
    print(f"  ✓ uvicorn: {uvicorn.__version__}")
except ImportError as e:
    print(f"  ✗ uvicorn: {e}")

try:
    import sqlalchemy
    print(f"  ✓ sqlalchemy: {sqlalchemy.__version__}")
except ImportError as e:
    print(f"  ✗ sqlalchemy: {e}")

try:
    import pydantic
    print(f"  ✓ pydantic: {pydantic.__version__}")
except ImportError as e:
    print(f"  ✗ pydantic: {e}")

print()

# Test PyTorch (CPU-only)
print("Testing PyTorch (CPU-only)...")
try:
    import torch
    print(f"  ✓ torch: {torch.__version__}")
    print(f"    CUDA available: {torch.cuda.is_available()}")
    print(f"    Device count: {torch.cuda.device_count()}")
except ImportError as e:
    print(f"  ✗ torch: {e}")

try:
    import torchvision
    print(f"  ✓ torchvision: {torchvision.__version__}")
except ImportError as e:
    print(f"  ✗ torchvision: {e}")

print()

# Test image processing
print("Testing image processing libraries...")
try:
    import PIL
    print(f"  ✓ Pillow: {PIL.__version__}")
except ImportError as e:
    print(f"  ✗ Pillow: {e}")

try:
    import cv2
    print(f"  ✓ opencv-python-headless: {cv2.__version__}")
except ImportError as e:
    print(f"  ✗ opencv-python-headless: {e}")

try:
    import numpy
    print(f"  ✓ numpy: {numpy.__version__}")
except ImportError as e:
    print(f"  ✗ numpy: {e}")

print()

# Test other dependencies
print("Testing other dependencies...")
try:
    import httpx
    print(f"  ✓ httpx: {httpx.__version__}")
except ImportError as e:
    print(f"  ✗ httpx: {e}")

try:
    import aiofiles
    print(f"  ✓ aiofiles: (version not available)")
except ImportError as e:
    print(f"  ✗ aiofiles: {e}")

print()

# Test application imports
print("Testing application imports...")
try:
    from app.core.config import settings
    print(f"  ✓ app.core.config")
except ImportError as e:
    print(f"  ✗ app.core.config: {e}")

try:
    from app.main import app
    print(f"  ✓ app.main")
except ImportError as e:
    print(f"  ✗ app.main: {e}")

try:
    from app.services.image_deepfake import _load_model
    print(f"  ✓ app.services.image_deepfake")
except ImportError as e:
    print(f"  ✗ app.services.image_deepfake: {e}")

print()

# Test model loading (optional - may be slow)
print("Testing VilaVision model loading (this may take a moment)...")
try:
    from app.services.image_deepfake import _load_model
    model = _load_model()
    if model is not None:
        print(f"  ✓ VilaVision model loaded successfully")
    else:
        print(f"  ✗ VilaVision model failed to load")
except Exception as e:
    print(f"  ✗ VilaVision model loading error: {e}")

print()
print("=" * 60)
print("Import test complete")
print("=" * 60)
