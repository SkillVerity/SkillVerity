import { expect, test } from "@playwright/test";
import { createAdmin, newEmail, openEmailLink, PASSWORD, signIn, signUp } from "./helpers";

const PDF = { name: "Ayesha Khan CV.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.7 sample") };

test("a student signs up and completes the profile", async ({ page }) => {
  await signUp(page, newEmail("ayesha"));
  await expect(page).toHaveURL("/home");
  await expect(page.getByRole("heading", { name: "Hello, Ayesha. Complete your profile" })).toBeVisible();

  await page.getByRole("button", { name: "Connect GitHub" }).click();
  await expect(page.getByText("Connected as ayesha-khan")).toBeVisible();
  await page.getByRole("button", { name: "Use a different GitHub account" }).click();
  await expect(page.getByText("Connected as ayesha-second")).toBeVisible();

  await page.getByLabel("Choose your CV").setInputFiles({ ...PDF, buffer: Buffer.from("not a pdf") });
  await expect(page.getByText("Choose a PDF or Word (.docx) file.")).toBeVisible();
  await page.getByLabel("Choose your CV").setInputFiles(PDF);
  await expect(page.getByText("We could not read any text in your CV.")).toBeVisible();
  await page.getByRole("link", { name: "Not now" }).click();
  await expect(page.getByText(PDF.name)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Your profile is complete" })).toBeVisible();

  await page.getByLabel("LeetCode username").fill("https://leetcode.com/ayesha");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByText("Enter only your username, not a link.")).toBeVisible();
  await page.getByLabel("LeetCode username").fill("ayesha_k");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Ayesha, your profile is ready" })).toBeVisible();

  await page.getByRole("button", { name: "Data engineer" }).click();
  await expect(page.getByRole("heading", { name: "What a data engineer needs" })).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("LeetCode username")).toHaveValue("ayesha_k");
  await page.getByRole("button", { name: "Remove" }).click();
  await expect(page.getByRole("heading", { name: "Hello, Ayesha. Complete your profile" })).toBeVisible();
});

