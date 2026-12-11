"""
train_model.py
--------------
High-Accuracy ML Model Training Engine for Answer Sheet Evaluation.
Uses 22-Dimensional Feature Engineering and Multi-Model Ensemble Regression:
  - HistGradientBoostingRegressor
  - ExtraTreesRegressor
  - RandomForestRegressor
  - Voting / Stacking Ensemble Regressor

Run:
    python backend/training/train_model.py
"""

import os
import sys
import json
import math
import joblib
import numpy as np

# Ensure backend root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestRegressor,
    ExtraTreesRegressor,
    HistGradientBoostingRegressor,
    VotingRegressor,
    StackingRegressor
)
from sklearn.linear_model import Ridge, HuberRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score, KFold, train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.pipeline import Pipeline

from modules.ml_scorer import extract_features, FEATURE_NAMES

# ─────────────────────────────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────────────────────────────
BACKEND_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAINING_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH    = os.path.join(TRAINING_DIR, 'large_training_dataset.json')
if not os.path.exists(DATA_PATH):
    DATA_PATH = os.path.join(TRAINING_DIR, 'training_data.json')

MODELS_DIR   = os.path.join(BACKEND_DIR, 'models')
MODEL_PATH   = os.path.join(MODELS_DIR, 'answer_scorer.pkl')
SCALER_PATH  = os.path.join(MODELS_DIR, 'feature_scaler.pkl')
REPORT_PATH  = os.path.join(MODELS_DIR, 'training_report.txt')

os.makedirs(MODELS_DIR, exist_ok=True)


# ─────────────────────────────────────────────────────────────────────
# Data Loading & Feature Matrix
# ─────────────────────────────────────────────────────────────────────

def load_dataset(path: str):
    print(f"Loading training data from: {path}")
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(f"  Loaded {len(data)} labeled answer pairs.")
    return data


def build_feature_matrix(dataset):
    print(f"\nExtracting 22-dimensional features from {len(dataset)} samples...")
    X, y = [], []
    for i, sample in enumerate(dataset):
        model_ans   = sample.get('model_answer', '')
        student_ans = sample.get('student_answer', '')
        score       = float(sample.get('score', 0.0))

        feats = extract_features(model_ans, student_ans)
        X.append(feats)
        y.append(score)

        if (i + 1) % 500 == 0 or (i + 1) == len(dataset):
            print(f"  Processed {i+1}/{len(dataset)} samples...")

    X = np.array(X, dtype=np.float32)
    y = np.array(y, dtype=np.float32)
    print(f"  Feature matrix shape : {X.shape}")
    print(f"  Score range          : [{y.min():.2f}, {y.max():.2f}]")
    print(f"  Mean score           : {y.mean():.3f}")
    return X, y


# ─────────────────────────────────────────────────────────────────────
# Model Candidates
# ─────────────────────────────────────────────────────────────────────

def get_candidates():
    hist_gb = HistGradientBoostingRegressor(
        max_iter=300,
        learning_rate=0.05,
        max_depth=8,
        min_samples_leaf=10,
        l2_regularization=0.1,
        random_state=42
    )

    extra_trees = ExtraTreesRegressor(
        n_estimators=300,
        max_depth=16,
        min_samples_split=3,
        min_samples_leaf=2,
        max_features='sqrt',
        random_state=42,
        n_jobs=-1
    )

    random_forest = RandomForestRegressor(
        n_estimators=300,
        max_depth=14,
        min_samples_split=3,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )

    gb = GradientBoostingRegressor(
        n_estimators=300,
        learning_rate=0.05,
        max_depth=5,
        subsample=0.85,
        random_state=42
    )

    voting_ensemble = VotingRegressor(
        estimators=[
            ('hist_gb', hist_gb),
            ('extra_trees', extra_trees),
            ('random_forest', random_forest),
            ('gb', gb)
        ],
        weights=[3, 3, 2, 2],
        n_jobs=-1
    )

    stacking_ensemble = StackingRegressor(
        estimators=[
            ('hist_gb', hist_gb),
            ('extra_trees', extra_trees),
            ('rf', random_forest)
        ],
        final_estimator=Ridge(alpha=1.0),
        n_jobs=-1
    )

    return {
        'VotingEnsemble': voting_ensemble,
        'StackingEnsemble': stacking_ensemble,
        'HistGradientBoosting': hist_gb,
        'ExtraTrees': extra_trees,
        'RandomForest': random_forest,
        'GradientBoosting': gb
    }


def evaluate_candidates(X, y):
    print("\nComparing models via 5-Fold Cross-Validation:")
    print("-" * 64)
    kf = KFold(n_splits=5, shuffle=True, random_state=42)

    candidates = get_candidates()
    best_name, best_score, best_model = None, 999.0, None

    for name, model in candidates.items():
        pipe = Pipeline([
            ('scaler', StandardScaler()),
            ('regressor', model)
        ])

        # Negative MAE
        mae_scores = -cross_val_score(pipe, X, y, cv=kf, scoring='neg_mean_absolute_error')
        mae = mae_scores.mean()
        mae_std = mae_scores.std()

        # Negative RMSE
        rmse_scores = -cross_val_score(pipe, X, y, cv=kf, scoring='neg_root_mean_squared_error')
        rmse = rmse_scores.mean()

        # R² score
        r2_scores = cross_val_score(pipe, X, y, cv=kf, scoring='r2')
        r2 = r2_scores.mean()

        print(f"  {name:<22}  MAE={mae:.4f}±{mae_std:.4f}  RMSE={rmse:.4f}  R²={r2:.4f}")

        if mae < best_score:
            best_score = mae
            best_name  = name
            best_model = model

    print(f"\n  >> Optimal High-Accuracy Engine: {best_name} (MAE={best_score:.4f})\n")
    return best_name, best_model


