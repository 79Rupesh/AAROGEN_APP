import "@testing-library/jest-dom/vitest";
import { cleanup, configure } from "@testing-library/react";
import { afterEach } from "vitest";

// jsdom compiles a lazy route on first render. Browser budgets are measured
// separately against the compiled build, without changing application timeouts.
configure({ asyncUtilTimeout: 5000 });

afterEach(() => {
  cleanup();
});
