import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { afterEach, test, expect } from "vitest";
import { useState } from "react";
import { Editor } from "./scenario";
import type { Models } from "./client";
afterEach(cleanup);
const rows = Array.from({ length: 10 }, (_, i) => ({
  attempt: "s" + i,
  participant: "Team " + i,
  problem: "C",
  revision: 1,
  event: "event-" + i,
  verdict: i === 0 ? "AC" : "WA",
  elapsed_us: i * 60000000,
}));
function Demo() {
  const [edits, set] = useState(
    new Map<string, Models["Override"]["verdict"]>(),
  );
  return (
    <>
      <output>{edits.size}</output>
      <Editor rows={rows} edits={edits} change={set} />
    </>
  );
}
test("a restored verdict is removed from the edit set", () => {
  render(<Demo />);
  const verdict = screen.getByLabelText("Hypothetical verdict for s0");
  fireEvent.change(verdict, { target: { value: "WA" } });
  expect(screen.getByRole("status").textContent).toBe("1");
  fireEvent.click(screen.getByLabelText("Restore s0"));
  expect(screen.getByRole("status").textContent).toBe("0");
  expect((verdict as HTMLSelectElement).value).toBe("AC");
});
test("bulk selection spans all matching pages and ignores hidden rows", () => {
  render(<Demo />);
  fireEvent.change(screen.getByLabelText("Original verdict"), {
    target: { value: "WA" },
  });
  fireEvent.click(screen.getByLabelText("Select all 9 matching submissions"));
  fireEvent.click(screen.getByText("Set AC"));
  expect(screen.getByRole("status").textContent).toBe("9");
  fireEvent.click(screen.getByLabelText("Next submissions"));
  expect(
    (screen.getByLabelText("Hypothetical verdict for s9") as HTMLSelectElement)
      .value,
  ).toBe("AC");
  fireEvent.change(screen.getByLabelText("Find submissions"), {
    target: { value: "Team 5" },
  });
  expect(screen.getByLabelText("Select s5")).toBeTruthy();
  expect(screen.queryByLabelText("Select s9")).toBeNull();
});
