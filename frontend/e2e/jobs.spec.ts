import { expect, test } from "@playwright/test";
import { checkedCompany, completeProfile, createAdmin, getScores, newEmail, postJob, signIn, signUp, studentWith } from "./helpers";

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
  await admin.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Companies" }).click();
  await admin.getByRole("link", { name: new RegExp(name) }).click();
  const decision = admin.getByRole("form", { name: `Decision for ${name}` });
  await decision.getByRole("button", { name: "Verify" }).click();
  await expect(decision).toBeHidden();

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
  await expect(company).toHaveURL("/company/jobs");
  await expect(company.getByText("Needs Python and REST APIs. Docker is a plus")).toBeVisible();

  await signUp(page, newEmail("jobs"));
  await completeProfile(page);
  await page.goto("/jobs");
  await page.getByRole("link", { name: "Get my scores" }).click();
  await getScores(page);
  await page.goto("/settings");
  await page.getByLabel("City").fill("Lahore");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Saved.")).toBeVisible();

  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Jobs" }).click();
  // Nothing is proven yet: 0 of 55, 0 of 20, then 10 for experience, 10 for education and 5 for the same city.
  const row = page.getByRole("link", { name: new RegExp(name) });
  await expect(row).toContainText("25%");
  await expect(row).toContainText("Missing Python, REST APIs, Docker");
  await row.click();
  await expect(page.getByRole("heading", { name: "How the 25% adds up" })).toBeVisible();
  await expect(page.getByText("Same city")).toBeVisible();
  await page.getByRole("button", { name: "Apply with my scores" }).click();
  await expect(page).toHaveURL("/jobs/applications");
  await expect(page.getByText("You applied", { exact: true })).toBeVisible();

  await page.goto("/jobs/check");
  await page.getByLabel("Job ad").fill("Remote role. You know Python. 3+ years of experience.");
  await page.getByRole("button", { name: "Check this ad" }).click();
  await expect(page.getByText("Asks for 3 years")).toBeVisible();
  await expect(page.getByRole("heading", { name: "How the 39% adds up" })).toBeVisible();

  await company.getByRole("button", { name: /Close Junior backend developer/ }).click();
  await expect(company.getByText(/Posted .*, closed/)).toBeVisible();
  await page.goto("/jobs");
  await expect(page.getByRole("link", { name: new RegExp(name) })).toHaveCount(0);
});

test("job pages are closed to people who should not see them", async ({ page }) => {
  for (const path of ["/jobs", "/jobs/check", "/jobs/applications", "/opportunities", "/company/jobs", "/company/jobs/new", "/company/candidates", "/company/reports"]) {
    await page.goto(path);
    await expect(page).toHaveURL("/sign-in");
  }
  await signUp(page, newEmail("student"));
  await page.goto("/company/jobs");
  await expect(page).toHaveURL("/home");
  await page.goto("/jobs/not-a-job");
  await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
});

test("a job page shows jobs about the same kind of work", async ({ browser }) => {
  const company = await checkedCompany(browser, `Chenab Data ${Date.now()}`);
  await postJob(company.page, "Junior data analyst", "You need Python and PostgreSQL.");
  await postJob(company.page, "Business intelligence intern", "You need Python and Docker.");
  const page = await studentWith(browser, "Hina Raza", { Python: 60 });
  await page.goto("/jobs");
  await page.getByRole("link", { name: /Junior data analyst/ }).first().click();
  await expect(page.getByRole("heading", { name: "About the job" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Similar jobs" })).toHaveCount(0);

  await page.request.post("http://127.0.0.1:54329/test/embeddings");
  await page.reload();
  await expect(page.getByRole("heading", { name: "Similar jobs" })).toBeVisible();
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/similar.png`, fullPage: true });
  await page.getByRole("link", { name: /Business intelligence intern/ }).click();
  await expect(page.getByRole("heading", { name: "Business intelligence intern", level: 1 })).toBeVisible();
});
