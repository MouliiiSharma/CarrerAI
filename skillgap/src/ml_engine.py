# skillgap/src/ml_engine.py
"""
Machine Learning Compatibility Engine — CareerAI
--------------------------------------------------
Uses XGBoost for candidate-job compatibility classification
and SHAP (SHapley Additive exPlanations) for Explainable AI (XAI).

Features evaluated:
    - required_match_pct:       0.0 to 1.0 (coverage of core industry skills)
    - preferred_match_pct:      0.0 to 1.0 (coverage of secondary skills)
    - experience_years:         Candidate years of experience
    - total_candidate_skills:   Total number of skills found in resume
    - missing_required_count:   Number of missing mandatory skills
    - missing_preferred_count:  Number of missing preferred skills
    - projects_count:           Number of projects detected
    - keyword_density:          ATS technical keyword density (%)

Explainability:
    Computes exact SHAP values to explain WHICH specific factors
    boosted or penalized the candidate's compatibility rating.
"""

import os
from pathlib import Path
from typing import Dict, Any, List
import numpy as np
import pandas as pd
import xgboost as xgb
import shap

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR.parent / "data"
MODEL_PATH = DATA_DIR / "xgboost_fit_model.json"

FEATURE_NAMES = [
    "required_match_pct",
    "preferred_match_pct",
    "experience_years",
    "total_candidate_skills",
    "missing_required_count",
    "missing_preferred_count",
    "projects_count",
    "keyword_density",
]

FEATURE_LABELS = {
    "required_match_pct": "Core Required Skills Coverage",
    "preferred_match_pct": "Preferred Skills Coverage",
    "experience_years": "Relevant Work Experience",
    "total_candidate_skills": "Skill Breadth (Total Skills)",
    "missing_required_count": "Missing Mandatory Skills Penalty",
    "missing_preferred_count": "Missing Secondary Skills Penalty",
    "projects_count": "Hands-on Project Portfolio",
    "keyword_density": "Technical Term Density",
}

_MODEL = None
_EXPLAINER = None


def _generate_training_dataset(num_samples: int = 1200) -> pd.DataFrame:
    """
    Generates realistic candidate-role training pairs grounded on industry criteria:
    High required coverage + reasonable experience leads to high compatibility.
    """
    np.random.seed(42)

    req_match = np.random.beta(a=3.5, b=2.5, size=num_samples)  # skewed towards 0.5-0.9
    pref_match = np.random.beta(a=2.0, b=3.0, size=num_samples)
    exp_years = np.random.exponential(scale=1.8, size=num_samples).round(1)
    exp_years = np.clip(exp_years, 0.0, 10.0)

    tot_skills = np.random.randint(2, 20, size=num_samples)
    missing_req = np.random.randint(0, 8, size=num_samples)
    missing_pref = np.random.randint(0, 8, size=num_samples)
    proj_count = np.random.randint(0, 6, size=num_samples)
    kw_density = np.random.uniform(0.5, 6.0, size=num_samples).round(2)

    # Ground truth scoring rule with minor noise
    score = (
        req_match * 0.45
        + pref_match * 0.20
        + np.clip(exp_years / 5.0, 0, 1.0) * 0.15
        + np.clip(proj_count / 3.0, 0, 1.0) * 0.10
        + np.clip(kw_density / 4.0, 0, 1.0) * 0.10
        - (missing_req * 0.04)
    )
    score += np.random.normal(0, 0.03, size=num_samples)
    labels = (score >= 0.55).astype(int)

    df = pd.DataFrame(
        {
            "required_match_pct": req_match,
            "preferred_match_pct": pref_match,
            "experience_years": exp_years,
            "total_candidate_skills": tot_skills,
            "missing_required_count": missing_req,
            "missing_preferred_count": missing_pref,
            "projects_count": proj_count,
            "keyword_density": kw_density,
            "is_fit": labels,
        }
    )
    return df


