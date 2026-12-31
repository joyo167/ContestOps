import { test, expect } from "@playwright/test";
const detail = "/synthetic-1/incidents/inc-001";
test("choose contest, filter incidents and inspect evidence after refresh", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Circuit Regional" }),
  ).toBeVisible();
  await page.getByLabel("Contest", { exact: true }).selectOption("synthetic-1");
  await page.getByText("Open incidents", { exact: true }).click();
  await page.getByLabel("severity").selectOption("High");
  await page.getByRole("searchbox").fill("overlap");
  await page.getByText("Overlapping detector").click();
  await expect(page).toHaveURL(new RegExp(detail + "$"));
  await page.reload();
  await expect(page.getByText("First divergence · clock 5")).toBeVisible();
  await page.getByLabel("Inspect clock 2").focus();
  await expect(page.getByText("CLK 2")).toBeVisible();
  await page.getByLabel("Inspect clock 5").hover();
  await expect(page.getByText("Mismatch")).toBeVisible();
  await page.getByText("Clock values", { exact: false }).click();
  await expect(
    page.getByRole("row", { name: "Expected 0 0 1 0 1" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "s4" }).click();
  await expect(page.getByText(/Revision 1 · event-4/)).toBeVisible();
  await page.getByRole("button", { name: "Snapshot details" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Close details" }),
  ).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(
    page.getByRole("button", { name: /Snapshot details/ }),
  ).toBeFocused();
  await page.goBack();
  await expect(page.getByRole("searchbox")).toHaveValue("overlap");
  await page.goForward();
  await expect(page.getByText("Timing diagram")).toBeVisible();
});
test("complaints, manual link, original and trial ranks", async ({ page }) => {
  await page.goto("/synthetic-1/complaints");
  await page.getByLabel("Next page").click();
  await expect(page.getByText(/Version 1 does/)).toBeVisible();
  await page.getByLabel("Problem", { exact: true }).selectOption("C");
  await page.getByRole("searchbox").fill("two pulses");
  await page.getByText(/Manually linked/).click();
  await expect(
    page.getByText("Overlapping detector", { exact: true }),
  ).toBeVisible();
  await page.getByRole("navigation").getByText("Standings").click();
  await page.getByRole("button", { name: "Ada" }).click();
  await expect(page.getByText(/First AC s6/)).toBeVisible();
  await page.getByLabel("Board", { exact: true }).selectOption("correction-1");
  await expect(page.getByText(/First AC s4/)).toBeVisible();
  await expect(page.getByText("+1 · Direct")).toBeVisible();
});
test("simulation lifecycle hides impact for invalid proposals", async ({
  page,
}) => {
  await page.goto(detail);
  await page.getByText("Open simulator").click();
  const run = page.getByRole("button", { name: "Run simulation" });
  await run.click();
  await expect(page.getByText(/2 verdicts changed/)).toBeVisible();
  for (const id of ["partial", "duplicate", "stale"]) {
    await page.getByLabel("Proposal", { exact: true }).selectOption(id);
    await expect(run).toBeDisabled();
    await expect(page.getByText("Private trial impact")).toHaveCount(0);
  }
  await page.getByLabel("Proposal", { exact: true }).selectOption("identical");
  await run.click();
  await expect(page.getByText(/0 verdicts changed/)).toBeVisible();
  await page.getByLabel("Incident", { exact: true }).selectOption("inc-003");
  await expect(page.getByText(/Blocked · ambiguous statement/)).toBeVisible();
});
test("phone navigation, themes, persistence and empty state", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/practice/overview");
  await expect(page.getByText("No open incidents")).toBeVisible();
  await page.getByLabel("Open menu").click();
  await page.getByLabel("dark theme").click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByLabel("Open menu").click();
  await page.getByLabel("light theme").click();
  await page.getByRole("navigation").getByText("Standings").click();
  await expect(page.getByText("No ranked participants")).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});
test("last reliable observation remains visible on failure and retry", async ({
  page,
}) => {
  await page.goto("/synthetic-1/overview");
  await expect(
    page.getByRole("heading", { name: "Logic Sprint" }),
  ).toBeVisible();
  await page.route("**/synthetic-1/overview", (route) => route.abort());
  await expect(page.getByText(/Connection lost/)).toBeVisible({
    timeout: 7000,
  });
  await expect(
    page.getByRole("heading", { name: "Logic Sprint" }),
  ).toBeVisible();
  await page.unroute("**/synthetic-1/overview");
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByText(/Connection lost/)).toHaveCount(0);
});
test("unavailable evidence can be retried, responsive pages fit", async ({
  page,
}) => {
  await page.route("**/inc-001/evidence", (route) => route.abort());
  await page.goto(detail);
  await expect(page.getByText("Unable to load data")).toBeVisible();
  await page.unroute("**/inc-001/evidence");
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByText("Timing diagram")).toBeVisible();
  for (const [width, height] of [
    [390, 844],
    [768, 1024],
    [1280, 800],
    [1440, 900],
    [1920, 1080],
  ]) {
    await page.setViewportSize({ width, height });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
  }
});

test("never substitutes an unknown proposal or keeps results across contexts", async ({
  page,
}) => {
  await page.goto("/synthetic-1/simulator?incident=inc-001&proposal=unknown");
  await expect(page.getByText(/Proposal unavailable/)).toBeVisible();
  await expect(page.getByText("Run simulation")).toHaveCount(0);
  await page.getByText("Show available proposals").click();
  await page.getByText("Run simulation").click();
  await expect(page.getByText("Private trial impact")).toBeVisible();
  await page.getByLabel("Incident", { exact: true }).selectOption("inc-003");
  await expect(page.getByText(/Blocked · ambiguous/)).toBeVisible();
  await expect(page.getByText("Private trial impact")).toHaveCount(0);
  await page.getByLabel("Contest", { exact: true }).selectOption("regional");
  await expect(
    page.getByRole("heading", { name: "Circuit Regional" }),
  ).toBeVisible();
  await page.getByRole("navigation").getByText("Simulator").click();
  await expect(page.getByText("Run simulation")).toBeVisible();
  await expect(page.getByText("Private trial impact")).toHaveCount(0);
});

test("rejects a mismatched evidence response and recovers on retry", async ({
  page,
}) => {
  await page.route(
    "**/inc-001/evidence",
    async (route) => {
      const response = await route.fetch();
      const data = await response.json();
      data.snapshot.snapshot = "0".repeat(64);
      await route.fulfill({ response, json: data });
    },
    { times: 1 },
  );
  await page.goto(detail);
  await expect(page.getByText(/Snapshot changed/)).toBeVisible();
  await expect(page.getByText("Open simulator")).toHaveCount(0);
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByText("Timing diagram")).toBeVisible();
});
test("a late preview never replaces a new selection", async ({ page }) => {
  let release!: () => void;
  const wait = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/inc-001/simulations", async (route) => {
    const response = await route.fetch();
    await wait;
    await route.fulfill({ response });
  });
  await page.goto("/synthetic-1/simulator");
  const request = page.waitForRequest("**/inc-001/simulations");
  await page.getByText("Run simulation").click();
  await request;
  await page.getByLabel("Proposal", { exact: true }).selectOption("partial");
  const response = page.waitForResponse("**/inc-001/simulations");
  release();
  await response;
  await expect(page.getByText(/Blocked · missing candidate/)).toBeVisible();
  await expect(page.getByText("Private trial impact")).toHaveCount(0);
});
