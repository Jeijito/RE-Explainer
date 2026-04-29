import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "ModelData" / "model_data_complete.csv"
TARGET_COL = "target_3mo_pct_change"

GLOBAL_FEATURES = {"mortgage_rate", "inflation_yoy"}

BASE_FEATURES = [
    "zhvi", "zhvi_lag_3", "zhvi_change_1mo", "housing_growth_pct", "population_growth_pct",
    "population_change_1mo", "mortgage_rate", "rate_change_3mo", "inflation_yoy",
    "income_rel_county", "population_total", "share_25_44", "share_65_plus", "median_age",
    "month_sin", "month_cos",
]

ADAPTIVE_FEATURES = ["mortgage_rate", "income_rel_county", "housing_growth_pct"]

SIMULATABLE_FEATURES = [
    "mortgage_rate", "inflation_yoy", "median_income", "housing_growth_pct",
    "population_growth_pct", "median_age", "share_25_44", "share_65_plus",
]

def load_and_prepare_data(csv_path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["county", "date"]).reset_index(drop=True)

    df["month"] = df["date"].dt.month
    df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12)
    df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12)
    df["zhvi_lag_3"] = df.groupby("county")["zhvi"].shift(3)
    df["zhvi_change_1mo"] = df.groupby("county")["zhvi"].pct_change() * 100
    df["population_change_1mo"] = df.groupby("county")["population_total"].pct_change() * 100

    rate_by_date = df[["date", "mortgage_rate"]].drop_duplicates().sort_values("date").copy()
    rate_by_date["rate_change_3mo"] = rate_by_date["mortgage_rate"].diff(3)
    df["rate_change_3mo"] = df["date"].map(rate_by_date.set_index("date")["rate_change_3mo"])

    df["county_income_mean"] = df.groupby("county")["median_income"].transform("mean")
    df["income_rel_county"] = df["median_income"] / df["county_income_mean"]

    df = df.dropna(subset=["zhvi_lag_3", "rate_change_3mo", TARGET_COL]).reset_index(drop=True)
    return df


def time_based_split(df: pd.DataFrame, test_fraction: float = 0.2):
    unique_dates = np.sort(df["date"].unique())
    split_idx = int(len(unique_dates) * (1 - test_fraction))
    split_date = unique_dates[split_idx]
    train_df = df[df["date"] < split_date].copy()
    test_df = df[df["date"] >= split_date].copy()
    return train_df, test_df, split_date


def make_model_matrix(df: pd.DataFrame, county_levels: list[str]) -> pd.DataFrame:
    df = df.reset_index(drop=True)
    missing_cols = set(BASE_FEATURES) - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing columns in dataframe: {missing_cols}")

    base = df[BASE_FEATURES].copy()
    county_cat = pd.Categorical(df["county"], categories=county_levels)
    county_dummies = pd.get_dummies(county_cat, prefix="county", dtype=float)

    interaction_parts = []
    for feat in ADAPTIVE_FEATURES:
        inter = county_dummies.mul(df[feat].values, axis=0)
        inter.columns = [f"{feat}__x__{col}" for col in county_dummies.columns]
        interaction_parts.append(inter)

    X = pd.concat([base, county_dummies] + interaction_parts, axis=1)
    return X


def build_model():
    return Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", Ridge(alpha=20.0)),
    ])


def train_model(df: pd.DataFrame):
    train_df, test_df, split_date = time_based_split(df)
    train_df = train_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)

    county_levels = sorted(df["county"].unique().tolist())
    pipeline = build_model()

    X_train = make_model_matrix(train_df, county_levels)
    y_train = train_df[TARGET_COL]
    X_test = make_model_matrix(test_df, county_levels)
    y_test = test_df[TARGET_COL]

    pipeline.fit(X_train, y_train)
    train_pred = pipeline.predict(X_train)
    test_pred = pipeline.predict(X_test)

    return pipeline, county_levels, X_train.columns.tolist(), train_df, test_df


def recompute_engineered_features(full_df: pd.DataFrame, row_index: int) -> pd.DataFrame:
    df = full_df.copy()
    county = df.loc[row_index, "county"]
    county_mask = df["county"] == county
    county_df = df.loc[county_mask].sort_values("date").copy()
    original_idx = county_df.index

    county_df["month_sin"] = np.sin(2 * np.pi * county_df["month"] / 12)
    county_df["month_cos"] = np.cos(2 * np.pi * county_df["month"] / 12)
    county_df["zhvi_lag_3"] = county_df["zhvi"].shift(3)
    county_df["zhvi_change_1mo"] = county_df["zhvi"].pct_change() * 100
    county_df["population_change_1mo"] = county_df["population_total"].pct_change() * 100

    rate_by_date = df[["date", "mortgage_rate"]].drop_duplicates().sort_values("date").copy()
    rate_by_date["rate_change_3mo"] = rate_by_date["mortgage_rate"].diff(3)
    county_df["rate_change_3mo"] = county_df["date"].map(rate_by_date.set_index("date")["rate_change_3mo"])
    county_df["income_rel_county"] = county_df["median_income"] / county_df["county_income_mean"]

    county_df.index = original_idx
    df.loc[original_idx, county_df.columns] = county_df
    return df


