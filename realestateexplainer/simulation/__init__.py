"""
Data layer for the property-value simulator and county map.

The views call ``get_provider()`` and use the ``SimulationProvider`` interface
(see ``base.py``). Today it returns a synthetic placeholder
(``mock.MockSimulationProvider``). To introduce a real model later, implement
``SimulationProvider`` in a new module and return it from ``get_provider()``;
the views, URLs and ``simulator.html`` stay untouched.
"""

from .base import SIMULATABLE_FEATURES, SimulationProvider
from .mock import MockSimulationProvider

_provider = None


def get_provider() -> SimulationProvider:
    """Return the process-wide simulation provider (created on first use)."""
    global _provider
    if _provider is None:
        _provider = MockSimulationProvider()
    return _provider


__all__ = ["SIMULATABLE_FEATURES", "SimulationProvider", "MockSimulationProvider", "get_provider"]
