import { readdirSync, readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { checkedCompany, postJob, studentWith } from "./helpers";

test("a student sees what a company decided", async ({ browser }) => {
  const name = `Ravi Works ${Date.now()}`;
  const company = await checkedCompany(browser, name);
  await postJob(company.page, "Python associate", "You need Python. Fresh graduates are welcome.");
  const page = await studentWith(browser, "Ayesha Khan", { Python: 78, Docker: 6 });
  await page.goto("/jobs");
  await page.getByRole("link", { name: new RegExp(name) }).first().click();
  await page.getByRole("button", { name: "Apply with my scores" }).click();
  await expect(page.getByText(/applied/i).first()).toBeVisible();
  await expect(page.getByRole("link", { name: "Updates", exact: true })).toBeVisible();

  await company.page.goto("/company/candidates");
  await company.page.getByRole("button", { name: /^Shortlist/ }).first().click();
  await expect(company.page.getByText(/shortlisted/i).first()).toBeVisible();

  await page.goto("/home");
  await page.getByRole("link", { name: "Updates 1 new" }).click();
  await expect(page.getByText(`${name} shortlisted you`)).toBeVisible();
  await expect(page.getByText("Your first scores: 2 skills")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.getByRole("button", { name: "Mark all as read" }).click();
  await expect(page.getByText("You have seen everything.")).toBeVisible();
  await page.getByRole("link", { name: "Scores", exact: true }).click();
  await expect(page.getByText(`${name} shortlisted you`)).toBeHidden();
});

test("a student shares a page with scores, and stops it", async ({ browser }) => {
  const page = await studentWith(browser, "Hamza Ali", { Python: 78, React: 60, Docker: 6 });
  await page.context().grantPermissions(["clipboard-read", "clipboard-write"], { origin: "http://localhost:3009" });
  await page.goto("/profile");
  await page.getByRole("link", { name: "Share profile" }).click();
  await expect(page.getByRole("heading", { name: "Share your skill profile" })).toBeVisible();
  await page.getByRole("switch", { name: "Skills that need proof" }).click();
  await page.getByRole("button", { name: "Copy link" }).click();
  await expect(page.getByText("Link copied.")).toBeVisible();
  const link = await page.evaluate(() => navigator.clipboard.readText());
  await expect(page.getByLabel("Your link")).toHaveValue(link);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.emulateMedia({ media: "print" });
  await expect(page.getByRole("heading", { name: "Hamza Ali" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Save as PDF" })).toBeHidden();
  await page.emulateMedia({ media: "screen" });

  // Someone else, without an account.
  const visitor = await (await browser.newContext()).newPage();
  await visitor.goto(link);
  await expect(visitor.getByRole("heading", { name: "Hamza Ali" })).toBeVisible();
  await expect(visitor.getByText("Python", { exact: true })).toBeVisible();
  await expect(visitor.getByText("Docker", { exact: true })).toBeHidden();
  await expect(visitor.locator('meta[name="robots"]')).toHaveAttribute("content", /noindex/);

  await page.getByRole("button", { name: "Stop sharing" }).click();
  await expect(page.getByText("The link does not work any more.")).toBeVisible();
  await visitor.reload();
  await expect(visitor.getByRole("heading", { name: "This page is not shared any more" })).toBeVisible();
});

test("every signed-in page renews the session", () => {
  const proxy = readFileSync("src/proxy.ts", "utf8");
  for (const folder of readdirSync("src/app/(signed-in)", { withFileTypes: true })) {
    if (folder.isDirectory()) expect(proxy).toMatch(new RegExp(`"/${folder.name}(/:path\\*)?"`));
  }
});
