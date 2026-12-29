import { expect, type Page } from "@playwright/test";

const SUPABASE = "http://127.0.0.1:54329";
export const PASSWORD = "a short sentence";

let count = 0;
export const newEmail = (start: string, domain = "example.com") => `${start}-${Date.now()}-${process.pid}-${count++}@${domain}`;

export async function openEmailLink(page: Page, email: string) {
  const response = await page.request.get(`${SUPABASE}/test/link`, { params: { email } });
  await page.goto((await response.json()).url);
}

export async function createAdmin(page: Page, email: string) {
  await page.request.post(`${SUPABASE}/test/admin`, { params: { email, password: PASSWORD } });
}

export async function signUp(page: Page, email: string, options: { company?: boolean; name?: string } = {}) {
  await page.goto(options.company ? "/sign-up?for=company" : "/sign-up");
  await page.getByLabel("Your name").fill(options.name ?? "Ayesha Khan");
  await page.getByLabel(options.company ? "Work email" : "Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: options.company ? "Create company account" : "Create my account" }).click();
  await expect(page.getByRole("heading", { name: "Confirm your email" })).toBeVisible();
  await openEmailLink(page, email);
}

export async function signIn(page: Page, email: string, password = PASSWORD) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}
