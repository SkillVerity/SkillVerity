import { expect, test } from "@playwright/test";

test("the homepage examples respond to choices", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Docker/ }).click();
  await expect(page.getByRole("heading", { name: "Ayesha’s Docker score" })).toBeVisible();
  await page.getByRole("button", { name: /Junior data analyst/ }).click();
  await expect(page.getByRole("heading", { name: "Close the Statistics gap" })).toBeVisible();
  await page.getByRole("button", { name: "Shortlist Bilal Ahmed" }).click();
  await page.getByRole("button", { name: "Hide names" }).click();
  await expect(page.getByText("Shortlisted by you: Candidate 1")).toBeVisible();
});

test("the homepage form carries the details to sign-up, not in the address", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Employer" }).click();
  await page.getByLabel("Your name").fill("Sana Malik");
  await page.getByLabel("Work email").fill("sana@northline.example");
  await page.getByRole("button", { name: "Register my company" }).click();
  await expect(page).toHaveURL("/sign-up?for=company");
  await expect(page.getByLabel("Your name")).toHaveValue("Sana Malik");
  await expect(page.getByLabel("Work email")).toHaveValue("sana@northline.example");
});

for (const [width, height] of [[1366, 650], [1521, 737], [1920, 945], [2560, 1300]] as const) {
  test(`each part of the homepage fills one screen of ${width} by ${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    const heights = () =>
      page.evaluate(() =>
        [...document.querySelectorAll("div:has(> header), main > section")].map((part) => Math.round(part.getBoundingClientRect().height)),
      );
    expect(await heights()).toEqual(Array(7).fill(height));
    // Another choice changes the text, but not the size.
    for (const name of [/Docker/, /Junior data analyst/, /Junior web developer/, "Employer"]) {
      await page.getByRole("button", { name }).first().click();
      expect(await heights(), String(name)).toEqual(Array(7).fill(height));
    }
  });
}

for (const width of [320, 375, 768, 1024, 1440, 1920]) {
  test(`no page scrolls sideways at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    for (const path of ["/", "/sign-in", "/sign-up", "/sign-up?for=company", "/forgot-password", "/nowhere"]) {
      await page.goto(path);
      const overflow = await page.evaluate(() => {
        const limit = document.documentElement.clientWidth + 1;
        return [...document.querySelectorAll("body *")]
          .filter((element) => element.getBoundingClientRect().right > limit)
          .map((element) => element.outerHTML.slice(0, 80));
      });
      expect(overflow, path).toEqual([]);
    }
  });
}
