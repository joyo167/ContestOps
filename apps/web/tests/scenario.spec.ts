import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const path = "/synthetic-1/simulator?mode=custom";
const verdict = (page: Page, id: string) =>
  page.getByLabel("Hypothetical verdict for " + id, { exact: true });
const run = (page: Page) =>
  page.getByRole("button", { name: "Run simulation" });
const impact = (page: Page) =>
  page.getByRole("region", { name: "Simulation results" });
async function save(page: Page, name: string) {
  await page.getByLabel("Scenario name").fill(name);
  await page.getByText("Save scenario", { exact: true }).click();
  await expect(page.getByText("Saved in this tab only.")).toBeVisible();
}

test("four Logic Sprint boards, repeats and scoped session comparisons", async ({
  page,
}) => {
  await page.goto("/synthetic-1/simulator");
  await page.getByRole("button", { name: "Custom Scenario" }).click();
  const s4 = verdict(page, "s4"),
    s5 = verdict(page, "s5");
  const board = page.locator(".impact tbody");
  await s4.selectOption("AC");
  await save(page, "Early Ada");
  await run(page).click();
  await expect(board.locator("tr").first().locator("b")).toHaveText([
    "1",
    "2",
    "30",
  ]);
  await expect(board.locator("tr").nth(1)).toContainText("Indirect");
  await run(page).click();
  await expect(impact(page)).toContainText(
    "Identical inputs produced identical results.",
  );
  await page.getByLabel("Restore s4").click();
  await expect(impact(page)).toHaveCount(0);
  await expect(page.getByText(/Previous results outdated/)).toBeVisible();
  await s5.selectOption("WA");
  await save(page, "Ben reversal");
  await run(page).click();
  await expect(board.locator("tr").nth(1).locator("b")).toHaveText([
    "2",
    "1",
    "12",
  ]);
  await page.getByLabel("Compare with").selectOption("Early Ada");
  await expect(impact(page)).toHaveCount(0);
  await run(page).click();
  await expect(impact(page)).toContainText("0 rank movements");
  await expect(
    board.locator("tr").first().locator(".pair").last(),
  ).toContainText("3070");
  await page.getByLabel("Compare with").selectOption("");
  await s4.selectOption("AC");
  await run(page).click();
  await expect(board.locator("b")).toHaveText([
    "1",
    "2",
    "30",
    "2",
    "1",
    "12",
    "3",
    "1",
    "15",
  ]);
  await page.getByText("Reset to baseline").click();
  await expect(s4).toHaveValue("WA");
  await expect(s5).toHaveValue("AC");
  await run(page).click();
  await expect(impact(page)).toContainText("0 verdicts changed");
  await expect(board.locator("b")).toHaveText([
    "1",
    "2",
    "42",
    "2",
    "2",
    "70",
    "3",
    "1",
    "15",
  ]);
  await page.reload();
  await page.getByLabel("Load scenario").selectOption("Early Ada");
  await expect(s4).toHaveValue("AC");
  await page.getByLabel("Delete scenario").click();
  await expect(page.getByLabel("Load scenario").locator("option")).toHaveCount(
    2,
  );
  await page.getByLabel("Problem", { exact: true }).selectOption("A");
  await expect(page.getByText(/Blocked · Missing trace/)).toBeVisible();
  await expect(run(page)).toBeDisabled();
  await expect(page.getByLabel("Load scenario")).toHaveCount(0);
});

test("real pending state, failure recovery and no duplicate request", async ({
  page,
}) => {
  await page.goto(path);
  await verdict(page, "s5").selectOption("WA");
  let release!: () => void;
  const wait = new Promise<void>((resolve) => (release = resolve));
  await page.route(
    "**/inc-001/scenarios",
    async (route) => {
      await wait;
      await route.fulfill({
        status: 503,
        json: {
          message: "Temporary outage",
          code: "database_unavailable",
          request_id: "test",
        },
      });
    },
    { times: 1 },
  );
  await run(page).click();
  const pending = page.getByRole("button", { name: "Calculating…" });
  await expect(pending).toBeDisabled();
  await expect(verdict(page, "s5")).toBeDisabled();
  release();
  await expect(page.getByRole("alert")).toContainText("Temporary outage");
  await expect(verdict(page, "s5")).toHaveValue("WA");
  await run(page).click();
  await expect(impact(page)).toContainText("1 verdict changed");
});

test("regional bulk changes, membership and global ranking across pages", async ({
  page,
}) => {
  await page.goto(path);
  await page.getByLabel("Contest", { exact: true }).selectOption("regional");
  await page.getByLabel("Find submissions").fill("Team-159");
  await page.getByRole("checkbox", { name: /Select r/ }).check();
  await page.getByText("Set WA", { exact: true }).click();
  await page.getByLabel("Find submissions").fill("r1198");
  await page.getByRole("checkbox", { name: /Select r/ }).check();
  await page.getByText("Set AC", { exact: true }).click();
  await run(page).click();
  await expect(impact(page)).toContainText(
    "Entrants Team-160 · Departures Team-159",
  );
  await page.getByLabel("Next standings").click();
  await expect(
    page.locator(".impact tbody tr").first().locator("b").first(),
  ).toHaveText("13");
  await page.getByLabel("Impact filter").selectOption("Entrants");
  await expect(page.locator(".impact tbody tr")).toHaveCount(1);
  await expect(page.locator(".impact tbody tr")).toContainText("Team-160");
  await page.getByLabel("Impact filter").selectOption("Departures");
  await expect(page.locator(".impact tbody tr")).toContainText("Team-159");
  await page.getByText("Clear edits").click();
  await expect(impact(page)).toHaveCount(0);
  await page.getByLabel("Find submissions").fill("");
  await page.getByLabel("Original verdict").selectOption("WA");
  await page.getByRole("checkbox", { name: /Select all/ }).check();
  await page.getByText("Set AC", { exact: true }).click();
  await run(page).click();
  await page.getByLabel("Impact filter").selectOption("Top-100 changes");
  await expect(page.locator(".impact tbody tr").first()).toBeVisible();
  await page.getByLabel("Impact filter").selectOption("Indirectly affected");
  await expect(page.locator(".impact tbody tr").first()).toContainText(
    "Indirect",
  );
});

for (const colorScheme of ["light", "dark"] as const)
  test("custom keyboard, reflow and axe " + colorScheme, async ({ page }) => {
    await page.emulateMedia({ colorScheme, reducedMotion: "reduce" });
    await page.goto(path);
    await page.getByLabel("Select s4").focus();
    await page.keyboard.press("Space");
    await page.getByLabel("Select s7").check();
    await page.getByText("Set AC", { exact: true }).click();
    await save(page, "Test acceptance");
    await run(page).click();
    await expect(impact(page)).toBeFocused();
    await expect(impact(page)).toContainText("2 verdicts changed");
    for (const width of [320, 390, 640, 1280]) {
      await page.setViewportSize({ width, height: 800 });
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(width);
    }
    const audit = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(
      audit.violations.map((v) => [
        v.id,
        v.nodes.map((n) => [n.target, n.failureSummary]),
      ]),
    ).toEqual([]);
  });
