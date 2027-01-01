import { expect, test, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";
import { randomUUID } from "node:crypto";

test.use({ trace: "off" });
const accounts = JSON.parse(
  readFileSync("../../.cache/contestops_test-accounts.json", "utf8"),
);
async function login(page: Page, user: string) {
  await page.goto("/operations");
  await page.getByLabel("Account", { exact: true }).fill(user);
  await page.getByLabel("Password", { exact: true }).fill(accounts[user]);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(
    page.getByRole("navigation", { name: "Operations" }),
  ).toBeVisible();
}
async function scan(page: Page) {
  const result = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect
    .soft(
      result.violations.map((v) => [
        v.id,
        v.nodes.map((n) => [n.target, n.failureSummary]),
      ]),
    )
    .toEqual([]);
}
function button(p: Page, name: string) {
  return p.getByRole("button", { name, exact: true });
}
async function finish(p: Page) {
  await expect(p.locator(".opNotice")).not.toContainText("Saving…");
  await expect(p.locator("fieldset")).toBeEnabled();
}
async function submit(p: Page, tag: string, attempt: string) {
  await p
    .getByRole("combobox", { name: "Problem", exact: true })
    .selectOption("C");
  await p
    .getByRole("combobox", { name: "Submission", exact: true })
    .selectOption(attempt);
  await p.getByLabel("Subject").fill("Pulse " + tag);
  await p.getByLabel("Description").fill("Check clock five <b>overlap</b>");
  await button(p, "Submit complaint").click();
  await expect(p.getByText(/Complaint received/)).toBeVisible();
  await expect(
    p.getByText("Check clock five <b>overlap</b>").first(),
  ).toBeVisible();
}
test("two receipts to assigned investigation, human decision, inbox and audit", async ({
  browser,
  browserName,
}, info) => {
  test.setTimeout(95000);
  const tag = randomUUID().slice(0, 8);
  const title = "Overlap · " + tag;
  const pages: Page[] = [];
  async function open(user: string) {
    const context = await browser.newContext({
      baseURL: "http://127.0.0.1:5174",
      reducedMotion: "reduce",
      viewport: { width: 1280, height: 850 },
    });
    const p = await context.newPage();
    pages.push(p);
    p.setDefaultTimeout(10000);
    await login(p, user);
    return p;
  }
  async function inspect(p: Page, screen: string) {
    if (browserName !== "chromium") return;
    for (const colorScheme of ["light", "dark"] as const) {
      await p.emulateMedia({ colorScheme, reducedMotion: "reduce" });
      await p.evaluate(() => window.scrollTo(0, 0));
      await p.evaluate(() => document.fonts.ready);
      await p.screenshot({
        path:
          "../../artifacts/operations/" + screen + "-" + colorScheme + ".png",
        fullPage: true,
      });
      await scan(p);
    }
    await p.setViewportSize({ width: 390, height: 844 });
    expect
      .soft(
        await p.evaluate(() => document.documentElement.scrollWidth),
        screen,
      )
      .toBeLessThanOrEqual(390);
    await p.screenshot({
      path: "../../artifacts/operations/" + screen + "-mobile.png",
      fullPage: true,
    });
    await p.setViewportSize({ width: 1280, height: 850 });
  }
  try {
    const ada = await open("ada");
    await submit(ada, tag, "s4");
    await inspect(ada, "portal");
    const ben = await open("ben");
    await expect(ben.getByText("Pulse " + tag)).toHaveCount(0);
    await submit(ben, tag, "s5");
    const director = await open("director");
    await button(director, "New incident").click();
    await director.getByLabel("Incident title").fill(title);
    await director
      .getByRole("combobox", { name: "Problem", exact: true })
      .selectOption("C");
    await button(director, "Create incident").click();
    await director.getByText(/Complaint links/).click();
    for (let i = 0; i < 2; i++) {
      const report = director
        .locator("article")
        .filter({ hasText: "Pulse " + tag })
        .nth(i);
      await report
        .getByRole("button", { name: "Link report", exact: true })
        .click();
      await expect(report.getByText("Unlink")).toBeVisible();
    }
    await director.getByLabel("Assign setter").selectOption("setter");
    await finish(director);
    await director.getByLabel("Attach evidence").selectOption("inc-001");
    await finish(director);
    await button(director, "Change state").click();
    await expect(
      director.getByText("Investigating", { exact: true }).first(),
    ).toBeVisible();
    await inspect(director, "incident");
    const setter = await open("setter");
    await setter
      .getByRole("button", { name: new RegExp(tag) })
      .first()
      .click();
    await button(setter, "Prepare investigation").click();
    await expect(setter.getByText(/4 \/ 4 candidates/)).toBeVisible({
      timeout: 12000,
    });
    await inspect(setter, "investigation");
    await setter
      .getByLabel("Correction rationale")
      .fill("Use the approved overlapping pulse fixture.");
    await button(setter, "Propose complete fixture").click();
    await button(setter, "Request simulation").click();
    await expect(button(setter, "Submit for review")).toBeVisible({
      timeout: 15000,
    });
    await button(setter, "Submit for review").click();
    await finish(setter);
    await button(director, "Review Center").click();
    await director
      .getByRole("button", { name: new RegExp(tag) })
      .first()
      .click({ timeout: 12000 });
    await expect(
      director.getByText("2 verdicts changed", { exact: false }),
    ).toBeVisible();
    await director
      .getByRole("combobox", { name: "Action", exact: true })
      .selectOption("approve");
    await director
      .getByLabel("Decision rationale")
      .fill("Reviewed all four synthetic revisions and both complete boards.");
    await button(director, "Review decision").click();
    await inspect(director, "review");
    await button(director, "Confirm decision").click();
    await expect(
      director.getByText(/Private simulation approved/),
    ).toBeVisible();
    await button(setter, "Inbox").click();
    await expect(setter.getByText("Approved · " + title)).toBeVisible({
      timeout: 12000,
    });
    await button(director, "Audit History").click();
    await director.getByLabel("Filter history").selectOption("approve");
    await expect(director.locator("summary strong").first()).toHaveText(
      "approve",
    );
    await inspect(director, "audit");
    await button(director, "System Health").click();
    await expect(director.getByText("API & database connected")).toBeVisible();
    await inspect(director, "health");
    await info.attach("journey", {
      body: "Receipt pair, investigation, calculation, approval, inbox and audit verified.",
      contentType: "text/plain",
    });
  } finally {
    for (const p of pages) await p.context().close();
  }
});

test("temporary failure retains draft and logout isolates identities", async ({
  page,
}) => {
  await login(page, "ada");
  const draft = "Private " + randomUUID().slice(0, 8);
  await page.getByLabel("Subject").fill(draft);
  await page.getByLabel("Description").fill("Check the overlapping pulse.");
  await page.route(
    "**/commands",
    async (r) =>
      r.fulfill({ status: 503, json: { message: "Temporary fault" } }),
    { times: 1 },
  );
  await button(page, "Submit complaint").click();
  await expect(page.getByRole("alert")).toHaveText("Temporary fault");
  await expect(page.getByLabel("Subject")).toHaveValue(draft);
  await button(page, "Submit complaint").click();
  await expect(page.getByText(/Complaint received/)).toBeVisible();
  await page.locator(".account summary").click();
  await button(page, "Sign out").click();
  await expect(page.getByLabel("Password")).toBeVisible();
  await expect(page.getByText(draft)).toHaveCount(0);
  await login(page, "reviewer");
  await expect(button(page, "Audit History")).toBeVisible();
  await expect(button(page, "New incident")).toHaveCount(0);
  await expect(page.getByText(draft)).toHaveCount(0);
});
