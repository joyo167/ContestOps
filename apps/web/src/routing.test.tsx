import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { Estimate } from "./routing";
import type { Models } from "./client";
afterEach(cleanup);
const missing: Models["Prediction"] = {
  category: null,
  score: null,
  status: "Unavailable",
  manual: true,
  alternatives: [],
  features: [],
  model: null,
  version: null,
  ms: 0,
  kind: "none",
};
test("manual fallback survives loss of an estimate", () => {
  const { rerender } = render(
    <Estimate
      p={{
        ...missing,
        category: "Access",
        model: "mixed",
        kind: "probability",
        score: 0.86,
        status: "Suggested",
        manual: false,
      }}
    />,
  );
  expect(screen.getByText("86.0%")).toBeTruthy();
  rerender(<Estimate p={missing} />);
  expect(screen.queryByText("86.0%")).toBeNull();
  expect(screen.getByText("Model unavailable")).toBeTruthy();
  expect(screen.getByText("Manual review required")).toBeTruthy();
});
test("margin comparisons show no probability or invented feature", () => {
  render(
    <Estimate
      p={{
        ...missing,
        category: "Other",
        status: "Review",
        model: "svm",
        kind: "margin",
        score: 1.4,
      }}
    />,
  );
  expect(screen.getByText(/Raw SVC margin/)).toBeTruthy();
  expect(screen.queryByText(/%|Features favoring/)).toBeNull();
});
