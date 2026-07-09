"""
FitSphere AI - Machine Learning Weight Prediction Model
=========================================================
Trains a Linear Regression model to predict future weight based on:
- Current weight
- Age
- Height
- Daily calorie intake/deficit
- Fitness goal
- Activity level

Predicts weight after 30, 90, and 300 days.

Run this script once to generate model files:
    python train_model.py

Outputs:
    weight_model_30.pkl
    weight_model_90.pkl
    weight_model_300.pkl
    scaler.pkl
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import pickle
import os

GOAL_MAP = {"Weight Loss": -1, "Maintenance": 0, "Weight Gain": 1, "Muscle Building": 1}
ACTIVITY_MAP = {"Sedentary": 0, "Light": 1, "Moderate": 2, "Active": 3, "Very Active": 4}


def generate_synthetic_dataset(n_samples=4000, seed=42):
    """
    Generates a realistic synthetic training dataset simulating how
    weight changes over 30/90/300 days based on goal, activity, age, and
    starting weight. Approximate energy-balance based simulation with
    added natural variance so the model learns realistic, non-linear-looking
    but statistically sound relationships via linear regression on
    engineered features.
    """
    rng = np.random.default_rng(seed)

    rows = []
    for _ in range(n_samples):
        age = rng.integers(16, 65)
        height_cm = rng.normal(165, 10)
        height_cm = np.clip(height_cm, 140, 200)
        base_weight = rng.normal(75, 15)
        base_weight = np.clip(base_weight, 40, 150)
        goal_label = rng.choice(list(GOAL_MAP.keys()))
        goal = GOAL_MAP[goal_label]
        activity_label = rng.choice(list(ACTIVITY_MAP.keys()))
        activity = ACTIVITY_MAP[activity_label]

        # Approximate weekly rate of change in kg based on goal & activity & adherence noise
        adherence = rng.normal(0.8, 0.2)
        adherence = np.clip(adherence, 0.2, 1.2)

        if goal == -1:  # weight loss
            weekly_rate = -0.4 * adherence * (1 + activity * 0.08)
        elif goal == 1:  # gain / muscle build
            weekly_rate = 0.25 * adherence * (1 + activity * 0.05)
        else:  # maintenance
            weekly_rate = rng.normal(0, 0.05)

        noise = rng.normal(0, 0.05)
        weekly_rate += noise

        weight_30 = base_weight + weekly_rate * (30 / 7)
        weight_90 = base_weight + weekly_rate * (90 / 7) * 0.9  # plateau effect
        weight_300 = base_weight + weekly_rate * (300 / 7) * 0.65  # stronger plateau long term

        # Floor to prevent unrealistic results
        weight_30 = max(weight_30, base_weight * 0.85)
        weight_90 = max(weight_90, base_weight * 0.7)
        weight_300 = max(weight_300, base_weight * 0.55)

        rows.append({
            "age": age,
            "height_cm": height_cm,
            "base_weight": base_weight,
            "goal": goal,
            "activity": activity,
            "weight_30": weight_30,
            "weight_90": weight_90,
            "weight_300": weight_300,
        })

    return pd.DataFrame(rows)


def train_and_save():
    df = generate_synthetic_dataset()
    features = ["age", "height_cm", "base_weight", "goal", "activity"]
    X = df[features].values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    targets = {
        30: df["weight_30"].values,
        90: df["weight_90"].values,
        300: df["weight_300"].values,
    }

    models = {}
    for horizon, y in targets.items():
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42
        )
        model = LinearRegression()
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        mae = mean_absolute_error(y_test, preds)
        r2 = r2_score(y_test, preds)
        print(f"[{horizon}-day model] MAE: {mae:.3f} kg | R^2: {r2:.3f}")
        models[horizon] = model

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "scaler.pkl"), "wb") as f:
        pickle.dump(scaler, f)
    for horizon, model in models.items():
        with open(os.path.join(out_dir, f"weight_model_{horizon}.pkl"), "wb") as f:
            pickle.dump(model, f)

    print("\nModels trained and saved successfully to ml_model/ directory.")


def load_models(base_dir=None):
    """Utility used by the Flask app to load trained models + scaler."""
    base_dir = base_dir or os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base_dir, "scaler.pkl"), "rb") as f:
        scaler = pickle.load(f)
    models = {}
    for horizon in (30, 90, 300):
        with open(os.path.join(base_dir, f"weight_model_{horizon}.pkl"), "rb") as f:
            models[horizon] = pickle.load(f)
    return scaler, models


def predict_weight(age, height_cm, base_weight, goal_label, activity_label, base_dir=None):
    """Returns dict with predicted weight at 30/90/300 days."""
    scaler, models = load_models(base_dir)
    goal = GOAL_MAP.get(goal_label, 0)
    activity = ACTIVITY_MAP.get(activity_label, 2)
    X = np.array([[age, height_cm, base_weight, goal, activity]])
    X_scaled = scaler.transform(X)
    return {
        "predicted_30day": round(float(models[30].predict(X_scaled)[0]), 1),
        "predicted_90day": round(float(models[90].predict(X_scaled)[0]), 1),
        "predicted_300day": round(float(models[300].predict(X_scaled)[0]), 1),
    }


if __name__ == "__main__":
    train_and_save()
