"""
=======================================================
  FASTAPI BACKEND - main.py
=======================================================
PURPOSE:
  This is the core API server. It:
  1. Loads the trained ML model and scaler on startup
  2. Exposes a POST /predict endpoint
  3. Accepts applicant financial data as JSON
  4. Returns a default probability, risk tier, and explanation
  5. Provides a GET /health endpoint for uptime checks
  6. Logs all predictions to a SQLite database

HOW TO RUN:
  pip install fastapi uvicorn joblib scikit-learn xgboost numpy pydantic
  uvicorn main:app --reload --port 8000
  
  Then visit: http://localhost:8000/docs  (Swagger UI auto-generated!)

FOLDER STRUCTURE EXPECTED:
  backend/
    main.py          ← this file
    model.pkl        ← trained XGBoost model (copy from ml_model/)
    scaler.pkl       ← fitted StandardScaler (copy from ml_model/)
    feature_columns.pkl  ← list of feature names
    predictions.db   ← SQLite DB (auto-created on first run)
=======================================================
"""

import os
import joblib
import sqlite3
import numpy as np
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator


# -------------------------------------------------------
# APP SETUP
# -------------------------------------------------------
# FastAPI auto-generates interactive docs at /docs
# The title, description, and version appear in the Swagger UI
app = FastAPI(
    title="Credit Risk Prediction API",
    description="XGBoost-powered loan default risk scoring API",
    version="1.0.0"
)

# CORS MIDDLEWARE — this allows your React frontend (running on port 3000)
# to make requests to this backend (running on port 8000).
# Without this, the browser blocks cross-origin requests.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------------------------------------------------------
# MODEL LOADING
# -------------------------------------------------------
# We use a global dict to store the model after loading.
# It's loaded once at startup (not on every request) for performance.
MODEL = {}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def load_model():
    """Load model artifacts from disk into memory."""
    model_path   = os.path.join(BASE_DIR, "model.pkl")
    scaler_path  = os.path.join(BASE_DIR, "scaler.pkl")
    features_path = os.path.join(BASE_DIR, "feature_columns.pkl")
    
    if not os.path.exists(model_path):
        print("⚠️  model.pkl not found — running in DEMO MODE with dummy predictions")
        MODEL["demo"] = True
        return
    
    MODEL["classifier"] = joblib.load(model_path)
    MODEL["scaler"]     = joblib.load(scaler_path)
    MODEL["features"]   = joblib.load(features_path)
    MODEL["demo"]       = False
    print("✅ Model loaded successfully")


# -------------------------------------------------------
# DATABASE SETUP
# -------------------------------------------------------
# We use SQLite (no setup needed — it's a single file)
# to log every prediction. This is your "prediction history" table.
DB_PATH = os.path.join(BASE_DIR, "predictions.db")

def init_db():
    """Create predictions table if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp       TEXT,
            age             INTEGER,
            monthly_income  REAL,
            debt_ratio      REAL,
            credit_util     REAL,
            times_late_30   INTEGER,
            times_late_60   INTEGER,
            times_late_90   INTEGER,
            open_credit_lines INTEGER,
            real_estate_loans INTEGER,
            dependents      INTEGER,
            probability     REAL,
            risk_tier       TEXT
        )
    """)
    conn.commit()
    conn.close()


# -------------------------------------------------------
# STARTUP EVENT
# -------------------------------------------------------
@app.on_event("startup")
async def startup_event():
    """Runs once when the server starts. Loads model + sets up DB."""
    load_model()
    init_db()
    print("🚀 Server ready at http://localhost:8000")


# -------------------------------------------------------
# REQUEST / RESPONSE SCHEMAS
# -------------------------------------------------------
# Pydantic models define the expected shape of JSON data.
# FastAPI uses these to validate incoming requests automatically.
# If a required field is missing or wrong type, FastAPI returns
# a 422 error with a clear message — no manual validation needed.

