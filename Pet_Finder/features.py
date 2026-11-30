"""Runtime feature gates. Read enabled after the reported two-account matrix."""
import os


def conventional_data_model_enabled() -> bool:
    """Opt-in only after the matching conventional Xano batch is published."""
    return os.getenv("PETFINDER_CONVENTIONAL_DATA_MODEL", "0") == "1"


def profile_read_enabled() -> bool:
    return os.getenv("PETFINDER_PROFILE_READ_ENABLED", "1") == "1"


def profile_write_enabled() -> bool:
    # Publication does not replace authorized functional write validation.
    return os.getenv("PETFINDER_PROFILE_WRITE_ENABLED", "0") == "1"


def quiz_read_enabled() -> bool:
    # The legacy flag is the full quiz (including saving). A GET-only acceptance
    # can enable the new read gate without granting the legacy write gate.
    return (os.getenv("PETFINDER_QUIZ_READ_ENABLED", "0") == "1" or
            os.getenv("PETFINDER_QUIZ_ENABLED", "0") == "1")


def discovery_advanced_enabled() -> bool:
    """Filters, details and further pages await populated runtime acceptance."""
    return os.getenv("PETFINDER_DISCOVERY_ADVANCED_ENABLED", "0") == "1"


def pet_management_read_enabled() -> bool:
    return (os.getenv("PETFINDER_PET_MANAGEMENT_READ_ENABLED", "0") == "1" or
            os.getenv("PETFINDER_PET_MANAGEMENT_ENABLED", "0") == "1")


def organization_read_enabled() -> bool:
    return (os.getenv("PETFINDER_ORGANIZATION_READ_ENABLED", "0") == "1" or
            os.getenv("PETFINDER_ORGANIZATION_WRITE_ENABLED", "0") == "1")


def institutional_profile_enabled() -> bool:
    """Independent gate for the conventional institutional profile integration."""
    return os.getenv("PETFINDER_INSTITUTIONAL_PROFILE_ENABLED", "0") == "1"


def institutional_profile_write_enabled() -> bool:
    return (institutional_profile_enabled() and
            os.getenv("PETFINDER_ORGANIZATION_WRITE_ENABLED", "0") == "1")
