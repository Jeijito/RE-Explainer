"""
Contract between the simulator/map views and whatever produces simulation data.

The views (``realestateexplainer/views.py``) only talk to this interface, never
to a concrete implementation. To plug in a real model later, write a class that
subclasses ``SimulationProvider`` and point ``get_provider()`` (see
``__init__.py``) at it. Nothing in the views or in ``simulator.html`` has to
change as long as the return shapes documented here are preserved.

Shapes (these are exactly what ``simulator.html`` reads):

    feature range      {"min": float, "max": float, "mean": float,
                        "p25": float, "p75": float}
    ranges             {feature_name: feature range, ...}
    baseline values    {feature_name: float, ...}   (see SIMULATABLE_FEATURES)
    prediction         see ``predict`` below

Percent-like features (``housing_growth_pct``, ``population_growth_pct``) are
expressed as decimals (0.02 == 2 %); the page multiplies/divides by 100 itself.
"""

from abc import ABC, abstractmethod

# Features the simulator form can change. Kept identical to the original
# implementation so request/response payloads stay compatible.
SIMULATABLE_FEATURES = [
    "mortgage_rate",
    "inflation_yoy",
    "median_income",
    "housing_growth_pct",
    "population_growth_pct",
    "median_age",
    "share_25_44",
    "share_65_plus",
]


class SimulationProvider(ABC):
    """Source of counties, date lists, feature ranges, baselines and predictions."""

    @abstractmethod
    def get_counties(self) -> list[str]:
        """Sorted county names the provider has data for."""

    @abstractmethod
    def get_feature_ranges(self) -> dict:
        """Global ranges for every simulatable feature."""

    @abstractmethod
    def get_county_ranges(self, county: str) -> dict:
        """Ranges for one county (fall back to global ranges if unknown)."""

    @abstractmethod
    def get_available_dates(self, county: str) -> list[str]:
        """Ascending ISO dates (YYYY-MM-DD) with data for the county."""

    @abstractmethod
    def get_baseline(self, county: str, date_str: str) -> dict | None:
        """Baseline feature values for a county/date, or ``None`` if unavailable."""

    @abstractmethod
    def predict(self, county: str, date_str: str, **changes: float) -> dict:
        """
        Compare the baseline against a scenario in which ``changes`` are applied.

        Must raise ``ValueError`` for an unknown county/date. Returns::

            {
              "county": str, "date": "YYYY-MM-DD",
              "baseline_zhvi": float,
              "baseline_pred_3mo_pct_change": float,
              "scenario_pred_3mo_pct_change": float,
              "difference_pct_points": float,
              "baseline_projected_zhvi_after_3mo": float,
              "scenario_projected_zhvi_after_3mo": float,
              "difference_in_projected_zhvi": float,
              "changes_applied": {feature: value},
              "confidence": {"overall": "normal|stretched|extrapolation",
                             "inputs": {feature: {"tier", "value", "p05",
                                                  "p95", "min", "max"}}},
            }
        """
