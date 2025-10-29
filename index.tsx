import React from "react";
import { createRoot } from "react-dom/client";
import { App } from "./src/main.tsx";

const rootEl = document.getElementById("root");
if (!rootEl) {
  document.body.innerHTML = "<pre>Missing #root</pre>";
} else {
  createRoot(rootEl).render(<App />);
}
