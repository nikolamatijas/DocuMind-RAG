#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""

import sys

from django.core.management import execute_from_command_line

if __name__ == "__main__":
    # DJANGO_SETTINGS_MODULE comes from the environment; there is no implicit default.
    execute_from_command_line(sys.argv)
