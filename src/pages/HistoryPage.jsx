/*
=======================================================
  HistoryPage.jsx — PREDICTION HISTORY & STATS
=======================================================
PURPOSE:
  Shows a table of all past predictions fetched from the
  database via GET /history, plus aggregate stats.

KEY CONCEPTS:
  - useEffect: fetch data when component mounts
  - useState for async loading state pattern:
      loading → true while fetching
      data    → populated after fetch
      error   → populated if fetch fails
=======================================================
*/

import { useState, useEffect } from "react";
import { getHistory, getStats } from "../utils/api";

const TIER_COLORS = {
  "LOW":       "#22c55e",
  "MEDIUM":    "#eab308",
  "HIGH":      "#f97316",
  "VERY HIGH": "#ef4444",
};

export default function HistoryPage() {
  const [history, setHistory] = useState([]);
  const [stats,   setStats]   = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState(null);

  /**
   * useEffect with empty dependency array [] runs ONCE
   * when the component first renders (like componentDidMount).
   * We use it to trigger our API calls.
   *
   * We define an async function inside because useEffect's
   * callback itself cannot be async directly.
   */
  useEffect(() => {
    async function fetchData() {
      try {
        // Run both API calls in parallel using Promise.all
        // This is faster than awaiting them sequentially
        const [histData, statsData] = await Promise.all([
          getHistory(50),
          getStats(),
        ]);
        setHistory(histData.predictions);
        setStats(statsData);
      } catch (err) {
        setError("Could not fetch data. Is the backend running?");
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []); // Empty array = run only on mount

  if (loading) return (
    <div className="loading-screen">
      <div className="spinner large" />
      <p>Loading predictions...</p>
    </div>
  );

  if (error) return (
    <div className="error-screen">
      <p>{error}</p>
    </div>
  );

  return (
    <div className="history-page">
      <div className="page-header">
        <h1 className="page-title">Prediction History</h1>
        <p className="page-subtitle">All past risk assessments stored in the database</p>
      </div>

      {/* Stats Row */}
      {stats && (
        <div className="stats-row">
          <div className="stat-card">
            <div className="stat-value">{stats.total_predictions}</div>
            <div className="stat-label">Total Assessments</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">
              {(stats.avg_default_probability * 100).toFixed(1)}%
            </div>
            <div className="stat-label">Avg Default Probability</div>
          </div>
          {Object.entries(stats.tier_distribution || {}).map(([tier, count]) => (
            <div className="stat-card" key={tier}>
              <div className="stat-value" style={{ color: TIER_COLORS[tier] }}>
                {count}
              </div>
              <div className="stat-label">{tier} Risk</div>
            </div>
          ))}
        </div>
      )}

      {/* History Table */}
      {history.length === 0 ? (
        <div className="empty-state">
          <p>No predictions yet. Run your first assessment!</p>
        </div>
      ) : (
        <div className="table-wrapper">
          <table className="history-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Timestamp</th>
                <th>Age</th>
                <th>Income</th>
                <th>Debt Ratio</th>
                <th>Default Prob</th>
                <th>Risk Tier</th>
              </tr>
            </thead>
            <tbody>
              {history.map((row) => (
                <tr key={row.id}>
                  <td>{row.id}</td>
                  <td className="timestamp">
                    {new Date(row.timestamp).toLocaleString()}
                  </td>
                  <td>{row.age}</td>
                  <td>${Number(row.monthly_income).toLocaleString()}</td>
                  <td>{(row.debt_ratio * 100).toFixed(1)}%</td>
                  <td>{(row.probability * 100).toFixed(1)}%</td>
                  <td>
                    <span
                      className="tier-pill"
                      style={{ background: TIER_COLORS[row.risk_tier] + "22",
                               color: TIER_COLORS[row.risk_tier],
                               borderColor: TIER_COLORS[row.risk_tier] }}
                    >
                      {row.risk_tier}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
