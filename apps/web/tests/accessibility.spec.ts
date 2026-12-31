import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const screens = [
  ["regional/overview", "Submission activity"],
  ["synthetic-1/incidents", "Overlapping detector"],
  ["synthetic-1/incidents/inc-001", "Timing diagram"],
  ["synthetic-1/complaints", "Manually linked"],
  ["regional/standings", "Team-"],
  ["synthetic-1/simulator", "Run simulation"],
] as const;

for (const theme of ["light", "dark"] as const) {
  for (const [path, marker] of screens) {
    test(theme + " accessibility /" + path, async ({ page, browserName }) => {
      await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
      await page.goto("/" + path);
      await expect(page.getByText(marker).first()).toBeVisible();
      if (path.endsWith("simulator")) {
        await page.getByText("Run simulation").click();
        await expect(page.getByText("Private trial impact")).toBeVisible();
      }
      await page.evaluate(() => document.fonts.ready);
      await expect(page.locator("header button.fresh")).toHaveCSS(
        "transition-duration",
        "0s",
      );
      await expect(page.locator("body")).toHaveCSS(
        "background-color",
        theme === "dark" ? "rgb(16, 17, 16)" : "rgb(245, 243, 238)",
      );
      const audit = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      await test
        .info()
        .attach("axe-summary", {
          body: JSON.stringify({
            incomplete: audit.incomplete.map((v) => v.id),
            violations: audit.violations,
          }),
          contentType: "application/json",
        });
      expect
        .soft(
          audit.violations.map((v) => [
            v.id,
            v.nodes.map((n) => [n.target, n.failureSummary]),
          ]),
        )
        .toEqual([]);
      if (!process.env.CI && path.endsWith("inc-001"))
        await page.screenshot({
          path: "../../artifacts/review/" + browserName + "-" + theme + ".png",
          fullPage: true,
        });
      for (const width of [640, 320]) {
        await page.setViewportSize({ width, height: 600 });
        expect
          .soft(
            await page.evaluate(() => document.documentElement.scrollWidth),
            path + " reflow",
          )
          .toBe(width);
      }
    });
  }
}
test("keyboard waveform, alternative table and menu focus", async ({
  page,
}) => {
  await page.goto("/synthetic-1/incidents/inc-001");
  const second = page.getByRole("button", { name: "Inspect clock 2" });
  await second.focus();
  await page.keyboard.press("Space");
  await expect(second).toHaveAttribute("aria-pressed", "true");
  await page.keyboard.press("Tab");
  await expect(page.getByText("CLK 3")).toBeVisible();
  await page.getByText(/Clock values/).click();
  await expect(
    page.getByRole("row", { name: "Observed 0 0 1 0 0" }),
  ).toBeVisible();
  await page.setViewportSize({ width: 320, height: 640 });
  await page.getByLabel("Open menu").click();
  await expect(page.getByLabel("Close menu")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.getByLabel("Open menu")).toBeFocused();
});
