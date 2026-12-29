import { expect, test } from "@playwright/test";
import { cvFile, newEmail, signUp } from "./helpers";

test("a student gets scores after checking the skills we found", async ({ page }) => {
  await signUp(page, newEmail("scores"));
  await expect(page).toHaveURL("/profile");
  await page.getByRole("link", { name: "Scores" }).click();
  await expect(page.getByText("Finish your profile first")).toBeVisible();
  await page.getByRole("link", { name: "Finish my profile" }).click();

  await page.getByRole("button", { name: "Connect GitHub" }).click();
  await expect(page.getByText("Connected as ayesha-khan")).toBeVisible();
  await page.getByLabel("Choose your CV").setInputFiles(
    cvFile([
      "Ayesha Khan, final year student of computer science in Lahore, Pakistan",
      "Built a hostel booking system in Python for 240 residents",
      "Built REST APIs for bookings and fines in the hostel project",
      "Skills: Docker, PHP",
    ]),
  );
  await expect(page.getByRole("heading", { name: "Your profile is complete" })).toBeVisible();
  await page.getByLabel("LeetCode username").fill("ayesha_k");
  await page.getByRole("button", { name: "Save" }).click();
  await page.getByRole("button", { name: "Backend developer" }).click();
  await expect(page.getByRole("button", { name: "Backend developer" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("link", { name: "Open my scores" }).click();

  await page.getByRole("button", { name: "Evaluate my skills" }).click();
  await expect(page.getByRole("heading", { name: "We are reading your work" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Check the skills we found" })).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("big-data-dump")).toBeVisible();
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

  await page.getByRole("button", { name: "Check my work again" }).click();
  await expect(page.getByRole("button", { name: "Keep PHP" })).toBeVisible({ timeout: 15_000 });
});
