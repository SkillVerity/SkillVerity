import { expect, test } from "@playwright/test";
import { completeProfile, createAdmin, getScores, newEmail, signIn, signUp } from "./helpers";

test("a checked company posts a job and a student sees how it fits", async ({ page, browser }) => {
  test.setTimeout(90_000);
  const open = async () => (await browser.newContext({ baseURL: "http://localhost:3009" })).newPage();
  const name = `Northline ${Date.now()}`;

  const company = await open();
  await signUp(company, newEmail("sana", "northline.example"), { company: true, name: "Sana Malik" });
  await company.getByLabel("Company name").fill(name);
  await company.getByRole("textbox", { name: "Website" }).fill("northline.example");
  await company.getByLabel("SECP registration number").fill("0000000");
  await company.getByLabel("City").fill("Lahore");
  await company.getByRole("button", { name: "Send for checking" }).click();
  await expect(company.getByRole("heading", { name: `We are checking ${name}` })).toBeVisible();
  await company.goto("/company/jobs");
  await expect(company).toHaveURL("/company");

  const admin = await open();
  const adminEmail = newEmail("admin");
  await createAdmin(admin, adminEmail);
  await signIn(admin, adminEmail);
  const decision = admin.getByRole("form", { name: `Decision for ${name}` });
  await decision.getByRole("button", { name: "Approve" }).click();
  await expect(decision).toBeHidden();
  await admin.getByLabel("Name").fill("Lahore Code Sprint");
  await admin.getByLabel("Organiser").fill("Ravi Tech Hub");
  await admin.getByLabel("Place").fill("Lahore");
  await admin.getByLabel("Link").fill("sprint.example");
  await admin.getByLabel("Closing date").fill("2099-01-05");
  await admin.getByRole("button", { name: "Add opportunity" }).click();
  await expect(admin.getByText("Enter a full link that starts with https://.")).toBeVisible();
  await expect(admin.getByLabel("Name")).toHaveValue("Lahore Code Sprint");
  await admin.getByLabel("Link").fill("https://sprint.example");
  await admin.getByRole("button", { name: "Add opportunity" }).click();
  await expect(admin.getByRole("button", { name: "Remove Lahore Code Sprint" })).toBeVisible();

  await company.goto("/company/jobs");
  await company.getByRole("link", { name: "Post a job" }).click();
  await company.getByLabel("Job title").fill("Junior backend developer");
  await company
    .getByRole("textbox", { name: "Job ad" })
    .fill("You will write Python and build REST APIs.\nDocker and Redis are a plus.\nFresh graduates are welcome.");
  await company.getByRole("button", { name: "Find skills" }).click();
  await expect(company.getByRole("group", { name: "Python" }).getByRole("button", { name: "Required" })).toHaveAttribute("aria-pressed", "true");
  await company.getByRole("group", { name: "Redis" }).getByRole("button", { name: "Leave out" }).click();
  await company.getByRole("button", { name: "Publish job" }).click();
  await expect(company.getByText("Say where to apply")).toBeVisible();
  await company.getByLabel("Where to apply").fill("jobs@northline.example");
  await company.getByRole("button", { name: "Publish job" }).click();
  await expect(company).toHaveURL("/company/jobs");
  await expect(company.getByText("Required: Python, REST APIs. Preferred: Docker")).toBeVisible();

  await signUp(page, newEmail("jobs"));
  await completeProfile(page);
  await page.goto("/jobs");
  await page.getByRole("link", { name: "Go to my scores" }).click();
  await getScores(page);
  await page.goto("/profile");
  await page.getByLabel("Your city").fill("Lahore");
  await page.getByRole("button", { name: "Save details" }).click();
  await expect(page.getByText("Saved.")).toBeVisible();

  await page.getByRole("link", { name: "Jobs", exact: true }).click();
  // Nothing is proven yet: 0 of 55, 0 of 20, then 10 for experience, 10 for education and 5 for the same city.
  const row = page.getByRole("link", { name: new RegExp(name) });
  await expect(row).toContainText("25%");
  await expect(row).toContainText("Missing Python, REST APIs, Docker");
  await row.click();
  await expect(page.getByRole("heading", { name: "How the 25% adds up" })).toBeVisible();
  await expect(page.getByText("Same city")).toBeVisible();
  await expect(page.getByRole("link", { name: "Apply by email" })).toHaveAttribute("href", "mailto:jobs@northline.example");

  await page.goto("/jobs/check");
  await page.getByLabel("Job ad").fill("Remote role. You know Python. 3+ years of experience.");
  await page.getByRole("button", { name: "Check this ad" }).click();
  await expect(page.getByText("Asks for 3 years")).toBeVisible();
  await expect(page.getByRole("heading", { name: "How the 39% adds up" })).toBeVisible();

  await page.getByRole("link", { name: "Opportunities" }).click();
  await expect(page.getByRole("link", { name: "Open Lahore Code Sprint" })).toHaveAttribute("href", "https://sprint.example");

  await company.getByRole("button", { name: /Close Junior backend developer/ }).click();
  await expect(company.getByText("Closed")).toBeVisible();
  await page.goto("/jobs");
  await expect(page.getByRole("link", { name: new RegExp(name) })).toHaveCount(0);
});

test("job pages are closed to people who should not see them", async ({ page }) => {
  for (const path of ["/jobs", "/jobs/check", "/opportunities", "/company/jobs", "/company/jobs/new"]) {
    await page.goto(path);
    await expect(page).toHaveURL("/sign-in");
  }
  await signUp(page, newEmail("student"));
  await page.goto("/company/jobs");
  await expect(page).toHaveURL("/profile");
  await page.goto("/jobs/not-a-job");
  await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
});
