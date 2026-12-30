import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { afterEach, test, expect } from "vitest";
import { Timing } from "./trace";
afterEach(cleanup);
function mount() {
  return render(
    <Timing
      trace={{
        bits: "10101",
        expected: "00101",
        observed: "00100",
        pattern: "101",
        windows: [
          { start: 1, end: 3 },
          { start: 3, end: 5 },
        ],
        first_divergence: 5,
        source: "synthetic",
        ambiguous: false,
      }}
    />,
  );
}
test("disagreement, overlapping windows and equivalent table", () => {
  mount();
  expect(screen.getByText("Mismatch")).toBeTruthy();
  expect(screen.getByText("Match 3–5")).toBeTruthy();
  expect(screen.getAllByRole("row", { hidden: true })).toHaveLength(4);
});
test("readout follows the selected clock", () => {
  mount();
  fireEvent.mouseEnter(screen.getByLabelText("Inspect clock 2"));
  expect(screen.getByText("CLK 2")).toBeTruthy();
  fireEvent.focus(screen.getByLabelText("Inspect clock 3"));
  expect(screen.getByText("CLK 3")).toBeTruthy();
});
