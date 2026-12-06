"""Demand forecasting: how many portions of each dish to prepare tomorrow.

Uses SAMPLE data (generated below), because a new restaurant has no sales history yet.
Model: RandomForest on simple, explainable features (weekday, last day, same day last week,
7-day average). Baseline to beat: "same as the same weekday last week".
"""
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

import db

CSV_FILE = Path(__file__).parent / "sales_history.csv"
FEATURES = ["item_id", "dow", "is_weekend", "lag_1", "lag_7", "roll_7"]

# typical daily portions per dish (our made-up "popularity"), by menu name
BASE_DEMAND = {
    "Veg Biryani": 28, "Chicken Biryani": 40, "Paneer Butter Masala": 22, "Butter Chicken": 26,
    "Masala Dosa": 30, "Idli (3 pcs)": 24, "Plain Naan": 35, "Butter Naan": 32,
    "Veg Fried Rice": 18, "Chicken 65": 24, "Gobi Manchurian": 16, "Mango Lassi": 20,
    "Masala Chai": 45, "Cold Coffee": 18, "Gulab Jamun (2 pcs)": 14, "Ice Cream Scoop": 12,
}
# how much each category changes on weekends (Sat/Sun)
WEEKEND_BOOST = {"Main": 1.45, "Starter": 1.35, "Chinese": 1.3, "Bread": 1.3,
                 "Dessert": 1.4, "Drink": 1.1, "Tiffin": 0.85}


def generate_sample_data(days=90, seed=42):
    """Make `days` of fake daily sales per dish, ending today, and save to CSV."""
    rng = np.random.default_rng(seed)
    menu = db.get_menu()
    end = date.today()
    rows = []
    for offset in range(days):
        d = end - timedelta(days=days - 1 - offset)
        weekend = d.weekday() >= 5
        trend = 1 + 0.002 * offset                      # slow growth
        spike = 1.5 if rng.random() < 0.04 else 1.0     # rare busy day (festival, rain...)
        for m in menu:
            base = BASE_DEMAND.get(m["name"], 20)
            boost = WEEKEND_BOOST.get(m["category"], 1.0) if weekend else 1.0
            qty = rng.poisson(base * boost * trend * spike)
            rows.append((d.isoformat(), m["id"], m["name"], int(qty)))
    df = pd.DataFrame(rows, columns=["date", "item_id", "item_name", "qty"])
    df.to_csv(CSV_FILE, index=False)
    return df


def load_data():
    if not CSV_FILE.exists():
        return generate_sample_data()
    return pd.read_csv(CSV_FILE, parse_dates=["date"])


def _features(df):
    """Add lag/rolling features per dish. Rows must be sorted by item then date."""
    df = df.sort_values(["item_id", "date"]).copy()
    df["date"] = pd.to_datetime(df["date"])
    g = df.groupby("item_id")["qty"]
    df["lag_1"] = g.shift(1)
    df["lag_7"] = g.shift(7)
    df["roll_7"] = g.transform(lambda s: s.shift(1).rolling(7).mean())
    df["dow"] = df["date"].dt.dayofweek
    df["is_weekend"] = (df["dow"] >= 5).astype(int)
    return df


def _model():
    return RandomForestRegressor(n_estimators=200, min_samples_leaf=2, random_state=0, n_jobs=-1)


def evaluate(df, test_days=14):
    """Train on older days, predict the last `test_days` one day at a time.
    Returns (results table, metrics dict)."""
    df = _features(df).dropna(subset=FEATURES)
    cutoff = df["date"].max() - pd.Timedelta(days=test_days - 1)
    train, test = df[df["date"] < cutoff], df[df["date"] >= cutoff].copy()
    model = _model().fit(train[FEATURES], train["qty"])
    test["predicted"] = model.predict(test[FEATURES]).round(1)
    test["baseline"] = test["lag_7"]
    mae_model = float((test["predicted"] - test["qty"]).abs().mean())
    mae_base = float((test["baseline"] - test["qty"]).abs().mean())
    metrics = {
        "mae_model": round(mae_model, 2),
        "mae_baseline": round(mae_base, 2),
        "improvement_pct": round(100 * (mae_base - mae_model) / mae_base, 1),
        "avg_daily_qty": round(float(test["qty"].mean()), 1),
        "test_days": test_days,
    }
    return test[["date", "item_id", "item_name", "qty", "predicted", "baseline"]], metrics


def forecast_next_day(df, buffer_pct=10):
    """Train on all history and predict the day after the last date."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    next_day = df["date"].max() + pd.Timedelta(days=1)
    names = df.drop_duplicates("item_id").set_index("item_id")["item_name"]
    future = pd.DataFrame({"date": next_day, "item_id": names.index,
                           "item_name": names.values, "qty": np.nan})
    full = _features(pd.concat([df, future], ignore_index=True))
    train = full[full["qty"].notna()].dropna(subset=FEATURES)
    model = _model().fit(train[FEATURES], train["qty"])
    tomorrow = full[full["date"] == next_day].copy()
    tomorrow["predicted"] = model.predict(tomorrow[FEATURES])
    tomorrow["prepare"] = np.ceil(tomorrow["predicted"] * (1 + buffer_pct / 100)).astype(int)
    tomorrow["predicted"] = tomorrow["predicted"].round(1)
    out = tomorrow[["item_name", "predicted", "prepare", "lag_7"]].rename(
        columns={"item_name": "Dish", "predicted": "Predicted", "prepare": "Prepare",
                 "lag_7": "Same day last week"})
    return next_day, out.sort_values("Prepare", ascending=False).reset_index(drop=True)


if __name__ == "__main__":
    db.init_db()
    data = generate_sample_data()
    print(f"Generated {len(data)} rows, {data['date'].nunique()} days.")
    _, m = evaluate(data)
    print("Backtest:", m)
    day, table = forecast_next_day(data)
    print("Forecast for", day.date())
    print(table.head(6).to_string(index=False))