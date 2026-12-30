import { expect, test } from "@playwright/test";
import { completeProfile, getScores, newEmail, signUp } from "./helpers";

test("a student gets scores after checking the skills we found", async ({ page }) => {
  await signUp(page, newEmail("scores"));
  await expect(page).toHaveURL("/home");
  await page.goto("/profile");
  await expect(page.getByRole("heading", { name: "No scores yet" })).toBeVisible();
  await page.getByRole("link", { name: "Finish my profile" }).click();
  await completeProfile(page);

  await page.getByRole("button", { name: "Evaluate my skills" }).click();
  await expect(page.getByRole("heading", { name: "We are reading your work" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Check what we found" })).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("We read 3 public projects on the GitHub account ayesha-khan.")).toBeVisible();
  await page.getByRole("button", { name: "Remove PHP" }).click();
  await expect(page.getByRole("button", { name: "Keep PHP" })).toBeVisible();
  await page.getByRole("button", { name: "Score my skills" }).click();

  await expect(page.getByRole("heading", { name: "Skill scores" })).toBeVisible();
  await expect(page.locator("summary").filter({ hasText: "PHP" })).toHaveCount(0);
  // Python: 50 x 0.4 + 50 x 0.32 x 75% + 20 x 0.45 = 41. The goal needs four skills: (41 + 37 + 20 + 6) / 4 = 26.
  const python = page.locator("details").filter({ hasText: "Python" }).first();
  await expect(python.getByText("Needs proof, 41")).toBeVisible();
  await expect(page.getByText("26", { exact: true })).toBeVisible();
  await python.locator("summary").click();
  await expect(python.getByText("32 of 50 points")).toBeVisible();
  await expect(python.getByText("hostel-booking")).toBeVisible();

  await expect(page.getByText("5 commits to hostel-booking")).toBeVisible();
  await expect(page.getByText("12 commits", { exact: true })).toBeVisible();

  await page.getByRole("link", { name: "Home", exact: true }).click();
  await expect(page.getByText("You have proven 0 of the 4 skills a backend developer needs. Python is next.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Prove Python" })).toBeVisible();
  await page.goto("/settings");
  await page.getByRole("button", { name: "Use a different GitHub account" }).click();
  await expect(page.getByText("You connected another GitHub account.")).toBeVisible();
  await page.getByRole("button", { name: "Check my work again" }).click();
  await expect(page.getByRole("button", { name: "Keep PHP" })).toBeVisible({ timeout: 15_000 });
  await page.goto("/home");
  await expect(page.getByText("We found your skills.")).toBeVisible();
});

test("a student is told about the only step that is left", async ({ page }) => {
  await signUp(page, newEmail("almost"));
  await completeProfile(page, { leetcode: false });
  await expect(page.getByText("Add your LeetCode username when you want your skills evaluated.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Evaluate my skills" })).toHaveCount(0);
});

test("a student picks private projects, and can stop again", async ({ page }) => {
  await signUp(page, newEmail("private"));
  await completeProfile(page);
  await getScores(page);
  await page.goto("/profile");
  await page.getByRole("button", { name: "Choose private projects" }).click();
  await expect(page).toHaveURL("/profile");
  await expect(page.getByText("You allowed private projects.")).toBeVisible();
  await page.getByRole("button", { name: "Check my work again" }).first().click();
  await page.getByRole("button", { name: "Score my skills" }).click({ timeout: 15_000 });
  const docker = page.locator("details").filter({ hasText: "Docker" }).first();
  await docker.locator("summary").click();
  await expect(docker.getByText("secret-shop (private)")).toBeVisible();
  await expect(docker.getByText("of these points come from private projects")).toBeVisible();

  await page.getByRole("button", { name: "Stop sharing" }).click();
  await expect(page.getByText("You stopped sharing private projects.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Choose private projects" })).toBeVisible();
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/private.png`, fullPage: true });
});
