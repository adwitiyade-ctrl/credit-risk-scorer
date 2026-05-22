"""
=======================================================
  CREDIT RISK ML MODEL - train_model.py
=======================================================
PURPOSE:
  This script trains an XGBoost classifier on the 
  LendingClub / Kaggle "Give Me Some Credit" dataset.
  It preprocesses data, trains the model, evaluates it,
  and saves the trained model as a .pkl file so the 
  FastAPI backend can load it and make predictions.

HOW TO RUN:
  1. pip install xgboost scikit-learn pandas numpy joblib imbalanced-learn
  2. Download dataset from Kaggle: "Give Me Some Credit"
     OR run with synthetic data (this script generates synthetic data
     if the CSV is not found, so you can test immediately).
  3. python train_model.py
  4. It will save: model.pkl and scaler.pkl in this folder.
=======================================================
"""

import numpy as np
import pandas as pd
import joblib
import os
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    roc_auc_score, classification_report, confusion_matrix
)
from xgboost import XGBClassifier

# -------------------------------------------------------
# STEP 1: LOAD OR GENERATE DATA
# -------------------------------------------------------
# We try to load the real dataset. If not found, we
# generate synthetic data so you can test the pipeline.

DATASET_PATH = "cs-training.csv"   # Kaggle dataset file name

FEATURE_COLUMNS = [
    "RevolvingUtilizationOfUnsecuredLines",  # Credit card usage ratio (0-1)
    "age",                                    # Borrower's age
    "NumberOfTime30-59DaysPastDueNotWorse",  # Times 30-59 days late
    "DebtRatio",                              # Monthly debt / monthly income
    "MonthlyIncome",                          # Monthly income in USD
    "NumberOfOpenCreditLinesAndLoans",        # Open credit lines count
    "NumberOfTimes90DaysLate",               # Times 90+ days late
    "NumberRealEstateLoansOrLines",           # Real estate loans count
    "NumberOfTime60-89DaysPastDueNotWorse",  # Times 60-89 days late
    "NumberOfDependents"                      # Number of dependents
]

TARGET_COLUMN = "SeriousDlqin2yrs"   # 1 = defaulted, 0 = did not default

def generate_synthetic_data(n=10000):
    """
    Generates realistic-looking synthetic loan applicant data.
    Used only if the real Kaggle CSV is not present.
    Distributions are based on real LendingClub statistics.
    """
    print("⚠️  Real dataset not found. Generating synthetic data for demo...")
    np.random.seed(42)
    
    n_default = int(n * 0.067)   # ~6.7% default rate (realistic)
    n_good    = n - n_default

    def make_sample(default, count):
        return {
            "RevolvingUtilizationOfUnsecuredLines": np.clip(
                np.random.beta(1.5 if default else 0.8, 3 if default else 5, count), 0, 1),
            "age": np.random.randint(22 if default else 30, 55 if default else 75, count),
            "NumberOfTime30-59DaysPastDueNotWorse": np.random.poisson(1.5 if default else 0.2, count),
            "DebtRatio": np.clip(np.random.exponential(0.5 if default else 0.3, count), 0, 5),
            "MonthlyIncome": np.random.normal(3500 if default else 6000, 1500, count).clip(500, 30000),
            "NumberOfOpenCreditLinesAndLoans": np.random.randint(2, 12 if default else 18, count),
            "NumberOfTimes90DaysLate": np.random.poisson(0.8 if default else 0.05, count),
            "NumberRealEstateLoansOrLines": np.random.randint(0, 3 if default else 5, count),
            "NumberOfTime60-89DaysPastDueNotWorse": np.random.poisson(0.6 if default else 0.05, count),
            "NumberOfDependents": np.random.randint(0, 4, count),
            TARGET_COLUMN: int(default)
        }

    df_default = pd.DataFrame(make_sample(True,  n_default))
    df_good    = pd.DataFrame(make_sample(False, n_good))
    df = pd.concat([df_default, df_good], ignore_index=True).sample(frac=1, random_state=42)
    return df


def load_data():
    if os.path.exists(DATASET_PATH):
        print(f"✅ Loading real dataset from {DATASET_PATH}...")
        df = pd.read_csv(DATASET_PATH)
        # Drop unnamed index column if present
        df = df.drop(columns=["Unnamed: 0"], errors="ignore")
    else:
        df = generate_synthetic_data(n=15000)
    return df


