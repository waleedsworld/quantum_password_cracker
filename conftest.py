"""Pytest configuration.

Placing a ``conftest.py`` at the repository root puts the project directory on
``sys.path`` so the test modules under ``tests/`` can import ``grover_cracker``
without an installed package or editable install.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
