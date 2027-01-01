import { expect, test } from "@playwright/test";
import { checkedCompany, postJob, studentWith } from "./helpers";

test("a student follows a roadmap for a skill that a job asks for", async ({ browser }) => {
  const company = await checkedCompany(browser, `Indus Cloud ${Date.now()}`);
  await postJob(company.page, "Platform associate", "You need Python, Docker and Redis. Fresh graduates are welcome.");
  const page = await studentWith(browser, "Ayesha Khan", { Python: 78, Linux: 20 });

  await page.goto("/jobs");
  await page.getByRole("link", { name: /Platform associate/ }).first().click();
  await page.getByRole("link", { name: "Roadmap for Docker" }).click();
  await expect(page.getByRole("heading", { name: "Roadmaps", level: 1 })).toBeVisible();
  await expect(page.getByRole("button", { name: "Docker" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "10", exact: true }).click();
  await page.getByRole("button", { name: "Open roadmap" }).click();

  await expect(page.getByRole("heading", { name: "Docker roadmap" })).toBeVisible();
  await expect(page.getByRole("status")).toContainText("0 of 5 steps done, 14 hours left. About 2 weeks at 10 hours a week.");
  await expect(page.getByText("You have 20 of the 50 points for Linux")).toBeVisible();
  await expect(page.getByRole("link", { name: /Files and folders/ })).toHaveAttribute("href", /ubuntu\.com/);
  await expect(page.getByRole("heading", { name: "Easier lessons and practice" })).toBeVisible();
  await expect(page.getByRole("link", { name: /A game that teaches commands/ })).toHaveAttribute("href", /overthewire\.org/);
  await expect(page.getByRole("heading", { name: "More places to learn Docker" })).toBeVisible();
  await expect(page.getByRole("link", { name: /Docker for beginners, full course.*Watch/ })).toHaveAttribute("href", /youtube\.com/);
  // Only its homepage, because its terms do not allow more.
  await expect(page.getByRole("link", { name: /roadmap\.sh/ })).toHaveAttribute("href", "https://roadmap.sh");
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/road.png`, fullPage: true });
  await page.getByRole("button", { name: "Mark step 1 as done" }).click();
  await expect(page.getByRole("status")).toContainText("1 of 5 steps done");
  await expect(page.getByRole("heading", { name: "Images and containers" })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/road-phone.png`, fullPage: true });
  await page.setViewportSize({ width: 1280, height: 900 });

  // Still there after a new visit, and it can be taken back.
  await page.reload();
  await page.getByRole("button", { name: /Linux command line/ }).click();
  await page.getByRole("button", { name: "Mark as not done" }).click();
  await expect(page.getByRole("status")).toContainText("0 of 5 steps done");
});

test("a student can learn any skill we know, and remove the roadmap again", async ({ browser }) => {
  const page = await studentWith(browser, "Bilal Raza", { Python: 78 });
  await page.goto("/roadmaps");
  await expect(page.getByRole("heading", { name: "No roadmap yet" })).toBeVisible();
  await page.getByRole("button", { name: "For myself" }).click();
  await page.getByLabel("Any skill you want to learn").fill("Knitting");
  await page.getByRole("button", { name: "Open roadmap" }).click();
  await expect(page.getByText("We have no checked learning links for this skill yet")).toBeVisible();
  await page.getByLabel("Any skill you want to learn").fill("django");
  await page.getByRole("button", { name: "Open roadmap" }).click();

  await expect(page.getByRole("heading", { name: "Django roadmap" })).toBeVisible();
  await page.getByRole("button", { name: /^Python/ }).click();
  await expect(page.getByText("It is proven, so this roadmap skips it.")).toBeVisible();
  await page.getByRole("button", { name: /proven from 50/ }).click();
  await expect(page.getByText("Finishing the steps does not change your score.")).toBeVisible();
  await page.getByRole("button", { name: "Remove this roadmap" }).click();
  await expect(page.getByRole("heading", { name: "No roadmap yet" })).toBeVisible();
});

test("a student sees which technologies are growing", async ({ browser }) => {
  const page = await studentWith(browser, "Hira Shah", { Python: 78 });
  await page.request.post("http://127.0.0.1:54329/test/trends");
  await page.goto("/trends");
  await expect(page.getByText("Rising fastest")).toBeVisible();
  await expect(page.getByText("21,162 developers in Pakistan pushed Docker code from April to June 2026.")).toBeVisible();
  await page.getByRole("button", { name: "4.3× Python" }).click();
  await expect(page.getByText("You are following")).toBeVisible();
  await expect(page.getByRole("link", { name: "See your jobs" })).toBeVisible();
  await page.getByRole("button", { name: "4.4× Docker" }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.getByRole("link", { name: "Open Docker roadmap" }).click();
  await expect(page.getByRole("button", { name: "Open roadmap" })).toBeVisible();
});

test("a student practises, and answers the follow-up question", async ({ browser }) => {
  const page = await studentWith(browser, "Omar Farooq", { Docker: 12, Python: 78 });
  await page.goto("/interviews?skill=Docker");
  await expect(page.getByText("Question 1 of 3")).toBeVisible();
  await page.getByRole("button", { name: "Get feedback" }).click();
  await expect(page.getByText("Write a sentence or two first.")).toBeVisible();
  await page.getByLabel("Your answer").fill("I would read the container logs first, then compare the settings.");
  await page.getByRole("button", { name: "Get feedback" }).click();
  await expect(page.getByText("of 3 points covered")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Add next time" })).toBeVisible();
  await expect(page.getByText("1 of 3 points")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);

  await page.getByRole("button", { name: "Answer the follow-up" }).click();
  await expect(page.getByRole("heading", { name: "How would you check the port mapping?" })).toBeVisible();
  await expect(page.getByLabel("Your answer")).toHaveValue("");
  await page.getByLabel("Your answer").fill("I would run docker ps and look at the ports.");
  await page.getByRole("button", { name: "Get feedback" }).click();
  await expect(page.getByText("of 2 points covered")).toBeVisible();
});

test("without an AI service a student compares the answer", async ({ browser }) => {
  const page = await studentWith(browser, "Sara Iqbal", { Docker: 12 });
  await page.request.post("http://127.0.0.1:54329/test/ai?on=false");
  try {
    await page.goto("/interviews");
    await page.getByLabel("Your answer").fill("I would read the container logs first.");
    await page.getByRole("button", { name: "Compare my answer" }).click();
    await page.getByLabel("Read the container logs").check();
    await expect(page.getByText("1 of 3 points", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Answer this question" }).click();
    await expect(page.getByText("Question 2 of 3")).toBeVisible();
  } finally {
    await page.request.post("http://127.0.0.1:54329/test/ai?on=true");
  }
});
