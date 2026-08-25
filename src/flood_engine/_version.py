"""Single source of truth for the flood-engine version at runtime.

The literal is duplicated in ``pyproject.toml`` because the build backend
reads static metadata and this module must not perform I/O at import time.
``tests/contract/test_mamut_boundary.py`` fails when the two drift, so the
duplication cannot become a disagreement.
"""

from __future__ import annotations

__version__ = "0.1.0"
