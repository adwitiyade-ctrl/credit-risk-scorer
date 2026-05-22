/*
=======================================================
  api.js — API CLIENT UTILITY
=======================================================
PURPOSE:
  Centralizes all API calls to the backend in one place.
  Instead of writing fetch() everywhere, we define clean
  async functions here and import them where needed.

  Benefits:
  - Change the base URL in ONE place if backend moves
  - Add auth headers / error handling once
  - Easy to mock during testing
=======================================================
*/

// Base URL of your FastAPI backend.
// During development: http://localhost:8000
// After deployment: replace with your Render/Railway URL
const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

/**
 * predict(formData)
 * 
 * Sends applicant data to POST /predict.
 * Returns prediction result or throws an error.
 *
 * @param {Object} formData - Form values from LandingPage
 * @returns {Object} - { probability, risk_score, risk_tier, recommendation, explanation, demo_mode }
 */
export async function predict(formData) {
  const payload = {
    revolving_utilization: parseFloat(formData.revolving_utilization),
    age:                   parseInt(formData.age),
    times_late_30_59:      parseInt(formData.times_late_30_59),
    debt_ratio:            parseFloat(formData.debt_ratio),
    monthly_income:        parseFloat(formData.monthly_income),
    open_credit_lines:     parseInt(formData.open_credit_lines),
    times_late_90:         parseInt(formData.times_late_90),
    real_estate_loans:     parseInt(formData.real_estate_loans),
    times_late_60_89:      parseInt(formData.times_late_60_89),
    dependents:            parseInt(formData.dependents),
  };

  const response = await fetch(`${BASE_URL}/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  // If HTTP status is not 2xx, parse the error and throw
  if (!response.ok) {
    const err = await response.json();
    throw new Error(err.detail || "Prediction failed");
  }

  return response.json();
}

/**
 * getHistory(limit)
 * 
 * Fetches the last N predictions from GET /history
 */
export async function getHistory(limit = 20) {
  const response = await fetch(`${BASE_URL}/history?limit=${limit}`);
  if (!response.ok) throw new Error("Failed to fetch history");
  return response.json();
}

/**
 * getStats()
 * 
 * Fetches aggregate stats from GET /stats
 */
export async function getStats() {
  const response = await fetch(`${BASE_URL}/stats`);
  if (!response.ok) throw new Error("Failed to fetch stats");
  return response.json();
}
