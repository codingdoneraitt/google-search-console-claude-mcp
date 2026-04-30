"""Pytest configuration — adds app/ to sys.path so imports resolve."""

import sys
from pathlib import Path

# Allow tests to import from app/ without installing the package
sys.path.insert(0, str(Path(__file__).parent.parent / "app"))