test("a student changes the settings, signs out, and deletes the account", async ({ page }) => {
  const email = newEmail("settings");
  await signUp(page, email);
  await page.getByRole("link", { name: "Settings" }).click();
  await page.getByLabel("Name", { exact: true }).fill("");
  await page.getByLabel("City").fill("Lahore");
  await page.getByRole("button", { name: "Full stack developer" }).click();
  await page.getByLabel("Years of work experience").fill("1");
  await page.getByLabel("A computing degree, finished or in progress").selectOption("yes");
  await page.getByRole("button", { name: "Verified companies" }).click();
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Enter your name.")).toBeVisible();
  await expect(page.getByLabel("City")).toHaveValue("Lahore");
  await page.getByLabel("Name", { exact: true }).fill("Ayesha K.");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Name", { exact: true })).toHaveValue("Ayesha K.");
  await expect(page.getByLabel("A computing degree, finished or in progress")).toHaveValue("yes");
  await expect(page.getByRole("button", { name: "Full stack developer" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("button", { name: "Verified companies" })).toHaveAttribute("aria-pressed", "true");

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL("/sign-in");
  await signIn(page, email);
  await expect(page).toHaveURL("/home");
  await page.goto("/settings");
  await page.getByRole("button", { name: "Delete account" }).click();
  await page.getByRole("button", { name: "Delete my account" }).click();
  await expect(page.getByText("Type the word delete to go on.")).toBeVisible();
  await page.getByLabel(/This deletes your account/).fill("delete");
  await page.getByRole("button", { name: "Delete my account" }).click();
  await expect(page).toHaveURL("/");
  await page.goto("/home");
  await expect(page).toHaveURL("/sign-in");
});

test("sign-up goes straight to the profile while email confirmation is off", async ({ page }) => {
  await page.goto("/sign-up");
  await page.getByLabel("Your name").fill("Bilal Ahmed");
  await page.getByLabel("Email", { exact: true }).fill(newEmail("unconfirmed"));
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Create my account" }).click();
  await expect(page).toHaveURL("/home");
  await expect(page.getByRole("heading", { name: "Hello, Bilal. Complete your profile" })).toBeVisible();
});

test("signing up with GitHub connects GitHub at the same time", async ({ page }) => {
  await page.goto("/sign-up");
  await page.getByRole("button", { name: "Continue with GitHub" }).click();
  await expect(page).toHaveURL("/home");
  await expect(page.getByText("Connected as hina-raza")).toBeVisible();
});

test("signing in with Google for the first time asks for a role", async ({ page }) => {
  await page.goto("/sign-in");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await expect(page).toHaveURL("/welcome");
  await page.getByRole("button", { name: "Employer" }).click();
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page).toHaveURL("/company");
});

test("a GitHub account cannot be connected twice", async ({ page }) => {
  await signUp(page, newEmail("taken"));
  await page.getByRole("button", { name: "Connect GitHub" }).click();
  await expect(page.getByText("already connected to another SkillVerity profile")).toBeVisible();
});

test("a company is corrected, checked and approved", async ({ page, browser }) => {
  const email = newEmail("sana", "northline.example");
  const name = `Northline ${Date.now()}`;
  await signUp(page, email, { company: true, name: "Sana Malik" });
  await page.getByLabel("Company name").fill(name);
  await page.getByRole("textbox", { name: "Website" }).fill("other.example");
  await page.getByRole("button", { name: "Send for checking" }).click();
  await expect(page.getByText("Fill in every box to continue.")).toBeVisible();
  await expect(page.getByLabel("Company name")).toHaveValue(name);
  await page.getByLabel("SECP registration number").fill("0000000");
  await page.getByLabel("City").fill("Lahore");
  await page.getByRole("button", { name: "Send for checking" }).click();
  await expect(page.getByRole("heading", { name: "We need one correction" })).toBeVisible();
  await page.getByRole("textbox", { name: "Website" }).fill("https://www.northline.example");
  await page.getByRole("button", { name: "Send again" }).click();
  await expect(page.getByRole("heading", { name: `We are checking ${name}` })).toBeVisible();

  const admin = await (await browser.newContext({ baseURL: "http://localhost:3009" })).newPage();
  const adminEmail = newEmail("admin");
  await createAdmin(admin, adminEmail);
  await signIn(admin, adminEmail);
  await admin.getByRole("link", { name: /Companies to check/ }).click();
  await admin.getByRole("link", { name: new RegExp(name) }).click();
  const decision = admin.getByRole("form", { name: `Decision for ${name}` });
  await decision.getByRole("button", { name: "Turn down" }).click();
  await expect(decision.getByText("Write a note so the company knows why.")).toBeVisible();
  await decision.getByRole("button", { name: "Verify" }).click();
  await expect(decision).toBeHidden();

  await page.reload();
  await expect(page.getByRole("heading", { name })).toBeVisible();
  await expect(page.getByText(/Verified company since/)).toBeVisible();
});

test("a password can be reset, and only from the email", async ({ page }) => {
  const email = newEmail("reset");
  await signUp(page, email);
  await expect(page).toHaveURL("/home");
  await page.goto("/reset-password");
  await expect(page).toHaveURL("/forgot-password");
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Send reset link" }).click();
  await expect(page.getByText("a reset link is on its way")).toBeVisible();
  await openEmailLink(page, email);
  await page.getByLabel("New password").fill("a different sentence");
  await page.getByRole("button", { name: "Save new password" }).click();
  await expect(page).toHaveURL("/home");

  await page.goto("/settings");
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL("/sign-in");
  await signIn(page, email, PASSWORD);
  await expect(page.getByText("That email and password do not match.")).toBeVisible();
  await expect(page.getByLabel("Email")).toHaveValue(email);
  await signIn(page, email, "a different sentence");
  await expect(page).toHaveURL("/home");
});

test("signed-in pages are closed to others, and roles stay apart", async ({ page, context }) => {
  for (const path of ["/home", "/profile", "/profile/check", "/settings", "/company", "/admin", "/admin/people", "/paused", "/welcome"]) {
    await page.goto(path);
    await expect(page).toHaveURL("/sign-in");
  }
  await signUp(page, newEmail("student"));
  for (const path of ["/company", "/admin", "/admin/people", "/admin/scoring", "/paused", "/welcome", "/sign-in", "/sign-up"]) {
    await page.goto(path);
    await expect(page).toHaveURL("/home");
  }
  const session = (await context.cookies()).filter((cookie) => cookie.name.startsWith("sb-"));
  expect(session.length).toBeGreaterThan(0);
  expect(session.every((cookie) => cookie.httpOnly)).toBe(true);
});

test("sign-up explains mistakes and keeps what was typed", async ({ page }) => {
  await page.goto("/sign-up");
  await page.getByLabel("Your name").fill("Ayesha Khan");
  await page.getByLabel("Email", { exact: true }).fill("ayesha");
  await page.getByLabel("Password", { exact: true }).fill("short");
  await page.getByRole("button", { name: "Create my account" }).click();
  await expect(page.getByText("Enter your email, like name@example.com.")).toBeVisible();
  await expect(page.getByText("Use at least 12 characters.")).toBeVisible();
  await expect(page.getByLabel("Your name")).toHaveValue("Ayesha Khan");
});

test("a used link sends people to sign in", async ({ page }) => {
  await page.goto("/auth/callback?code=used");
  await expect(page.getByText("If you just confirmed your email, sign in to continue.")).toBeVisible();
});

test("the shortcut after signing in never opens another area", async ({ page, context }) => {
  const student = newEmail("shortcut");
  await signUp(page, student);
  await expect(page).toHaveURL("/home");
  const signOut = async () => {
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page).toHaveURL("/sign-in");
  };
  await page.goto("/settings");
  await signOut();

  // Another person on the same computer gets their own area.
  const admin = newEmail("admin");
  await createAdmin(page, admin);
  await signIn(page, admin);
  await expect(page).toHaveURL("/admin");
  await signOut();
  await signIn(page, student);
  await expect(page).toHaveURL("/home");

  // A student who changes the cookie by hand still gets no admin page.
  const cookie = (await context.cookies()).find((item) => item.name === "sv_area")!;
  expect(cookie.httpOnly).toBe(true);
  await context.addCookies([{ ...cookie, value: cookie.value.replace("student", "admin") }]);
  await page.goto("/settings");
  await signOut();
  await signIn(page, student);
  await expect(page).toHaveURL("/home");
  await expect(page.getByRole("heading", { name: /Hello, Ayesha/ })).toBeVisible();
});
