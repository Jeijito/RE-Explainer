"""
Placeholder simulation data (NO machine learning).

This replaces the removed scikit-learn model with deterministic, synthetic
values so the simulator page and the county map keep working end to end. The
numbers are invented for development: they are plausible in magnitude and
react in the direction the page's explanations describe (higher mortgage rate
-> lower projected price, higher income -> higher, ...), but they do not
represent real California housing data.

Deterministic on purpose: the same county/date always yields the same values,
so the UI is stable between requests and tests are reproducible. Any county
name is accepted (values are derived from a hash of the name), so counties
drawn on the map that are not in ``CALIFORNIA_COUNTIES`` still work.
"""

import calendar
import hashlib
import math
from datetime import date

from .base import SIMULATABLE_FEATURES, SimulationProvider

CALIFORNIA_COUNTIES = [
    "Alameda", "Alpine", "Amador", "Butte", "Calaveras", "Colusa",
    "Contra Costa", "Del Norte", "El Dorado", "Fresno", "Glenn", "Humboldt",
    "Imperial", "Inyo", "Kern", "Kings", "Lake", "Lassen", "Los Angeles",
    "Madera", "Marin", "Mariposa", "Mendocino", "Merced", "Modoc", "Mono",
    "Monterey", "Napa", "Nevada", "Orange", "Placer", "Plumas", "Riverside",
    "Sacramento", "San Benito", "San Bernardino", "San Diego",
    "San Francisco", "San Joaquin", "San Luis Obispo", "San Mateo",
    "Santa Barbara", "Santa Clara", "Santa Cruz", "Shasta", "Sierra",
    "Siskiyou", "Solano", "Sonoma", "Stanislaus", "Sutter", "Tehama",
    "Trinity", "Tulare", "Tuolumne", "Ventura", "Yolo", "Yuba",
]

# Statewide ranges (same shape and values the page previously used as its
# fallback). "mean/p25/p75" are what the UI shows as typical values.
GLOBAL_RANGES = {
    "mortgage_rate": {"min": 5.5, "max": 8.5, "mean": 7.0, "p25": 6.5, "p75": 7.5},
    "inflation_yoy": {"min": 2.0, "max": 4.5, "mean": 3.2, "p25": 2.8, "p75": 3.6},
    "median_income": {"min": 50000, "max": 120000, "mean": 75000, "p25": 65000, "p75": 85000},
    "housing_growth_pct": {"min": -0.01, "max": 0.05, "mean": 0.02, "p25": 0.01, "p75": 0.03},
    "population_growth_pct": {"min": -0.02, "max": 0.08, "mean": 0.02, "p25": 0.01, "p75": 0.04},
    "median_age": {"min": 30, "max": 45, "mean": 38, "p25": 35, "p75": 40},
    "share_25_44": {"min": 20, "max": 35, "mean": 28, "p25": 26, "p75": 30},
    "share_65_plus": {"min": 10, "max": 25, "mean": 17, "p25": 14, "p75": 20},
}

# Same in every county (the original model treated these as market-wide).
GLOBAL_FEATURES = {"mortgage_rate", "inflation_yoy"}

# Effect on the 3-month price change, in percentage points per +1 unit of the
# feature (decimal features such as housing_growth_pct are per +1.00 = 100 %).
SENSITIVITY = {
    "mortgage_rate": -0.8,
    "inflation_yoy": -0.4,
    "median_income": 0.00003,
    "housing_growth_pct": 20.0,
    "population_growth_pct": 15.0,
    "median_age": -0.03,
    "share_25_44": 0.04,
    "share_65_plus": -0.04,
}


def _month_ends(first_year: int, last_year: int) -> list[str]:
    dates = []
    for year in range(first_year, last_year + 1):
        for month in range(1, 13):
            day = calendar.monthrange(year, month)[1]
            dates.append(date(year, month, day).isoformat())
    return dates


AVAILABLE_DATES = _month_ends(2023, 2025)


