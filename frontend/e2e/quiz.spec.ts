import { expect, test, type Page } from "@playwright/test";
import { studentWith } from "./helpers";

const SHOTS = process.env.SHOTS;
const DOUBLE = "def double(number, times):\n    return number * 2 ** times";

async function shoot(page: Page, name: string) {
  if (!SHOTS) return;
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.screenshot({ path: `${SHOTS}/${name}-${width}.png`, fullPage: true });
  }
  await page.setViewportSize({ width: 1280, height: 720 });
}

test("a quiz raises the score of a skill", async ({ browser }) => {
  test.setTimeout(90_000);
  const page = await studentWith(browser, "Ayesha Khan", { Python: 30 });
  await page.request.post("http://127.0.0.1:54329/test/quiz");
  await page.goto("/quizzes?skill=Python");
  await shoot(page, "quizzes");
  await page.getByRole("button", { name: "Start the Python quiz" }).click();
  await expect(page.getByRole("timer")).toContainText(/(30:00|29:\d\d)/);

  // Six of the eight multiple choice questions right.
  for (let number = 1; number <= 8; number++) {
    await expect(page.getByText(`Question ${number} of 11`)).toBeVisible();
    const answers = page.getByRole("group", { name: "Answers" });
    if (number <= 6) await answers.getByRole("button", { name: "Yes" }).click();
    else await answers.getByRole("button", { name: /wrong a/ }).click();
    if (number === 1) await shoot(page, "quiz-choice");
    await page.getByRole("button", { name: "Next" }).click();
  }
  await page.getByLabel("Your answer").fill("They show that the code works.");
  await expect(page.getByRole("button", { name: "Question 9, answered" })).toBeVisible();
  // The answers save by themselves, so they are still there after the page was closed.
  await page.waitForTimeout(2500);
  await page.reload();
  await expect(page.getByRole("button", { name: "Question 9, answered" })).toBeVisible();

  await page.getByRole("button", { name: /Question 11/ }).click();
  const code = page.getByLabel("Your code");
  await expect(code).toHaveValue(/^def double\(number, times\):/);
  await code.fill("def double(number, times):\n    return number");
  await page.getByRole("button", { name: "Run my code" }).click();
  await expect(page.getByText("Got 2")).toBeVisible();
  await shoot(page, "quiz-code");
  await code.fill(DOUBLE);
  await page.getByRole("button", { name: "Run my code" }).click();
  await expect(page.getByText("Got 2")).toBeHidden();

  await page.getByRole("button", { name: "Hand in" }).click();
  await expect(page.getByText("One question has no answer. Hand in anyway?")).toBeVisible();
  await page.getByRole("button", { name: "Yes, hand in" }).click();
  // Choice 6 of 8 is 37.5, theory 2 of 3 and nothing is 6.7, code is 30.
  await expect(page.getByText("74%")).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("3 of 3 tests passed")).toBeVisible();
  await expect(page.getByText("It gives 30 of 40 quiz points for Python.")).toBeVisible();
  await shoot(page, "quiz-result");

  await page.getByRole("link", { name: "See my scores" }).click();
  const python = page.locator("details").filter({ hasText: "Python" }).first();
  await python.locator("summary").click();
  await expect(python.getByText("30 of 40 points")).toBeVisible();
  await shoot(page, "profile-quiz");
  await page.goto("/quizzes");
  await expect(page.getByText("Best result 74%")).toBeVisible();
  await expect(page.getByText(/^Again from/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Start the Docker quiz" })).toBeVisible();
});

test("a quiz hands itself in when the time is over", async ({ browser }) => {
  const page = await studentWith(browser, "Bilal Ahmed", { Python: 30 });
  await page.request.post("http://127.0.0.1:54329/test/quiz");
  await page.goto("/quizzes");
  await page.getByRole("button", { name: "Start the Docker quiz" }).click();
  await page.getByRole("button", { name: "Yes" }).click();
  await page.waitForTimeout(2500);
  await page.request.post("http://127.0.0.1:54329/test/quiz-over");
  await page.reload();
  await expect(page.getByRole("heading", { name: "Your result" })).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("6%", { exact: true })).toBeVisible();
});
