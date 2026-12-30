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
