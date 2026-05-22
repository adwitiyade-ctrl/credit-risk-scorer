/*
=======================================================
  Navbar.jsx — NAVIGATION BAR
=======================================================
PURPOSE:
  Top navigation bar shown on all pages.
  Uses React Router's <Link> (not <a href>) so navigation
  doesn't trigger full page reloads.
=======================================================
*/

import { Link, useLocation } from "react-router-dom";

export default function Navbar() {
  // useLocation tells us the current URL path.
  // We use it to highlight the active nav link.
  const { pathname } = useLocation();

  const links = [
    { to: "/",        label: "Risk Scorer" },
    { to: "/history", label: "History" },
  ];

  return (
    <nav className="navbar">
      <div className="navbar-brand">
        <span className="brand-icon">◈</span>
        <span className="brand-name">CreditLens</span>
        <span className="brand-tag">AI Risk Engine</span>
      </div>
      
      <div className="navbar-links">
        {links.map(({ to, label }) => (
          <Link
            key={to}
            to={to}
            className={`nav-link ${pathname === to ? "active" : ""}`}
          >
            {label}
          </Link>
        ))}
      </div>
    </nav>
  );
}