def _unit(*parts) -> float:
    """Deterministic pseudo-random number in [0, 1) derived from ``parts``."""
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class MockSimulationProvider(SimulationProvider):
    """Deterministic synthetic implementation of ``SimulationProvider``."""

    # ---- lookups -------------------------------------------------------

    def get_counties(self) -> list[str]:
        return sorted(CALIFORNIA_COUNTIES)

    def get_feature_ranges(self) -> dict:
        return {name: dict(rng) for name, rng in GLOBAL_RANGES.items()}

    def get_county_ranges(self, county: str) -> dict:
        ranges = {}
        for name in SIMULATABLE_FEATURES:
            glob = GLOBAL_RANGES[name]
            if name in GLOBAL_FEATURES:
                ranges[name] = dict(glob)
                continue
            span = glob["max"] - glob["min"]
            center = self._county_center(county, name)
            half = 0.3 * span
            ranges[name] = {
                "min": round(center - half, 6),
                "max": round(center + half, 6),
                "mean": round(center, 6),
                "p25": round(center - half / 2, 6),
                "p75": round(center + half / 2, 6),
            }
        return ranges

    def get_available_dates(self, county: str) -> list[str]:
        return list(AVAILABLE_DATES)

    def get_baseline(self, county: str, date_str: str) -> dict | None:
        if date_str not in AVAILABLE_DATES:
            return None
        idx = AVAILABLE_DATES.index(date_str)
        baseline = {}
        for name in SIMULATABLE_FEATURES:
            glob = GLOBAL_RANGES[name]
            span = glob["max"] - glob["min"]
            if name in GLOBAL_FEATURES:
                value = glob["mean"] + 0.2 * span * math.sin(idx / 5 + (0 if name == "mortgage_rate" else 1.5))
                value = _clamp(value, glob["min"], glob["max"])
            else:
                phase = _unit(county, name, "phase") * 6.28
                value = self._county_center(county, name) + 0.05 * span * math.sin(idx / 6 + phase)
            baseline[name] = round(value, 6)
        return baseline

    # ---- scenario ------------------------------------------------------

    def predict(self, county: str, date_str: str, **changes: float) -> dict:
        baseline = self.get_baseline(county, date_str)
        if baseline is None:
            raise ValueError(f"No data for county '{county}' on {date_str}.")
        unknown = [name for name in changes if name not in SENSITIVITY]
        if unknown:
            raise ValueError(f"Column '{unknown[0]}' does not exist.")

        idx = AVAILABLE_DATES.index(date_str)
        baseline_zhvi = (
            250_000 + 1_250_000 * _unit(county, "zhvi")
        ) * (1 + 0.003 * idx)
        baseline_pct = -0.5 + 3.0 * _unit(county, "pred") + 0.4 * math.sin(idx / 4)

        effect = sum(
            SENSITIVITY[name] * (value - baseline[name])
            for name, value in changes.items()
        )
        scenario_pct = baseline_pct + effect

        baseline_projected = baseline_zhvi * (1 + baseline_pct / 100.0)
        scenario_projected = baseline_zhvi * (1 + scenario_pct / 100.0)

        return {
            "county": county,
            "date": date_str,
            "baseline_zhvi": round(baseline_zhvi, 2),
            "baseline_pred_3mo_pct_change": round(baseline_pct, 4),
            "scenario_pred_3mo_pct_change": round(scenario_pct, 4),
            "difference_pct_points": round(scenario_pct - baseline_pct, 4),
            "baseline_projected_zhvi_after_3mo": round(baseline_projected, 2),
            "scenario_projected_zhvi_after_3mo": round(scenario_projected, 2),
            "difference_in_projected_zhvi": round(scenario_projected - baseline_projected, 2),
            "changes_applied": dict(changes),
            "confidence": self._assess_confidence(changes),
            "placeholder": True,
        }

    # ---- helpers -------------------------------------------------------

    @staticmethod
    def _county_center(county: str, feature: str) -> float:
        glob = GLOBAL_RANGES[feature]
        span = glob["max"] - glob["min"]
        return glob["min"] + span * (0.3 + 0.4 * _unit(county, feature))

    @staticmethod
    def _assess_confidence(changes: dict) -> dict:
        rank = {"normal": 0, "stretched": 1, "extrapolation": 2}
        overall = "normal"
        inputs = {}
        for name, value in changes.items():
            glob = GLOBAL_RANGES[name]
            span = glob["max"] - glob["min"]
            p05 = glob["min"] + 0.05 * span
            p95 = glob["min"] + 0.95 * span
            if value < glob["min"] or value > glob["max"]:
                tier = "extrapolation"
            elif value < p05 or value > p95:
                tier = "stretched"
            else:
                tier = "normal"
            inputs[name] = {
                "tier": tier, "value": value, "p05": p05, "p95": p95,
                "min": glob["min"], "max": glob["max"],
            }
            if rank[tier] > rank[overall]:
                overall = tier
        return {"inputs": inputs, "overall": overall}
