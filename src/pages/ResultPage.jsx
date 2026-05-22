/*
=======================================================
  ResultPage.jsx — PREDICTION RESULTS
=======================================================
PURPOSE:
  Displays the prediction result returned by the backend.
  Shows: risk score gauge, probability, tier badge,
  recommendation, and a breakdown of risk factors.

KEY CONCEPTS:
  - useLocation: reads the state passed from LandingPage
    via navigate("/result", { state: {...} })
  - Conditional rendering: different colors/messages
    based on risk tier
  - No additional API call needed here (result already
    passed via router state)
=======================================================
*/

import { useLocation, useNavigate } from "react-router-dom";
import { useEffect } from "react";

// Color map: risk tier → CSS class for theming
const TIER_STYLES = {
  "LOW":       { cls: "tier-low",       label: "LOW RISK",       emoji: "✅" },
  "MEDIUM":    { cls: "tier-medium",    label: "MEDIUM RISK",    emoji: "🟡" },
  "HIGH":      { cls: "tier-high",      label: "HIGH RISK",      emoji: "🔴" },
  "VERY HIGH": { cls: "tier-very-high", label: "VERY HIGH RISK", emoji: "❌" },
};

export default function ResultPage() {
  const { state }  = useLocation();   // Read data passed from LandingPage
  const navigate   = useNavigate();

  // If user navigates directly to /result with no data, redirect home
  useEffect(() => {
    if (!state?.result) navigate("/");
  }, [state, navigate]);

  if (!state?.result) return null;

  const { result } = state;
  const { probability, risk_score, risk_tier, recommendation, explanation, demo_mode } = result;
  const style = TIER_STYLES[risk_tier] || TIER_STYLES["MEDIUM"];

  // Convert probability to percentage string
  const probPct = (probability * 100).toFixed(1);
  
  // Gauge arc calculation
  // risk_score is 300–850. We map it to 0–180 degrees for the semicircle.
  const gaugeAngle = ((risk_score - 300) / 550) * 180;

  return (
    <div className="result-page">
      {demo_mode && (
        <div className="demo-banner">
          🧪 Demo Mode — model.pkl not loaded. Using rule-based scoring. Results are approximate.
        </div>
      )}

      <div className="result-grid">
        {/* LEFT: Score Gauge */}
        <div className="result-card score-card">
          <h2 className="card-title">Credit Risk Score</h2>
          
          {/* SVG Semicircle Gauge */}
          <div className="gauge-container">
            <svg viewBox="0 0 200 110" className="gauge-svg">
              {/* Background arc */}
              <path
                d="M 20 100 A 80 80 0 0 1 180 100"
                fill="none"
                stroke="#1e2433"
                strokeWidth="18"
                strokeLinecap="round"
              />
              {/* Colored fill arc — rotates based on score */}
              <path
                d="M 20 100 A 80 80 0 0 1 180 100"
                fill="none"
                stroke={
                  risk_tier === "LOW"       ? "#22c55e" :
                  risk_tier === "MEDIUM"    ? "#eab308" :
                  risk_tier === "HIGH"      ? "#f97316" : "#ef4444"
                }
                strokeWidth="18"
                strokeLinecap="round"
                strokeDasharray={`${(gaugeAngle / 180) * 251.2} 251.2`}
                className="gauge-fill"
              />
              {/* Score text */}
              <text x="100" y="95" textAnchor="middle" className="gauge-score">
                {risk_score}
              </text>
              <text x="100" y="108" textAnchor="middle" className="gauge-label-text">
                / 850
              </text>
            </svg>
          </div>

          <div className={`risk-badge ${style.cls}`}>
            {style.emoji} {style.label}
          </div>
          
          <div className="prob-row">
            <span className="prob-label">Default Probability</span>
            <span className="prob-value">{probPct}%</span>
          </div>

          {/* Probability bar */}
          <div className="prob-bar-track">
            <div
              className={`prob-bar-fill ${style.cls}`}
              style={{ width: `${probPct}%` }}
            />
          </div>
        </div>

        {/* RIGHT: Details */}
        <div className="result-details">
          {/* Recommendation */}
          <div className="result-card recommendation-card">
            <h2 className="card-title">Recommendation</h2>
            <p className="recommendation-text">{recommendation}</p>
          </div>

          {/* Risk Factor Breakdown */}
          <div className="result-card factors-card">
            <h2 className="card-title">Risk Factor Analysis</h2>
            <div className="factors-list">
              {Object.entries(explanation).map(([factor, detail]) => (
                <div className="factor-row" key={factor}>
                  <div className="factor-name">
                    <span className={`factor-dot ${style.cls}`} />
                    {factor}
                  </div>
                  <div className="factor-detail">{detail}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Score Legend */}
          <div className="result-card legend-card">
            <h2 className="card-title">Score Guide</h2>
            <div className="legend-grid">
              {[
                { range: "750–850", label: "LOW RISK",       cls: "tier-low",       icon: "✅" },
                { range: "580–749", label: "MEDIUM RISK",    cls: "tier-medium",    icon: "🟡" },
                { range: "440–579", label: "HIGH RISK",      cls: "tier-high",      icon: "🔴" },
                { range: "300–439", label: "VERY HIGH RISK", cls: "tier-very-high", icon: "❌" },
              ].map(({ range, label, cls, icon }) => (
                <div className={`legend-item ${cls}`} key={range}>
                  <span className="legend-icon">{icon}</span>
                  <span className="legend-range">{range}</span>
                  <span className="legend-label">{label}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Action buttons */}
      <div className="result-actions">
        <button className="btn-secondary" onClick={() => navigate("/")}>
          ← New Assessment
        </button>
        <button className="btn-secondary" onClick={() => navigate("/history")}>
          View History →
        </button>
      </div>
    </div>
  );
}
