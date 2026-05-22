/*
=======================================================
  LandingPage.jsx — MAIN FORM PAGE
=======================================================
PURPOSE:
  The main input form where users enter applicant data.
  On submit, it calls the backend API and navigates to
  the ResultPage with the prediction data.

KEY CONCEPTS USED:
  - useState: tracks form field values
  - useNavigate: programmatic navigation after API call
  - Controlled inputs: each <input> is tied to React state
  - Form validation: basic checks before API call
=======================================================
*/

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { predict } from "../utils/api";

// Initial form state — all fields start empty or 0
const INITIAL_FORM = {
  age:                   "",
  monthly_income:        "",
  revolving_utilization: "",
  debt_ratio:            "",
  times_late_30_59:      "0",
  times_late_60_89:      "0",
  times_late_90:         "0",
  open_credit_lines:     "",
  real_estate_loans:     "0",
  dependents:            "0",
};

// Form field definitions: used to render inputs dynamically
// instead of writing 10 separate JSX blocks
const FIELDS = [
  {
    key: "age",
    label: "Age",
    type: "number",
    placeholder: "35",
    hint: "Applicant's age (18–100)",
    min: 18, max: 100, step: 1,
  },
  {
    key: "monthly_income",
    label: "Monthly Income ($)",
    type: "number",
    placeholder: "5500",
    hint: "Gross monthly income in USD",
    min: 0, step: 100,
  },
  {
    key: "revolving_utilization",
    label: "Credit Utilization Ratio",
    type: "number",
    placeholder: "0.35",
    hint: "Balance / Credit limit (0.0 to 1.0)",
    min: 0, max: 1, step: 0.01,
  },
  {
    key: "debt_ratio",
    label: "Debt-to-Income Ratio",
    type: "number",
    placeholder: "0.38",
    hint: "Monthly debt / monthly income (e.g., 0.38 = 38%)",
    min: 0, step: 0.01,
  },
  {
    key: "open_credit_lines",
    label: "Open Credit Lines",
    type: "number",
    placeholder: "8",
    hint: "Total open loans and credit lines",
    min: 0, max: 50, step: 1,
  },
  {
    key: "real_estate_loans",
    label: "Real Estate Loans",
    type: "number",
    placeholder: "1",
    hint: "Number of mortgage / real estate loans",
    min: 0, max: 20, step: 1,
  },
  {
    key: "dependents",
    label: "Dependents",
    type: "number",
    placeholder: "2",
    hint: "Number of dependents (children, etc.)",
    min: 0, max: 20, step: 1,
  },
  {
    key: "times_late_30_59",
    label: "30–59 Day Late Payments",
    type: "number",
    placeholder: "0",
    hint: "Number of times 30–59 days past due",
    min: 0, step: 1,
  },
  {
    key: "times_late_60_89",
    label: "60–89 Day Late Payments",
    type: "number",
    placeholder: "0",
    hint: "Number of times 60–89 days past due",
    min: 0, step: 1,
  },
  {
    key: "times_late_90",
    label: "90+ Day Late Payments",
    type: "number",
    placeholder: "0",
    hint: "Number of times 90+ days past due (most severe)",
    min: 0, step: 1,
  },
];

export default function LandingPage() {
  const navigate = useNavigate();
  
  // form: current values of all inputs
  // setForm: function to update form state
  const [form, setForm] = useState(INITIAL_FORM);
  
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState(null);

  /**
   * handleChange — called every time the user types in any input.
   * Uses the input's "name" attribute (matching our INITIAL_FORM keys)
   * to update the correct field in the form state.
   *
   * The spread syntax `...prev` copies all existing fields,
   * then [name]: value overwrites just the changed field.
   */
  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    setError(null);  // Clear error when user starts editing
  };

  /**
   * handleSubmit — called when the form is submitted.
   * Prevents default HTML form submission (page reload),
   * validates inputs, calls the API, then navigates to result page.
   */
  const handleSubmit = async (e) => {
    e.preventDefault();  // Prevent browser default form submit behavior
    setError(null);
    
    // Basic validation: check required fields are filled
    const required = ["age", "monthly_income", "revolving_utilization",
                       "debt_ratio", "open_credit_lines"];
    for (const field of required) {
      if (form[field] === "" || form[field] === null) {
        setError(`Please fill in: ${field.replace(/_/g, " ")}`);
        return;
      }
    }
    
    setLoading(true);
    try {
      const result = await predict(form);
      
      // Navigate to /result and pass the result data via router state.
      // This avoids URL params or localStorage — cleaner approach.
      navigate("/result", { state: { result, formData: form } });
    } catch (err) {
      setError(err.message || "Something went wrong. Is the backend running?");
    } finally {
      setLoading(false);
    }
  };

  // Fill form with a sample applicant for quick demo
  const loadSample = (type) => {
    if (type === "good") {
      setForm({
        age: "42", monthly_income: "7200", revolving_utilization: "0.18",
        debt_ratio: "0.22", times_late_30_59: "0", times_late_60_89: "0",
        times_late_90: "0", open_credit_lines: "10", real_estate_loans: "2",
        dependents: "1",
      });
    } else {
      setForm({
        age: "28", monthly_income: "2100", revolving_utilization: "0.91",
        debt_ratio: "0.72", times_late_30_59: "3", times_late_60_89: "1",
        times_late_90: "2", open_credit_lines: "4", real_estate_loans: "0",
        dependents: "3",
      });
    }
  };

  return (
    <div className="landing-page">
      <div className="page-header">
        <h1 className="page-title">Loan Default Risk Scorer</h1>
        <p className="page-subtitle">
          Enter applicant financial profile to generate an AI-powered credit risk assessment
        </p>
        
        {/* Sample data buttons for quick testing */}
        <div className="sample-btns">
          <span className="sample-label">Load sample:</span>
          <button className="sample-btn good" onClick={() => loadSample("good")}>
            ✅ Low-risk applicant
          </button>
          <button className="sample-btn bad" onClick={() => loadSample("bad")}>
            🔴 High-risk applicant
          </button>
        </div>
      </div>

      <form className="prediction-form" onSubmit={handleSubmit}>
        <div className="form-grid">
          {FIELDS.map(({ key, label, type, placeholder, hint, min, max, step }) => (
            <div className="form-group" key={key}>
              <label className="form-label" htmlFor={key}>
                {label}
              </label>
              <input
                id={key}
                name={key}              // Matches key in INITIAL_FORM
                type={type}
                value={form[key]}
                onChange={handleChange}  // Controlled input
                placeholder={placeholder}
                min={min}
                max={max}
                step={step}
                className="form-input"
              />
              <span className="form-hint">{hint}</span>
            </div>
          ))}
        </div>

        {/* Error message */}
        {error && (
          <div className="error-banner">
            ⚠️ {error}
          </div>
        )}

        <button
          type="submit"
          className={`submit-btn ${loading ? "loading" : ""}`}
          disabled={loading}
        >
          {loading ? (
            <span className="btn-loading">
              <span className="spinner" />
              Analyzing...
            </span>
          ) : (
            "Run Risk Assessment →"
          )}
        </button>
      </form>
    </div>
  );
}
