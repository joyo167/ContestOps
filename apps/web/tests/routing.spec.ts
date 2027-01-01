import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";
test.use({ trace: "off" });
test("director inbox, isolated predictions and manual corrections", async ({
  page: p,
  browserName,
}) => {
  test.setTimeout(100000);
  p.setDefaultTimeout(12000);
  const click = (name: string) =>
    p.getByRole("button", { name, exact: true }).click();
  const check = async (name: string) => {
    await p.evaluate(() => document.fonts.ready);
    await p.evaluate(() => window.scrollTo(0, 0));
    if (browserName === "chromium")
      await p.screenshot({
        path: "../../artifacts/routing/screens/" + name + ".png",
        fullPage: true,
      });
    const audit = await new AxeBuilder({ page: p })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect
      .soft(
        audit.violations.map((v) => [
          v.id,
          v.nodes.slice(0, 3).map((n) => [n.target, n.failureSummary]),
        ]),
      )
      .toEqual([]);
  };
  const accounts = JSON.parse(
    readFileSync("../../.cache/contestops_test-accounts.json", "utf8"),
  );
  await p.goto("/operations?view=routing");
  await p.getByLabel("Account", { exact: true }).fill("director");
  await p.getByLabel("Password", { exact: true }).fill(accounts.director);
  await click("Sign in");
  await expect(
    p.getByText("Complaint Intelligence", { exact: true }),
  ).toBeVisible();
  const search = p.getByLabel("Search complaints");
  await expect(search).toBeVisible();
  await click("Next complaints");
  await click("Previous complaints");
  await search.fill("Run still pending");
  await expect(p.locator(".routeDetail h2")).toHaveText("Run still pending");
  await expect(p.locator(".routeDetail > .estimate h3")).toContainText(
    "Execution",
    { timeout: 15000 },
  );
  await search.fill("");
  for (const theme of ["light", "dark"]) {
    await p.locator(".account summary").click();
    await click(theme + " theme");
    await p.locator(".account summary").click();
    await check("inbox-" + theme);
  }
  await p.setViewportSize({ width: 390, height: 844 });
  expect(
    await p.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await check("mobile");
  await p.setViewportSize({ width: 1280, height: 850 });
  await click("Try a complaint");
  const input = p.getByRole("textbox", { name: "Synthetic complaint" });
  const result = p.locator(".playground .estimate h3").first();
  await input.fill("submission pending in worker queue");
  await click("Predict route");
  await expect(result).toContainText("Execution");
  await expect(p.locator(".playground .estimate")).toHaveCount(2);
  await check("try");
  await input.fill("login failed password reset account");
  await expect(result).toHaveCount(0);
  await click("Predict route");
  await expect(result).toContainText("Access");
  await input.fill("zzq qzfx");
  await click("Predict route");
  await expect(result).toHaveText("Insufficient input");
  await click("Model evaluation");
  await p.getByLabel("Evaluation partition").selectOption("validation");
  await expect(
    p.getByRole("region", { name: "Confusion matrix" }),
  ).toBeVisible();
  await check("evaluation");
  await click("Triage inbox");
  await search.fill("Run still pending");
  await click("Accept suggestion");
  await expect(p.locator(".routeDetail")).toContainText("Reviewed · Execution");
  await p.getByLabel("Manual category").selectOption("Verdict");
  await click("Correct category");
  await expect(p.locator(".routeDetail")).toContainText("Reviewed · Verdict");
  await click("Mark for manual review");
  await expect(p.locator(".routeDetail")).toContainText(
    "Deferred for manual review",
  );
  await click("Reclassify");
  await p.getByText(/Classification history/).click();
  await expect(p.locator(".routeDetail article").last()).toContainText(
    "Worker",
    { timeout: 12000 },
  );
});
