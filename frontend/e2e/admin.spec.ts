import { expect, test, type Browser, type Page } from "@playwright/test";
import { createAdmin, newEmail, signIn, studentWith } from "./helpers";

const SHOTS = process.env.SHOTS;

async function openAdmin(page: Page) {
  const email = newEmail("admin");
  await createAdmin(page, email);
  await signIn(page, email);
  await expect(page).toHaveURL("/admin");
}

/** A person's row has no link role of its own, so search for the name first. */
async function findPerson(page: Page, name: string) {
  await page.goto("/admin/people");
  await page.getByLabel("Search by name or email").fill(name);
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByRole("link", { name: new RegExp(name) }).click();
}

const student = (browser: Browser, name: string) => studentWith(browser, name, { Python: 60 });

test("every admin page opens and fits a phone", async ({ page, browser }) => {
  test.setTimeout(90_000);
  await student(browser, "Bilal Ahmed");
  await openAdmin(page);
  const pages = ["", "/companies", "/people", "/sources", "/skills", "/questions", "/roadmaps", "/scoring", "/opportunities", "/opportunities/new", "/activity"];
  for (const path of pages) {
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(`/admin${path}`);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      const extra = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(extra, `/admin${path} at ${width}`).toBeLessThanOrEqual(0);
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/admin${path.replaceAll("/", "-")}-${width}.png`, fullPage: true });
    }
  }
});

test("an admin pauses an account and opens it again", async ({ page, browser }) => {
  const name = `Hina ${Date.now()}`;
  const other = await student(browser, name);
  await openAdmin(page);
  await findPerson(page, name);
  await page.getByRole("button", { name: "Pause account" }).click();
  await expect(page.getByText("Write a reason, so other admins know why.")).toBeVisible();
  await page.getByLabel("Reason").fill("Copied someone else's work");
  await page.getByRole("button", { name: "Pause account" }).click();
  await expect(page.getByRole("button", { name: "Open account again" })).toBeVisible();

  await other.goto("/jobs");
  await expect(other).toHaveURL("/paused");
  await expect(other.getByRole("heading", { name: "Your account is paused" })).toBeVisible();
  await expect(other.getByRole("button", { name: "Sign out" })).toBeVisible();

  await page.getByRole("button", { name: "Open account again" }).click();
  await expect(page.getByRole("button", { name: "Pause account" })).toBeVisible();
  await other.goto("/jobs");
  await expect(other).toHaveURL("/jobs");

  await page.goto("/admin/activity?group=admins");
  await expect(page.getByText("Paused an account").first()).toBeVisible();
  await expect(page.getByText("Copied someone else's work").first()).toBeVisible();
});

test("an admin adds, changes and takes down an opportunity", async ({ page, browser }) => {
  await openAdmin(page);
  await page.goto("/admin/opportunities");
  await page.getByRole("link", { name: "Add opportunity" }).click();
  await page.getByLabel("Name").fill("Lahore Code Sprint");
  await page.getByLabel("Organiser").fill("Ravi Tech Hub");
  await page.getByLabel("Place").fill("Lahore");
  await page.getByLabel("Link").fill("sprint.example");
  await page.getByLabel("Closing date").fill("2099-01-05");
  await page.getByRole("button", { name: "Add opportunity" }).click();
  await expect(page.getByText("Enter a full link that starts with https://.")).toBeVisible();
  await expect(page.getByLabel("Name")).toHaveValue("Lahore Code Sprint");
  await page.getByLabel("Link").fill("https://sprint.example");
  await page.getByRole("button", { name: "Add opportunity" }).click();
  await expect(page).toHaveURL("/admin/opportunities");

  const reader = await student(browser, "Bilal Ahmed");
  await reader.goto("/opportunities");
  await expect(reader.getByRole("link", { name: "Open Lahore Code Sprint" })).toHaveAttribute("href", "https://sprint.example");

  await page.getByRole("link", { name: "Edit Lahore Code Sprint" }).click();
  await expect(page.getByLabel("Closing date")).toHaveValue("2099-01-05");
  await page.getByLabel("Name").fill("Lahore Big Sprint");
  await expect(page.getByRole("heading", { name: "Lahore Big Sprint" })).toBeVisible();
  await page.getByRole("button", { name: "Save changes" }).click();
  await page.getByRole("link", { name: "Edit Lahore Big Sprint" }).click();
  await page.getByRole("button", { name: "Take down" }).click();
  await expect(page).toHaveURL("/admin/opportunities");
  await expect(page.getByText("Lahore Big Sprint")).toBeHidden();
});

test("an admin changes the rules, a skill name and a source", async ({ page }) => {
  await openAdmin(page);
  await page.goto("/admin/scoring");
  await page.getByRole("button", { name: "Raise Required skills" }).click();
  await expect(page.getByText("105, must be 100")).toBeVisible();
  await expect(page.getByRole("button", { name: "Save new rules" })).toBeDisabled();
  await page.getByRole("button", { name: "Lower Preferred skills" }).click();
  await page.getByLabel("What did you change, and why?").fill("Required skills count more");
  await page.getByRole("button", { name: "Save new rules" }).click();
  await expect(page.getByText("In use", { exact: true })).toBeVisible();
  // Put the first rules back, because the other tests count with them.
  await page.getByRole("button", { name: /^Load version/ }).last().click();
  await page.getByLabel("What did you change, and why?").fill("Back to the first rules");
  await page.getByRole("button", { name: "Save new rules" }).click();
  await expect(page.getByText("Back to the first rules")).toBeVisible();

  await page.goto("/admin/skills");
  await page.getByLabel("Another name").fill("T-SQL");
  await page.getByLabel("Means the same as").selectOption("PostgreSQL");
  await page.getByRole("button", { name: "Add this name" }).click();
  await page.getByRole("button", { name: "Remove t-sql" }).click();
  await expect(page.getByRole("button", { name: "Remove t-sql" })).toBeHidden();

  await page.goto("/admin/sources");
  const source = page.getByRole("switch").first();
  await source.click();
  await expect(source).toHaveAttribute("aria-checked", "false");
  await source.click();
  await expect(source).toHaveAttribute("aria-checked", "true");
});

test("an admin accepts a question that AI wrote", async ({ page }) => {
  await page.request.post("http://127.0.0.1:54329/test/quiz");
  await openAdmin(page);
  await page.goto("/admin/questions");
  await page.getByRole("button", { name: "Write new questions for Docker" }).click();
  await expect(page.getByText("1 new, 0 thrown away")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Which command shows the running containers?" })).toBeVisible();
  await page.getByRole("button", { name: "Accept" }).click();
  await expect(page.getByText("Nothing to check.")).toBeVisible();
  await expect(page.getByText("11 ready, 1 by AI")).toBeVisible();
});
