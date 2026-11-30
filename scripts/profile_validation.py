"""Compatibility import for the manual checker; shared service validation."""
import sys
from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from Pet_Finder.domain.profile_validation import CATEGORIES, identity, phone_valid, validate_profile