class ApplicantInput(BaseModel):
    """
    Input schema — matches the 10 features our ML model was trained on.
    Field() lets us add descriptions that appear in the Swagger docs.
    validator() lets us add custom validation logic.
    """
    revolving_utilization: float = Field(
        ..., ge=0, le=1,
        description="Ratio of credit card balance to limit (0.0 to 1.0)",
        example=0.35
    )
    age: int = Field(
        ..., ge=18, le=100,
        description="Applicant age in years",
        example=35
    )
    times_late_30_59: int = Field(
        ..., ge=0,
        description="Number of times 30-59 days past due",
        example=0
    )
    debt_ratio: float = Field(
        ..., ge=0,
        description="Monthly debt payments / monthly gross income",
        example=0.38
    )
    monthly_income: float = Field(
        ..., ge=0,
        description="Monthly income in USD",
        example=5500.0
    )
    open_credit_lines: int = Field(
        ..., ge=0,
        description="Number of open credit lines and loans",
        example=8
    )
    times_late_90: int = Field(
        ..., ge=0,
        description="Number of times 90+ days past due",
        example=0
    )
    real_estate_loans: int = Field(
        ..., ge=0,
        description="Number of real estate loans or lines",
        example=1
    )
    times_late_60_89: int = Field(
        ..., ge=0,
        description="Number of times 60-89 days past due",
        example=0
    )
    dependents: int = Field(
        ..., ge=0,
        description="Number of dependents",
        example=2
    )

    @validator("monthly_income")
    def income_must_be_positive(cls, v):
        """Custom validator: income can't be negative."""
        if v < 0:
            raise ValueError("Monthly income cannot be negative")
        return v


class PredictionOutput(BaseModel):
    """Response schema — what we send back to the frontend."""
    probability:    float   # Raw probability of default (0.0 to 1.0)
    risk_score:     int     # Scaled score 300-850 (like a credit score)
    risk_tier:      str     # "LOW", "MEDIUM", "HIGH", "VERY HIGH"
    recommendation: str     # Human-readable decision
    explanation:    dict    # Which factors drove the prediction
    demo_mode:      bool    # True if using dummy model


# -------------------------------------------------------
# BUSINESS LOGIC HELPERS
# -------------------------------------------------------

def probability_to_score(prob: float) -> int:
    """
    Convert default probability to a 300-850 credit-score-like integer.
    Low probability → high score (good).
    Formula: score = 850 - (prob * 550)
    So prob=0.0 → 850, prob=1.0 → 300
    """
    return int(850 - (prob * 550))


def get_risk_tier(prob: float) -> str:
    """
    Classify the probability into a human-readable risk bucket.
    Thresholds are tunable based on business appetite for risk.
    """
    if prob < 0.10:
        return "LOW"
    elif prob < 0.25:
        return "MEDIUM"
    elif prob < 0.50:
        return "HIGH"
    else:
        return "VERY HIGH"


def get_recommendation(prob: float) -> str:
    """Return a plain-English lending decision."""
    tier = get_risk_tier(prob)
    recommendations = {
        "LOW":       "✅ Approve — Low default risk. Eligible for standard rates.",
        "MEDIUM":    "🟡 Review — Moderate risk. Consider higher interest rate or co-signer.",
        "HIGH":      "🔴 Caution — High risk. Recommend rejection or secured loan only.",
        "VERY HIGH": "❌ Reject — Very high default probability. Do not approve."
    }
    return recommendations[tier]


def get_explanation(applicant: ApplicantInput, prob: float) -> dict:
    """
    Generate a rule-based explanation of key risk factors.
    This is a simplified SHAP-style interpretation for the UI.
    In production, you'd use SHAP library for real feature attribution.
    """
    flags = {}
    
    if applicant.revolving_utilization > 0.75:
        flags["High credit utilization"] = f"{applicant.revolving_utilization*100:.0f}% (ideal: <30%)"
    
    if applicant.debt_ratio > 0.43:
        flags["High debt-to-income ratio"] = f"{applicant.debt_ratio:.2f} (ideal: <0.43)"
    
    if applicant.times_late_30_59 > 0:
        flags["Late payments (30-59 days)"] = f"{applicant.times_late_30_59} occurrences"
    
    if applicant.times_late_90 > 0:
        flags["Severe delinquency (90+ days)"] = f"{applicant.times_late_90} occurrences"
    
    if applicant.monthly_income < 2000:
        flags["Low monthly income"] = f"${applicant.monthly_income:,.0f}/month"
    
    if applicant.age < 25:
        flags["Young applicant"] = f"Age {applicant.age} — limited credit history expected"
    
    if not flags:
        flags["Profile looks clean"] = "No major risk factors detected"
    
    return flags


# -------------------------------------------------------
# DEMO MODE HELPER
# -------------------------------------------------------
def demo_prediction(applicant: ApplicantInput) -> dict:
    """
    When model.pkl is not present, compute a rule-based rough estimate.
    This lets the frontend work even before you train the real model.
    """
    # Simple scoring heuristic
    score = 0
    score += applicant.revolving_utilization * 40
    score += applicant.times_late_30_59 * 10
    score += applicant.times_late_90 * 20
    score += max(0, applicant.debt_ratio - 0.3) * 20
    score -= min(20, applicant.monthly_income / 500)
    score += max(0, 30 - applicant.age) * 0.5
    
    prob = min(max(score / 100, 0.01), 0.99)
    return prob


