import os
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from train_simple import (
    load_and_prepare_data, 
    train_model, 
    HousePriceSimulator,
    CSV_PATH,
    TARGET_COL,
    SIMULATABLE_FEATURES
)

class HousePricePredictor:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(HousePricePredictor, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        df = load_and_prepare_data(CSV_PATH)
        self.model, self.county_levels, self.model_columns, self.train_df, self.test_df = train_model(df)
        self.df = df
        self.counties = sorted(df['county'].unique().tolist())
        self.simulator = HousePriceSimulator(df, self.model, self.county_levels, self.model_columns)
    
    def get_counties(self):
        return self.counties
    
    def get_feature_ranges(self):
        ranges = {}
        for feat in SIMULATABLE_FEATURES:
            if feat in self.df.columns:
                s = self.df[feat].dropna()
                if len(s) > 0:
                    ranges[feat] = {
                        "min": float(s.min()),
                        "max": float(s.max()),
                        "mean": float(s.mean()),
                        "p25": float(s.quantile(0.25)),
                        "p75": float(s.quantile(0.75)),
                    }
        return ranges
    
    def get_available_dates(self, county):
        county_data = self.df[self.df['county'] == county]
        if len(county_data) == 0:
            return []
        dates = sorted(county_data['date'].unique().tolist())
        return [d.strftime('%Y-%m-%d') for d in dates]
    
    def get_county_ranges(self, county):
        county_data = self.df[self.df['county'] == county]
        if len(county_data) == 0:
            return self.get_feature_ranges()
        
        ranges = {}
        for feat in SIMULATABLE_FEATURES:
            if feat in county_data.columns:
                s = county_data[feat].dropna()
                if len(s) > 0:
                    ranges[feat] = {
                        "min": float(s.min()),
                        "max": float(s.max()),
                        "mean": float(s.mean()),
                        "p25": float(s.quantile(0.25)),
                        "p75": float(s.quantile(0.75)),
                    }
        return ranges
    
    def get_baseline(self, county, date_str):
        from datetime import datetime
        date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        county_data = self.df[(self.df['county'] == county) & (self.df['date'].dt.date == date_obj)]
        if len(county_data) == 0:
            return None
        
        row = county_data.iloc[0]
        return {
            "mortgage_rate": float(row['mortgage_rate']) if 'mortgage_rate' in row else None,
            "inflation_yoy": float(row['inflation_yoy']) if 'inflation_yoy' in row else None,
            "median_income": float(row['median_income']) if 'median_income' in row else None,
            "housing_growth_pct": float(row['housing_growth_pct']) if 'housing_growth_pct' in row else None,
            "population_growth_pct": float(row['population_growth_pct']) if 'population_growth_pct' in row else None,
            "median_age": float(row['median_age']) if 'median_age' in row else None,
            "share_25_44": float(row['share_25_44']) if 'share_25_44' in row else None,
            "share_65_plus": float(row['share_65_plus']) if 'share_65_plus' in row else None,
        }
    
    def predict(self, county, date_str, **changes):
        try:
            return self.simulator.simulate(county, date_str, changes)
        except Exception as e:
            return {"error": str(e)}


_predictor = None

def get_predictor():
    global _predictor
    if _predictor is None:
        _predictor = HousePricePredictor()
    return _predictor
