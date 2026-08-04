// md:Overview
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import "./styles/tokens.css";
import "./styles/global.css";

// md:bootstrap
const container = document.getElementById("root");
if (container === null) {
  throw new Error("index.html is missing the #root mount point");
}
createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
