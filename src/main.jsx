/*
=======================================================
  main.jsx — REACT ENTRY POINT
=======================================================
  This is the file Vite uses to bootstrap the app.
  It mounts the React <App /> component into the 
  <div id="root"> in index.html.
  
  StrictMode is a development helper that highlights
  potential issues (no effect in production).
=======================================================
*/

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./index.css";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>
);
