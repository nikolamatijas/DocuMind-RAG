"""Settings for the automated tests."""

from .base import *

# Unroutable on purpose: a test that forgets to fake the provider fails.
OLLAMA_BASE_URL = "http://ollama.invalid"
DOCLING_BASE_URL = "http://docling.invalid"
