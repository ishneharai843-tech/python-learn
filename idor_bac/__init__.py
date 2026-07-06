"""idor_bac: an authorization-differential testing engine for IDOR/BAC.

This package is intended for AUTHORIZED security testing of systems you own
or are explicitly permitted to test. See docs/PLAYBOOK.md and README.md.
"""

__version__ = "0.1.0"

from .models import Identity, RequestSpec, ReplayResult, Finding

__all__ = [
    "Identity",
    "RequestSpec",
    "ReplayResult",
    "Finding",
    "__version__",
]