def assess_input_confidence(df: pd.DataFrame, changes: dict) -> dict:
    assessments = {}
    overall = "normal"
    tier_rank = {"normal": 0, "stretched": 1, "extrapolation": 2}

    for col, val in changes.items():
        if col not in df.columns:
            continue

        s = df[col].dropna()
        if len(s) == 0:
            continue

        lo_pct = s.quantile(0.05)
        hi_pct = s.quantile(0.95)
        lo_abs = s.min()
        hi_abs = s.max()

        if val < lo_abs or val > hi_abs:
            tier = "extrapolation"
        elif val < lo_pct or val > hi_pct:
            tier = "stretched"
        else:
            tier = "normal"

        assessments[col] = {
            "tier": tier,
            "value": val,
            "p05": lo_pct,
            "p95": hi_pct,
            "min": lo_abs,
            "max": hi_abs,
        }

        if tier_rank[tier] > tier_rank[overall]:
            overall = tier

    return {"inputs": assessments, "overall": overall}


class HousePriceSimulator:
    def __init__(self, df: pd.DataFrame, model: Pipeline, county_levels: list[str], model_columns: list[str]):
        self.df = df.copy()
        self.model = model
        self.county_levels = county_levels
        self.model_columns = model_columns

    def get_baseline_row(self, county: str, date: str | pd.Timestamp) -> pd.Series:
        date = pd.to_datetime(date)
        subset = self.df[(self.df["county"] == county) & (self.df["date"] == date)]
        if subset.empty:
            available = self.df[self.df["county"] == county]["date"].sort_values()
            if available.empty:
                raise ValueError(f"County '{county}' not found.")
            nearest_date = available.iloc[(available - date).abs().argmin()]
            raise ValueError(
                f"No exact row found for county={county}, date={date.date()}. "
                f"Nearest available date is {nearest_date.date()}."
            )
        return subset.iloc[0].copy()

    def simulate(self, county: str, date: str, changes: dict, apply_pct_to_zhvi: bool = True) -> dict:
        date = pd.to_datetime(date)
        subset = self.df[(self.df["county"] == county) & (self.df["date"] == date)]
        if subset.empty:
            available = self.df[self.df["county"] == county]["date"].sort_values()
            if available.empty:
                raise ValueError(f"County '{county}' not found.")
            nearest_date = available.iloc[(available - date).abs().argmin()]
            raise ValueError(
                f"No exact row found for county={county}, date={date.date()}. "
                f"Nearest available date is {nearest_date.date()}."
            )

        row_idx = subset.index[0]
        baseline = self.df.loc[row_idx].copy()
        scenario_df = self.df.copy()

        for col, new_value in changes.items():
            if col not in scenario_df.columns:
                raise ValueError(f"Column '{col}' does not exist.")
            if col in GLOBAL_FEATURES:
                scenario_df.loc[scenario_df["date"] == date, col] = new_value
            else:
                scenario_df.loc[row_idx, col] = new_value

        scenario_df = recompute_engineered_features(scenario_df, row_idx)
        scenario = scenario_df.loc[row_idx].copy()
        confidence = assess_input_confidence(self.df, changes)

        X_base = make_model_matrix(pd.DataFrame([baseline]), self.county_levels)
        X_scn = make_model_matrix(pd.DataFrame([scenario]), self.county_levels)
        X_base = X_base.reindex(columns=self.model_columns, fill_value=0.0)
        X_scn = X_scn.reindex(columns=self.model_columns, fill_value=0.0)

        baseline_pred_pct = float(self.model.predict(X_base)[0])
        scenario_pred_pct = float(self.model.predict(X_scn)[0])
        baseline_zhvi = float(baseline["zhvi"])

        if apply_pct_to_zhvi:
            baseline_projected_zhvi = baseline_zhvi * (1 + baseline_pred_pct / 100.0)
            scenario_projected_zhvi = baseline_zhvi * (1 + scenario_pred_pct / 100.0)
            dollar_change = scenario_projected_zhvi - baseline_projected_zhvi
        else:
            baseline_projected_zhvi = None
            scenario_projected_zhvi = None
            dollar_change = None

        return {
            "county": county,
            "date": date.date().isoformat(),
            "baseline_zhvi": baseline_zhvi,
            "baseline_pred_3mo_pct_change": baseline_pred_pct,
            "scenario_pred_3mo_pct_change": scenario_pred_pct,
            "difference_pct_points": scenario_pred_pct - baseline_pred_pct,
            "baseline_projected_zhvi_after_3mo": baseline_projected_zhvi,
            "scenario_projected_zhvi_after_3mo": scenario_projected_zhvi,
            "difference_in_projected_zhvi": dollar_change,
            "changes_applied": changes,
            "confidence": confidence,
        }
