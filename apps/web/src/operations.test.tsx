import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { Timeline } from "./operationsCases";
import { clearScenarios } from "./operations";
afterEach(cleanup);
test("identity changes remove scenario inputs without clearing unrelated storage", () => {
  sessionStorage.setItem("contestops.scenarios.v1.scope", "[]");
  sessionStorage.setItem("separate", "ok");
  clearScenarios();
  expect(sessionStorage.getItem("contestops.scenarios.v1.scope")).toBeNull();
  expect(sessionStorage.getItem("separate")).toBe("ok");
});
test("audit search narrows the timeline and displays note text literally", () => {
  render(
    <Timeline
      events={[
        {
          seq: 1,
          created: "2026-01-01T00:00:00Z",
          case_id: "case",
          actor: "setter",
          action: "note",
          resource: "case",
          correlation: "run",
          snapshot: "original",
          before_state: null,
          after_state: { value: "<em>check again</em>" },
          rationale: null,
        },
      ]}
    />,
  );
  expect(screen.getByText("<em>check again</em>")).toBeTruthy();
  fireEvent.change(screen.getByLabelText("Search history"), {
    target: { value: "missing" },
  });
  expect(screen.getByText("No matching events.")).toBeTruthy();
});