# -------------------------------------------------------
# ROUTES
# -------------------------------------------------------

@app.get("/health")
async def health_check():
    """
    Health check endpoint. Used by deployment platforms (Render, Railway)
    to verify the server is alive. Returns 200 OK if running.
    """
    return {
        "status": "healthy",
        "model_loaded": not MODEL.get("demo", True),
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/predict", response_model=PredictionOutput)
async def predict(applicant: ApplicantInput):
    """
    Main prediction endpoint.
    
    Flow:
    1. Validate input (handled automatically by Pydantic)
    2. Build feature array in the exact order the model was trained
    3. Scale features using the saved StandardScaler
    4. Run through XGBoost model → get probability
    5. Convert to risk score, tier, explanation
    6. Log to database
    7. Return JSON response
    """
    # Build feature array in correct column order
    if MODEL.get("demo"):
        prob = demo_prediction(applicant)
        is_demo = True
    else:
        features = MODEL["features"]   # ['RevolvingUtilization...', 'age', ...]
        
        # Map our friendly field names back to model's expected column names
        feature_map = {
            "RevolvingUtilizationOfUnsecuredLines": applicant.revolving_utilization,
            "age":                                  applicant.age,
            "NumberOfTime30-59DaysPastDueNotWorse": applicant.times_late_30_59,
            "DebtRatio":                            applicant.debt_ratio,
            "MonthlyIncome":                        applicant.monthly_income,
            "NumberOfOpenCreditLinesAndLoans":       applicant.open_credit_lines,
            "NumberOfTimes90DaysLate":              applicant.times_late_90,
            "NumberRealEstateLoansOrLines":         applicant.real_estate_loans,
            "NumberOfTime60-89DaysPastDueNotWorse": applicant.times_late_60_89,
            "NumberOfDependents":                   applicant.dependents,
        }
        
        # Build numpy array in exact feature order
        X = np.array([[feature_map[col] for col in features]])
        
        # Scale using saved scaler (same transformation as during training)
        X_scaled = MODEL["scaler"].transform(X)
        
        # Get probability of class 1 (default)
        # predict_proba returns [[prob_no_default, prob_default]]
        prob = float(MODEL["classifier"].predict_proba(X_scaled)[0][1])
        is_demo = False
    
    # Compute derived outputs
    risk_score     = probability_to_score(prob)
    risk_tier      = get_risk_tier(prob)
    recommendation = get_recommendation(prob)
    explanation    = get_explanation(applicant, prob)
    
    # Log to database (don't crash if DB write fails)
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("""
            INSERT INTO predictions (
                timestamp, age, monthly_income, debt_ratio, credit_util,
                times_late_30, times_late_60, times_late_90,
                open_credit_lines, real_estate_loans, dependents,
                probability, risk_tier
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            datetime.utcnow().isoformat(),
            applicant.age, applicant.monthly_income, applicant.debt_ratio,
            applicant.revolving_utilization, applicant.times_late_30_59,
            applicant.times_late_60_89, applicant.times_late_90,
            applicant.open_credit_lines, applicant.real_estate_loans,
            applicant.dependents, prob, risk_tier
        ))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"DB log error (non-fatal): {e}")
    
    return PredictionOutput(
        probability=round(prob, 4),
        risk_score=risk_score,
        risk_tier=risk_tier,
        recommendation=recommendation,
        explanation=explanation,
        demo_mode=is_demo
    )


@app.get("/history")
async def get_history(limit: int = 20):
    """
    Returns the last N predictions from the database.
    Useful for building a history/analytics view in the frontend.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row   # Returns dict-like rows
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM predictions 
            ORDER BY id DESC 
            LIMIT ?
        """, (limit,))
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return {"predictions": rows, "count": len(rows)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """
    Returns aggregate statistics about all predictions.
    Used to populate the analytics dashboard.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM predictions")
        total = cursor.fetchone()[0]
        
        cursor.execute("SELECT AVG(probability) FROM predictions")
        avg_prob = cursor.fetchone()[0] or 0
        
        cursor.execute("""
            SELECT risk_tier, COUNT(*) as count 
            FROM predictions 
            GROUP BY risk_tier
        """)
        tier_counts = {row[0]: row[1] for row in cursor.fetchall()}
        
        conn.close()
        return {
            "total_predictions": total,
            "avg_default_probability": round(avg_prob, 4),
            "tier_distribution": tier_counts
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))