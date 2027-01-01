import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";
test.use({ trace: "off" });
test("scoped replay, live data, evidence, incident and recovery", async ({
  page: p,
  browserName,
}) => {
  test.setTimeout(115000);
  const click = (name: string) =>
    p.getByRole("button", { name, exact: true }).click();
  const accounts = JSON.parse(
    readFileSync("../../.cache/contestops_test-accounts.json", "utf8"),
  );
  await p.goto("/operations?view=monitor");
  await p.getByLabel("Account", { exact: true }).fill("director");
  await p.getByLabel("Password", { exact: true }).fill(accounts.director);
  await click("Sign in");
  await expect(p.getByRole("heading", { name: "Live Monitor" })).toBeVisible();
  const prepare = p.getByRole("button", { name: "Prepare replay" });
  const setup = p.getByText("Replay setup", { exact: true });
  await expect(prepare.or(setup)).toBeVisible();
  if (await prepare.isVisible()) await prepare.click();
  else {
    await setup.click();
    await click("Restart replay");
  }
  const clock = p.locator(".clock");
  await expect(clock).toContainText("Paused", { timeout: 15000 });
  await click("Step");
  await expect(p.locator(".freshness")).toContainText("1 delivery");
  await p.getByLabel("Replay speed").selectOption("60");
  await click("Resume");
  await expect(clock).toContainText("Playing");
  await click("Pause");
  await expect(clock).toContainText("Paused");
  await click("Resume");
  await click("Pause");
  await click("+25 min");
  await expect(
    p.getByText("Wrong-answer increase", { exact: true }),
  ).toBeVisible();
  await p.getByLabel("Monitor problem").selectOption("A");
  await expect(p.locator(".lineTitle h2").first()).toContainText("Problem A");
  await p.getByLabel("Monitor problem").selectOption("C");
  for (const index of ["1", "2", "3", "4", "0"]) {
    await p.getByLabel("Chart metric").selectOption(index);
    const first = p.locator(".targets button").first();
    await first.focus();
    await expect(p.locator(".cursorRead")).toContainText("00:00");
  }
  await p.keyboard.press("Enter");
  await expect(p.getByRole("dialog")).toContainText("submission");
  await click("Close");
  const capture = async (name: string) => {
    if (browserName === "chromium")
      await p.screenshot({
        path: "../../artifacts/monitor/" + name + ".png",
        fullPage: true,
      });
  };
  const scan = async () => {
    const audit = await new AxeBuilder({ page: p })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect
      .soft(
        audit.violations.map((v) => [
          v.id,
          v.nodes.map((n) => [n.target, n.failureSummary]).slice(0, 3),
        ]),
      )
      .toEqual([]);
  };
  await p.locator(".targets button").nth(11).focus();
  for (const theme of ["light", "dark"]) {
    await p.locator(".account summary").click();
    await click(theme + " theme");
    await p.locator(".account summary").click();
    await p.mouse.move(0, 0);
    await capture(theme);
    await scan();
  }
  await click("Statistical analysis");
  await expect(
    p.getByRole("region", { name: "Window statistics" }),
  ).toBeVisible();
  await capture("analysis");
  await p.getByText("Wrong-answer increase", { exact: true }).click();
  await click("Supporting events");
  await expect(p.getByRole("dialog")).toContainText("verdict");
  const sourceBox = await p.getByRole("dialog").boundingBox();
  expect(sourceBox?.width).toBeGreaterThan(900);
  await scan();
  await capture("events");
  await click("Close");
  await capture("investigation");
  await scan();
  await click("Acknowledge");
  await expect(p.getByText("Acknowledged", { exact: true })).toBeVisible();
  await click("Create incident");
  await expect(p.getByText(/Linked incident/)).toBeVisible();
  await click("+25 min");
  await expect(p.locator(".trail")).toContainText("Recovered");
  await capture("recovered");
  await p.setViewportSize({ width: 390, height: 844 });
  await click("Overview");
  await p.getByLabel("Time range").selectOption("600");
  await expect(p.locator(".targets button").first()).toBeVisible();
  expect(
    await p.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await capture("mobile");
  await click("Incident Center");
  await expect(p.getByText(/Synthetic signal/).first()).toBeVisible();
  await click("Live Monitor");
  await setup.click();
  await click("Restart replay");
  await expect(clock).toContainText("00:00", { timeout: 15000 });
  await click("+25 min");
  await p.getByText("Wrong-answer increase", { exact: true }).click();
  await p.getByLabel("Existing incident").selectOption({ index: 1 });
  await click("Link incident");
  await expect(p.getByText(/Linked incident/)).toBeVisible();
});