# -------------------------------------------------------
# STEP 2: PREPROCESS DATA
# -------------------------------------------------------
def preprocess(df):
    """
    Handles missing values and prepares features/target.
    
    Strategy:
    - Fill missing MonthlyIncome with the median (robust to outliers)
    - Fill missing NumberOfDependents with 0 (safe default)
    - Drop any remaining NaN rows
    """
    df = df[FEATURE_COLUMNS + [TARGET_COLUMN]].copy()
    
    # Fill missing values
    df["MonthlyIncome"] = df["MonthlyIncome"].fillna(df["MonthlyIncome"].median())
    df["NumberOfDependents"] = df["NumberOfDependents"].fillna(0)
    df.dropna(inplace=True)
    
    # Cap extreme outliers at the 99th percentile to prevent model distortion
    for col in ["RevolvingUtilizationOfUnsecuredLines", "DebtRatio"]:
        cap = df[col].quantile(0.99)
        df[col] = df[col].clip(upper=cap)
    
    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]
    
    print(f"📊 Dataset shape: {X.shape}")
    print(f"📊 Default rate: {y.mean()*100:.2f}%")
    
    return X, y


# -------------------------------------------------------
# STEP 3: TRAIN MODEL
# -------------------------------------------------------
def train(X_train, y_train):
    """
    Trains an XGBoost Classifier.
    
    Key hyperparameters explained:
    - n_estimators: number of decision trees (200 is a sweet spot)
    - max_depth: how deep each tree grows (6 prevents overfitting)
    - learning_rate: step size per tree (0.05 = careful, steady learning)
    - scale_pos_weight: compensates for class imbalance (more non-defaults than defaults)
    - eval_metric: we use AUC-ROC as it handles imbalanced classes well
    - use_label_encoder: suppress a deprecation warning
    """
    neg = (y_train == 0).sum()
    pos = (y_train == 1).sum()
    scale = neg / pos   # e.g., if 93% are 0 and 7% are 1, scale ≈ 13
    
    print(f"\n🤖 Training XGBoost... (scale_pos_weight={scale:.1f})")
    
    model = XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,           # Use 80% of rows per tree (reduces overfitting)
        colsample_bytree=0.8,    # Use 80% of features per tree
        scale_pos_weight=scale,  # Class imbalance correction
        use_label_encoder=False,
        eval_metric="auc",
        random_state=42,
        n_jobs=-1                # Use all CPU cores
    )
    model.fit(X_train, y_train)
    return model


# -------------------------------------------------------
# STEP 4: EVALUATE
# -------------------------------------------------------
def evaluate(model, X_test, y_test):
    """
    Prints model performance metrics.
    
    AUC-ROC: Area Under the Curve. 
      - 0.5 = random guessing
      - 0.9+ = excellent model
      - We aim for 0.85+
    """
    y_pred      = model.predict(X_test)
    y_pred_prob = model.predict_proba(X_test)[:, 1]
    
    auc = roc_auc_score(y_test, y_pred_prob)
    
    print(f"\n📈 AUC-ROC Score: {auc:.4f}")
    print("\n📋 Classification Report:")
    print(classification_report(y_test, y_pred, target_names=["No Default", "Default"]))
    print("🔲 Confusion Matrix:")
    print(confusion_matrix(y_test, y_pred))
    
    # Feature importance — tells us which variables drive predictions most
    print("\n🔍 Top Feature Importances:")
    importance = pd.Series(model.feature_importances_, index=FEATURE_COLUMNS)
    print(importance.sort_values(ascending=False).to_string())
    
    return auc


# -------------------------------------------------------
# STEP 5: MAIN PIPELINE
# -------------------------------------------------------
if __name__ == "__main__":
    # 1. Load
    df = load_data()
    
    # 2. Preprocess
    X, y = preprocess(df)
    
    # 3. Scale features (StandardScaler: mean=0, std=1)
    #    Important: fit scaler ONLY on train data, then transform test data
    #    to prevent data leakage
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)   # Fit + transform on train
    X_test_scaled  = scaler.transform(X_test)        # Only transform on test
    
    # 4. Train
    model = train(X_train_scaled, y_train)
    
    # 5. Evaluate
    auc = evaluate(model, X_test_scaled, y_test)
    
    # 6. Save model and scaler
    joblib.dump(model,  "model.pkl")
    joblib.dump(scaler, "scaler.pkl")
    joblib.dump(FEATURE_COLUMNS, "feature_columns.pkl")
    
    print(f"\n✅ Model saved to model.pkl (AUC: {auc:.4f})")
    print("✅ Scaler saved to scaler.pkl")
    print("✅ Feature columns saved to feature_columns.pkl")
    print("\n🚀 Next: Copy model.pkl, scaler.pkl, feature_columns.pkl to backend/ folder")