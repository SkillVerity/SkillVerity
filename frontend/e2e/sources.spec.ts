import { expect, test } from "@playwright/test";
import { checkedCompany, postJob, studentWith } from "./helpers";

test("a student finds official programmes and internships", async ({ browser }) => {
  const company = await checkedCompany(browser, `Chenab Soft ${Date.now()}`);
  await postJob(company.page, "Python intern", "You need Python. Students are welcome.");
  const page = await studentWith(browser, "Ayesha Khan", { Python: 78 });
  await page.request.post("http://127.0.0.1:54329/test/official");

  await page.goto("/jobs");
  await page.getByRole("link", { name: /^Internships/ }).click();
  await expect(page).toHaveURL("/jobs?show=internships");
  await expect(page.getByRole("link", { name: /Python intern/ }).first()).toBeVisible();

  await page.goto("/opportunities");
  await page.getByRole("button", { name: /^Scholarships/ }).click();
  await expect(page.getByRole("link", { name: /HEC scholarships/ })).toHaveAttribute("href", /hec\.gov\.pk/);
  await page.getByRole("button", { name: /^Internships/ }).click();
  await expect(page.getByRole("heading", { name: "KAUST research internships (VSRP)" })).toBeVisible();
  await page.getByRole("button", { name: /^All/ }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

test("anyone can look at jobs abroad, without an account", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Jobs abroad" })).toHaveCount(0); // Hidden while it is off.
  await page.goto("/jobs-abroad");
  await expect(page.getByRole("heading", { name: "Coming soon" })).toBeVisible();
  await page.request.post("http://127.0.0.1:54329/test/adzuna");
  await page.reload();
  await expect(page.getByRole("link", { name: "See Remote Software Developer on Adzuna" })).toHaveAttribute("href", /adzuna\.co\.uk/);
  // Adzuna asks for its name as a link on every advert, at least 116 by 23 pixels.
  const label = page.getByRole("link", { name: "Jobs by Adzuna" });
  await expect(label).toHaveAttribute("href", "https://www.adzuna.co.uk");
  const box = (await label.boundingBox())!;
  expect(box.width).toBeGreaterThanOrEqual(116);
  expect(box.height).toBeGreaterThanOrEqual(23);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.getByRole("link", { name: "Data", exact: true }).click();
  await expect(page.getByRole("heading", { name: "No jobs here right now" })).toBeVisible();
});