def get_or_train_model() -> tuple[xgb.XGBClassifier, shap.TreeExplainer]:
    """Load or train the XGBoost model and prepare SHAP TreeExplainer."""
    global _MODEL, _EXPLAINER
    if _MODEL is not None and _EXPLAINER is not None:
        return _MODEL, _EXPLAINER

    model = xgb.XGBClassifier(
        n_estimators=100,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        objective="binary:logistic",
        eval_metric="logloss",
        random_state=42,
    )

    if MODEL_PATH.exists():
        try:
            model.load_model(str(MODEL_PATH))
            print(f"[XGBoost] Loaded existing model from {MODEL_PATH}")
        except Exception as e:
            print(f"[XGBoost] Failed loading {MODEL_PATH}: {e}. Retraining...")
            df = _generate_training_dataset()
            X = df[FEATURE_NAMES]
            y = df["is_fit"]
            model.fit(X, y)
            model.save_model(str(MODEL_PATH))
    else:
        print("[XGBoost] Training initial candidate-compatibility model...")
        df = _generate_training_dataset()
        X = df[FEATURE_NAMES]
        y = df["is_fit"]
        model.fit(X, y)
        model.save_model(str(MODEL_PATH))
        print(f"[XGBoost] Model saved to {MODEL_PATH}")

    explainer = shap.TreeExplainer(model)
    _MODEL = model
    _EXPLAINER = explainer
    return _MODEL, _EXPLAINER


def predict_compatibility_and_explain(features: Dict[str, Any]) -> Dict[str, Any]:
    """
    Takes candidate features, computes XGBoost fit prediction,
    and calculates exact SHAP feature attributions.

    Returns:
        {
            "ml_fit_probability": float (0-100),
            "ml_recommendation": "Yes" | "No",
            "base_value": float,
            "positive_factors": [{"factor": str, "impact": float, "value": any}],
            "negative_factors": [{"factor": str, "impact": float, "value": any}],
            "feature_contributions": dict
        }
    """
    model, explainer = get_or_train_model()

    # Build input vector in precise feature order
    row = {col: [float(features.get(col, 0.0))] for col in FEATURE_NAMES}
    X_input = pd.DataFrame(row)

    # Predict probabilities: [prob_unfit, prob_fit]
    probs = model.predict_proba(X_input)[0]
    fit_prob = float(probs[1]) * 100.0
    recommendation = "Yes" if fit_prob >= 60.0 else "No"

    # Compute SHAP values
    shap_values = explainer(X_input)
    # shap_values.values shape is (1, n_features) or (1, n_features, 2)
    values = shap_values.values[0]
    if values.ndim > 1:
        values = values[:, 1]  # positive class attribution

    base_val = float(shap_values.base_values[0]) if hasattr(shap_values, "base_values") else 0.5
    if isinstance(base_val, (np.ndarray, list)):
        base_val = float(base_val[1]) if len(base_val) > 1 else float(base_val[0])

    positive_factors = []
    negative_factors = []
    contributions = {}

    for i, col in enumerate(FEATURE_NAMES):
        val = float(values[i])
        actual_val = float(X_input.iloc[0][col])
        label = FEATURE_LABELS.get(col, col)
        impact_pct = round(val * 100.0, 1)

        contributions[col] = {
            "label": label,
            "impact": impact_pct,
            "value": actual_val,
        }

        entry = {
            "feature": col,
            "label": label,
            "impact_pct": impact_pct,
            "actual_value": actual_val,
        }

        if val > 0.01:
            positive_factors.append(entry)
        elif val < -0.01:
            negative_factors.append(entry)

    # Sort factors by absolute impact descending
    positive_factors.sort(key=lambda x: x["impact_pct"], reverse=True)
    negative_factors.sort(key=lambda x: x["impact_pct"])  # most negative first

    return {
        "ml_fit_probability": round(fit_prob, 1),
        "ml_recommendation": recommendation,
        "base_value": round(base_val * 100.0, 1),
        "positive_factors": positive_factors[:4],
        "negative_factors": negative_factors[:4],
        "feature_contributions": contributions,
    }


if __name__ == "__main__":
    # Test run
    test_features = {
        "required_match_pct": 0.80,
        "preferred_match_pct": 0.50,
        "experience_years": 2.0,
        "total_candidate_skills": 10,
        "missing_required_count": 1,
        "missing_preferred_count": 2,
        "projects_count": 3,
        "keyword_density": 3.2,
    }
    result = predict_compatibility_and_explain(test_features)
    print("XGBoost Fit Probability:", result["ml_fit_probability"], "%")
    print("Recommendation:", result["ml_recommendation"])
    print("\nPositive SHAP Factors:")
    for f in result["positive_factors"]:
        print(f"  + {f['label']}: +{f['impact_pct']}% (value: {f['actual_value']})")
    print("\nNegative SHAP Factors:")
    for f in result["negative_factors"]:
        print(f"  - {f['label']}: {f['impact_pct']}% (value: {f['actual_value']})")
