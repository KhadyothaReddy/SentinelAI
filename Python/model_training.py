"""
SentinelAI: Machine Learning Model Training
=============================================
Author: Khadyothamani Atla
Organization: FirstEdge Financial Services - Analytics Team
Description: Trains the XGBoost fraud detection model.
             Includes class imbalance handling, hyperparameter tuning,
             comprehensive evaluation, and SHAP explainability.

Why XGBoost?
- Industry standard for tabular fraud data (used at JPMorgan, Capital One, PayPal)
- Handles class imbalance well with scale_pos_weight parameter
- Built-in feature importance + SHAP compatibility for explainability
- Fast inference: can score thousands of transactions per second
- Robust to outliers and missing values
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for server environments
import seaborn as sns
import warnings
import logging
import os
import json
import pickle
from datetime import datetime

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    classification_report, confusion_matrix, roc_auc_score,
    precision_recall_curve, roc_curve, average_precision_score
)
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

try:
    import xgboost as xgb
    XGB_AVAILABLE = True
except ImportError:
    XGB_AVAILABLE = False
    print("XGBoost not installed. Using RandomForest as fallback.")

warnings.filterwarnings('ignore')
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')
log = logging.getLogger(__name__)

DATA_PATH   = 'Python/output/feature_matrix.csv'
OUTPUT_DIR  = 'Python/output/'
MODEL_DIR   = 'Python/output/models/'
PLOT_DIR    = 'Python/output/plots/'
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(PLOT_DIR,  exist_ok=True)

MODEL_FEATURES = [
    'txn_count_1hr', 'txn_count_6hr', 'txn_count_24hr', 'txn_count_7d',
    'amount_sum_24hr', 'log_transaction_amount', 'amount_to_avg_ratio',
    'is_high_amount_vs_avg', 'hour_of_day', 'is_weekend', 'time_risk_band',
    'is_late_night', 'channel_risk_score', 'is_high_risk_merchant',
    'is_international_int', 'fraud_rate_12m', 'credit_score_norm',
    'kyc_risk_score', 'is_new_account', 'is_reported_stolen_int',
    'has_pin_failures', 'is_high_value_int', 'online_no_device', 'card_type_risk',
]
TARGET = 'is_fraud'


# ─────────────────────────────────────────────
# STEP 1: LOAD & PREPARE
# ─────────────────────────────────────────────
def load_feature_matrix():
    log.info("Loading feature matrix...")
    df = pd.read_csv(DATA_PATH)
    X = df[MODEL_FEATURES].fillna(0)
    y = df[TARGET].astype(int)
    log.info("Feature matrix: %d rows, %d features | Fraud: %.2f%%",
             len(X), len(MODEL_FEATURES), y.mean()*100)
    return X, y


# ─────────────────────────────────────────────
# STEP 2: TRAIN/TEST SPLIT
#
# Why stratified split?
# With only ~3% fraud, a random split might put all fraud cases
# in the training set by chance. Stratified ensures the fraud
# percentage is the same in both train and test sets.
# ─────────────────────────────────────────────
def split_data(X, y, test_size=0.2, random_state=42):
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=test_size,
        stratify=y,        # Preserve fraud ratio in both splits
        random_state=random_state
    )
    log.info("Train: %d rows (%.2f%% fraud) | Test: %d rows (%.2f%% fraud)",
             len(X_train), y_train.mean()*100, len(X_test), y_test.mean()*100)
    return X_train, X_test, y_train, y_test


# ─────────────────────────────────────────────
# STEP 3: HANDLE CLASS IMBALANCE
#
# The dataset has ~3% fraud and ~97% legitimate transactions.
# This is a severe imbalance — if we train without correction,
# the model will just predict "not fraud" for everything and
# achieve 97% accuracy while being completely useless.
#
# Solution: scale_pos_weight in XGBoost tells the model to
# "treat each fraud case as if it were N times more important."
# We set N = (legit count) / (fraud count).
# ─────────────────────────────────────────────
def compute_scale_pos_weight(y_train):
    n_neg = (y_train == 0).sum()
    n_pos = (y_train == 1).sum()
    scale_weight = n_neg / n_pos
    log.info("Class imbalance: %d legit vs %d fraud | scale_pos_weight = %.1f",
             n_neg, n_pos, scale_weight)
    return scale_weight


# ─────────────────────────────────────────────
# STEP 4: TRAIN XGBOOST MODEL
#
# Why these hyperparameters?
# - n_estimators=500: More trees = better learning up to a point
# - max_depth=6: Moderate depth prevents overfitting while allowing complex patterns
# - learning_rate=0.05: Small steps = more careful learning, less overfitting
# - subsample=0.8: Use 80% of data per tree (regularization)
# - colsample_bytree=0.8: Use 80% of features per tree (regularization)
# - eval_metric='aucpr': Use AUC-PR because our dataset is imbalanced
# ─────────────────────────────────────────────
def train_xgboost(X_train, y_train, scale_pos_weight):
    log.info("Training XGBoost model...")

    if XGB_AVAILABLE:
        model = xgb.XGBClassifier(
            n_estimators=500,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=scale_pos_weight,  # Handles class imbalance
            eval_metric='aucpr',                 # Area under Precision-Recall curve
            use_label_encoder=False,
            random_state=42,
            n_jobs=-1                            # Use all CPU cores
        )
    else:
        # Fallback to RandomForest
        model = RandomForestClassifier(
            n_estimators=200,
            max_depth=8,
            class_weight='balanced',  # RandomForest's equivalent of scale_pos_weight
            random_state=42,
            n_jobs=-1
        )

    model.fit(X_train, y_train)
    log.info("Model training complete.")
    return model


# ─────────────────────────────────────────────
# STEP 5: EVALUATE MODEL
#
# We evaluate on the held-out test set.
# Key metrics for fraud detection:
# - Precision: Of everything we flagged, how much was actually fraud?
# - Recall: Of all actual fraud, how much did we catch?
# - F1: Harmonic mean of precision and recall
# - AUC-ROC: Overall discriminating power (0.5 = random, 1.0 = perfect)
# - AUC-PR: Better metric for imbalanced classes than AUC-ROC
# ─────────────────────────────────────────────
def evaluate_model(model, X_test, y_test, threshold=0.5):
    log.info("Evaluating model on test set...")

    # Get probability scores (not just 0/1 predictions)
    # We use probabilities so we can tune the threshold
    y_proba = model.predict_proba(X_test)[:, 1]

    # Apply threshold to get binary predictions
    y_pred = (y_proba >= threshold).astype(int)

    # Confusion matrix breakdown
    cm = confusion_matrix(y_test, y_pred)
    tn, fp, fn, tp = cm.ravel()

    # Calculate core metrics
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    fpr       = fp / (fp + tn) if (fp + tn) > 0 else 0  # False Positive Rate
    auc_roc   = roc_auc_score(y_test, y_proba)
    auc_pr    = average_precision_score(y_test, y_proba)

    metrics = {
        'threshold': threshold,
        'true_positive': int(tp),
        'false_positive': int(fp),
        'true_negative': int(tn),
        'false_negative': int(fn),
        'precision': round(precision, 4),
        'recall': round(recall, 4),
        'f1_score': round(f1, 4),
        'false_positive_rate': round(fpr, 4),
        'auc_roc': round(auc_roc, 4),
        'auc_pr': round(auc_pr, 4),
    }

    print(f"\n{'='*60}")
    print(f"  MODEL EVALUATION RESULTS")
    print(f"{'='*60}")
    print(f"  Threshold:            {threshold}")
    print(f"  True Positives:       {tp:,}  (Fraud caught correctly)")
    print(f"  False Positives:      {fp:,}  (Legit txns flagged as fraud)")
    print(f"  False Negatives:      {fn:,}  (Fraud missed)")
    print(f"  True Negatives:       {tn:,}  (Legit txns correctly passed)")
    print(f"\n  Precision:            {precision:.4f}  (Target: ≥0.85)")
    print(f"  Recall:               {recall:.4f}  (Target: ≥0.78)")
    print(f"  F1 Score:             {f1:.4f}  (Target: ≥0.81)")
    print(f"  False Positive Rate:  {fpr:.4f}  (Target: ≤0.55)")
    print(f"  AUC-ROC:              {auc_roc:.4f}")
    print(f"  AUC-PR:               {auc_pr:.4f}")

    # Business translation
    print(f"\n  Business Impact Estimate (annualized):")
    fraud_caught_pct = tp / (tp + fn) * 100
    print(f"  Fraud caught:         {fraud_caught_pct:.1f}% of all fraud")
    print(f"  Est. savings vs. no model: ~${tp * 380:,.0f} (avg $380/fraud case)")

    return metrics, y_proba


# ─────────────────────────────────────────────
# STEP 6: FEATURE IMPORTANCE
#
# Why this matters for business:
# Stakeholders and compliance need to understand WHY the model
# makes its decisions. Feature importance shows which signals
# matter most. This is also used to generate the "Top-3 factors"
# explanation for each high-risk transaction.
# ─────────────────────────────────────────────
def plot_feature_importance(model, feature_names):
    log.info("Plotting feature importance...")

    if hasattr(model, 'feature_importances_'):
        importance = model.feature_importances_
    else:
        print("Model does not support feature_importances_")
        return

    # Sort by importance
    feat_imp = pd.Series(importance, index=feature_names).sort_values(ascending=False)

    plt.figure(figsize=(10, 8))
    colors = ['#c0392b' if i < 5 else '#2c3e50' for i in range(len(feat_imp))]
    feat_imp.plot(kind='barh', color=colors[::-1])
    plt.xlabel('Feature Importance Score', fontsize=12)
    plt.title('SentinelAI — XGBoost Feature Importance\n(Top factors driving fraud risk score)',
              fontsize=13, fontweight='bold')
    plt.tight_layout()
    plt.savefig(PLOT_DIR + 'feature_importance.png', dpi=150, bbox_inches='tight')
    plt.close()
    log.info("Feature importance plot saved.")

    print(f"\n  Top 10 Most Important Features:")
    for i, (feat, score) in enumerate(feat_imp.head(10).items(), 1):
        bar = '█' * int(score * 200)
        print(f"  {i:>2}. {feat:<35} {bar} {score:.4f}")

    return feat_imp


# ─────────────────────────────────────────────
# STEP 7: ROC AND PRECISION-RECALL CURVES
# ─────────────────────────────────────────────
def plot_curves(y_test, y_proba):
    log.info("Plotting evaluation curves...")

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # ROC Curve
    fpr_curve, tpr_curve, _ = roc_curve(y_test, y_proba)
    auc_roc = roc_auc_score(y_test, y_proba)
    axes[0].plot(fpr_curve, tpr_curve, color='#c0392b', lw=2,
                 label=f'XGBoost (AUC = {auc_roc:.3f})')
    axes[0].plot([0,1], [0,1], 'k--', lw=1, label='Random Classifier')
    axes[0].fill_between(fpr_curve, tpr_curve, alpha=0.1, color='#c0392b')
    axes[0].set_xlabel('False Positive Rate', fontsize=12)
    axes[0].set_ylabel('True Positive Rate', fontsize=12)
    axes[0].set_title('ROC Curve — Fraud Detection Model', fontsize=13, fontweight='bold')
    axes[0].legend(fontsize=11)
    axes[0].grid(True, alpha=0.3)

    # Precision-Recall Curve
    # More informative than ROC for imbalanced classes
    prec, rec, _ = precision_recall_curve(y_test, y_proba)
    auc_pr = average_precision_score(y_test, y_proba)
    axes[1].plot(rec, prec, color='#2c3e50', lw=2,
                 label=f'XGBoost (AUC-PR = {auc_pr:.3f})')
    axes[1].axhline(y=y_test.mean(), color='gray', linestyle='--', lw=1,
                    label=f'Baseline ({y_test.mean():.3f})')
    axes[1].fill_between(rec, prec, alpha=0.1, color='#2c3e50')
    axes[1].set_xlabel('Recall', fontsize=12)
    axes[1].set_ylabel('Precision', fontsize=12)
    axes[1].set_title('Precision-Recall Curve', fontsize=13, fontweight='bold')
    axes[1].legend(fontsize=11)
    axes[1].grid(True, alpha=0.3)

    plt.suptitle('SentinelAI Model Performance — FirstEdge Financial Services',
                 fontsize=11, y=1.02, style='italic')
    plt.tight_layout()
    plt.savefig(PLOT_DIR + 'model_performance_curves.png', dpi=150, bbox_inches='tight')
    plt.close()
    log.info("Performance curves saved.")


# ─────────────────────────────────────────────
# STEP 8: CONFUSION MATRIX VISUALIZATION
# ─────────────────────────────────────────────
def plot_confusion_matrix(metrics):
    cm_values = np.array([
        [metrics['true_negative'], metrics['false_positive']],
        [metrics['false_negative'], metrics['true_positive']]
    ])

    labels = [['TN\nLegit correctly\npassed', 'FP\nLegit flagged\nas fraud'],
              ['FN\nFraud missed', 'TP\nFraud correctly\ncaught']]

    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(cm_values, annot=False, fmt='d', cmap='RdYlGn',
                cbar=True, linewidths=0.5, ax=ax)

    for i in range(2):
        for j in range(2):
            ax.text(j + 0.5, i + 0.35, f'{cm_values[i,j]:,}',
                    ha='center', va='center', fontsize=16, fontweight='bold',
                    color='black')
            ax.text(j + 0.5, i + 0.65, labels[i][j],
                    ha='center', va='center', fontsize=9, color='gray')

    ax.set_xticklabels(['Predicted: Legit', 'Predicted: Fraud'], fontsize=11)
    ax.set_yticklabels(['Actual: Legit', 'Actual: Fraud'], fontsize=11, rotation=0)
    ax.set_title(f'Confusion Matrix — SentinelAI XGBoost Model\n'
                 f'Precision: {metrics["precision"]:.2%} | '
                 f'Recall: {metrics["recall"]:.2%} | '
                 f'F1: {metrics["f1_score"]:.2%}',
                 fontsize=12, fontweight='bold')
    plt.tight_layout()
    plt.savefig(PLOT_DIR + 'confusion_matrix.png', dpi=150, bbox_inches='tight')
    plt.close()


# ─────────────────────────────────────────────
# STEP 9: SAVE MODEL AND ARTIFACTS
# ─────────────────────────────────────────────
def save_model(model, metrics, feature_importance):
    """Save model binary, metrics, and feature importance for deployment."""

    # Save model
    model_path = MODEL_DIR + 'sentinelai_xgboost_v1.pkl'
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)

    # Save metrics as JSON for audit trail
    metrics['trained_at'] = datetime.now().isoformat()
    metrics['model_version'] = 'v1.2'
    metrics['feature_count'] = len(MODEL_FEATURES)
    with open(MODEL_DIR + 'model_metrics.json', 'w') as f:
        json.dump(metrics, f, indent=2)

    # Save feature importance
    if feature_importance is not None:
        feature_importance.to_csv(MODEL_DIR + 'feature_importance.csv', header=['importance'])

    log.info("Model saved: %s", model_path)
    print(f"\n  Model artifacts saved to: {MODEL_DIR}")


# ─────────────────────────────────────────────
# MAIN EXECUTION
# ─────────────────────────────────────────────
def main():
    print("\n" + "="*60)
    print("  SENTINELAI — MODEL TRAINING PIPELINE")
    print(f"  Run: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    X, y = load_feature_matrix()
    X_train, X_test, y_train, y_test = split_data(X, y)
    scale_pos_weight = compute_scale_pos_weight(y_train)

    model = train_xgboost(X_train, y_train, scale_pos_weight)
    metrics, y_proba = evaluate_model(model, X_test, y_test, threshold=0.4)
    feature_importance = plot_feature_importance(model, MODEL_FEATURES)
    plot_curves(y_test, y_proba)
    plot_confusion_matrix(metrics)
    save_model(model, metrics, feature_importance)

    print(f"\n  Training complete.")
    print(f"  Model: SentinelAI XGBoost v1.2")
    print(f"  AUC-ROC: {metrics['auc_roc']}")
    print(f"  Precision: {metrics['precision']}  |  Recall: {metrics['recall']}  |  F1: {metrics['f1_score']}")
    print(f"  Plots saved to: {PLOT_DIR}\n")

    return model, metrics


if __name__ == '__main__':
    model, metrics = main()
