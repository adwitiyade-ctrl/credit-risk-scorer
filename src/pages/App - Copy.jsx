/*
=======================================================
  App.jsx — ROOT COMPONENT
=======================================================
PURPOSE:
  This is the entry point of the React app. It:
  - Sets up client-side routing (React Router)
  - Defines which URL paths map to which page components
  - Wraps everything in a global layout (Navbar + content)

ROUTING EXPLAINED:
  "/" → LandingPage (home / form)
  "/result" → ResultPage (after prediction)
  "/history" → HistoryPage (past predictions)
=======================================================
*/

import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Navbar from "./components/Navbar";
import LandingPage from "./pages/LandingPage";
import ResultPage from "./pages/ResultPage";
import HistoryPage from "./pages/HistoryPage";
import "./index.css";

export default function App() {
  return (
    // BrowserRouter enables URL-based navigation without page reloads.
    // It uses the HTML5 History API under the hood.
    <Router>
      <div className="app-shell">
        {/* Navbar is always visible regardless of route */}
        <Navbar />
        
        {/* Routes: only the matching route's component renders */}
        <main className="main-content">
          <Routes>
            <Route path="/"        element={<LandingPage />} />
            <Route path="/result"  element={<ResultPage />} />
            <Route path="/history" element={<HistoryPage />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}
