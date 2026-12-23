"""Access to environment variables. Only the config package reads them."""

import os

from django.core.exceptions import ImproperlyConfigured


def get_env_variable(name: str) -> str:
    """Return a required variable, failing at startup when it is missing or empty."""
    value = os.environ.get(name, "")
    if not value:
        raise ImproperlyConfigured(f"Set the {name} environment variable (see .env.example).")
    return value