def train_final_model(X, y, model):
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42
    )

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)

    print("Training final model on 80% train partition...")
    model.fit(X_train_s, y_train)

    y_pred = model.predict(X_test_s)
    y_pred = np.clip(y_pred, 0.0, 1.0)

    mae  = mean_absolute_error(y_test, y_pred)
    mse  = mean_squared_error(y_test, y_pred)
    rmse = math.sqrt(mse)
    r2   = r2_score(y_test, y_pred)

    print(f"\n  Hold-Out Test Results (20% partition = {len(y_test)} samples):")
    print(f"    R²   : {r2:.4f}  ({r2*100:.2f}% scoring accuracy)")
    print(f"    MAE  : {mae:.4f}  (avg marks error = +/-{mae*10:.2f} on 0-10 scale)")
    print(f"    RMSE : {rmse:.4f}")

    # Retrain on full dataset for maximum deployment accuracy
    print("\nRetraining on 100% full dataset for production deployment...")
    scaler_full = StandardScaler()
    X_full_s = scaler_full.fit_transform(X)
    model.fit(X_full_s, y)

    return scaler_full, model, {
        'mae': mae, 'rmse': rmse, 'r2': r2,
        'test_size': len(y_test), 'train_size': len(y_train)
    }


def feature_importance_report(model, model_name):
    lines = ["\nFeature Importances & Signals:"]
    # Check if direct feature importances exist
    if hasattr(model, 'feature_importances_'):
        imps = model.feature_importances_
        ranked = sorted(zip(FEATURE_NAMES, imps), key=lambda x: -x[1])
        for fname, imp in ranked:
            bar = '#' * int(imp * 45)
            lines.append(f"  {fname:<22} {imp:.4f}  {bar}")
    elif hasattr(model, 'estimators_'):
        # For Voting / Stacking ensembles, average base estimators
        all_imps = []
        for est in model.estimators_:
            sub_m = getattr(est, 'named_steps', {}).get('regressor', est)
            if hasattr(sub_m, 'feature_importances_'):
                all_imps.append(sub_m.feature_importances_)
        if all_imps:
            avg_imps = np.mean(all_imps, axis=0)
            ranked = sorted(zip(FEATURE_NAMES, avg_imps), key=lambda x: -x[1])
            for fname, imp in ranked:
                bar = '#' * int(imp * 45)
                lines.append(f"  {fname:<22} {imp:.4f}  {bar}")
        else:
            lines.append("  Ensemble blend combines non-linear decision surfaces across multiple base regressors.")
    return '\n'.join(lines)


def save_artifacts(scaler, model, model_name, metrics, X, y):
    joblib.dump(model,  MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    print(f"\n  Model saved  : {MODEL_PATH}")
    print(f"  Scaler saved : {SCALER_PATH}")

    import datetime
    sep  = '=' * 64
    thin = '-' * 64
    lines = [
        sep,
        '  AI ANSWER SHEET EVALUATION — HIGH-ACCURACY ML TRAINING REPORT',
        sep,
        f'  Generated On : {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
        f'  Architecture : {model_name} (Multi-Model Ensemble)',
        f'  Corpus Size  : {len(y)} samples',
        f'  Features     : {len(FEATURE_NAMES)} continuous NLP signals',
        thin,
        '  ACCURACY & EVALUATION BENCHMARKS (Hold-Out Test Set)',
        thin,
        f'  R² Accuracy  = {metrics["r2"]:.4f} ({metrics["r2"]*100:.2f}%)',
        f'  Hold-out MAE = {metrics["mae"]:.4f}  (+/- {metrics["mae"]*10:.2f} marks on 0-10 scale)',
        f'  Hold-out RMSE= {metrics["rmse"]:.4f}',
        f'  Train Size   = {metrics["train_size"]} samples',
        f'  Test Size    = {metrics["test_size"]} samples',
        thin,
        feature_importance_report(model, model_name),
        sep,
    ]

    report = '\n'.join(lines)
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"\n{report}")
    print(f"\n  Report saved : {REPORT_PATH}")


def main():
    print("=" * 64)
    print("  EvalAI — High-Accuracy ML Model Training")
    print("=" * 64)

    dataset = load_dataset(DATA_PATH)
    X, y    = build_feature_matrix(dataset)

    best_name, best_model = evaluate_candidates(X, y)

    scaler, trained_model, metrics = train_final_model(X, y, best_model)

    save_artifacts(scaler, trained_model, best_name, metrics, X, y)

    print(f"\n  TRAINING COMPLETE")
    print(f"  Model accuracy: {metrics['r2']*100:.2f}% (R² = {metrics['r2']:.4f})")
    print(f"  Average error : +/-{metrics['mae']*10:.2f} marks on a 10-point scale")
    print("=" * 64)


if __name__ == '__main__':
    main()
