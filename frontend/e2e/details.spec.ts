import { expect, test } from "@playwright/test";
import { cvFile, newEmail, signUp } from "./helpers";

test("a CV fills in the form, and the student checks it", async ({ page }) => {
  await signUp(page, newEmail("details"));
  // A person needs longer than this to pick a file, but a test can be faster than the page.
  await page.waitForLoadState("networkidle");
  await page.getByLabel("Choose your CV").setInputFiles(
    cvFile([
      "AYESHA KHAN",
      "Lahore, Pakistan, 0300 1234567, ayesha.khan@example.com",
      "Summary",
      "Final year student who likes clear code and good tests.",
      "Education",
      "BSCS, University of Lahore, 2023 to 2027",
      "Intern at Ravi Tech in 2026",
      "Skills: Python, REST API, PostgreSQL, Docker",
    ]),
  );
  await expect(page.getByRole("heading", { name: "Check your details" })).toBeVisible();
  await expect(page.getByLabel("City")).toHaveValue("Lahore");
  await expect(page.getByLabel("Phone")).toHaveValue("0300 1234567");
  await expect(page.getByLabel("Contact email")).toHaveValue("ayesha.khan@example.com");
  await expect(page.getByLabel("About", { exact: true })).toHaveValue("Final year student who likes clear code and good tests.");
  await expect(page.getByRole("button", { name: "Backend developer" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByLabel("Is it a computing degree?")).toHaveValue("yes");
  await expect(page.getByText("Docker, PostgreSQL, Python, REST APIs")).toBeVisible();

  await expect(page.getByText(/This sends the text of your CV to/)).toBeVisible();
  await page.getByRole("button", { name: /Send my CV to/ }).click();
  await expect(page.getByText("AI filled in the form. Please check every line.")).toBeVisible();
  await expect(page.getByLabel("Company")).toHaveValue("Ravi Tech");
  await expect(page.getByLabel("Years of work experience")).toHaveValue("1");

  await page.getByLabel("Phone").fill("call me");
  await page.getByRole("button", { name: "Save and continue" }).click();
  await expect(page.getByText("Check your phone number.")).toBeVisible();
  await page.getByLabel("Phone").fill("0300 7654321");
  await page.getByRole("button", { name: "Save and continue" }).click();
  await expect(page).toHaveURL("/home");
  await page.goto("/profile/details");
  await expect(page.getByLabel("Phone")).toHaveValue("0300 7654321");
  await expect(page.getByLabel("Company")).toHaveValue("Ravi Tech");
});
