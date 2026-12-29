import { expect, type Browser, type Page } from "@playwright/test";

const BASE = "http://localhost:3009";
const SUPABASE = "http://127.0.0.1:54329";
export const PASSWORD = "a short sentence";

let count = 0;
export const newEmail = (start: string, domain = "example.com") => `${start}-${Date.now()}-${process.pid}-${count++}@${domain}`;

/** A new browser that is signed in as a student who already has scores. */
export async function studentWith(browser: Browser, name: string, scores: Record<string, number>, { visible = true, city = "Lahore" } = {}) {
  const page = await (await browser.newContext({ baseURL: BASE })).newPage();
  const email = newEmail("student");
  await page.request.post(`${SUPABASE}/test/student`, { data: { email, password: PASSWORD, name, city, visible, scores } });
  await signIn(page, email);
  await expect(page).toHaveURL("/home");
  return page;
}

/** A new browser that is signed in as the owner of a checked company. */
export async function checkedCompany(browser: Browser, company: string) {
  const page = await (await browser.newContext({ baseURL: BASE })).newPage();
  const domain = `${company.toLowerCase().replaceAll(" ", "-")}.example`;
  const email = newEmail("sana", domain);
  await page.request.post(`${SUPABASE}/test/company`, { data: { email, password: PASSWORD, name: "Sana Malik", company } });
  await signIn(page, email);
  await expect(page).toHaveURL("/company/home");
  return { page, domain };
}

export async function postJob(page: Page, title: string, ad: string) {
  await page.goto("/company/jobs/new");
  await page.getByLabel("Job title").fill(title);
  await page.getByRole("textbox", { name: "Job ad" }).fill(ad);
  await page.getByRole("button", { name: "Find skills" }).click();
  await expect(page.getByText("Check each one")).toBeVisible();
  await page.getByRole("button", { name: "Publish job" }).click();
  await expect(page).toHaveURL("/company/jobs");
}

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

/** A small but real PDF with the given lines of text. */
export function cvFile(lines: string[]) {
  const stream = `BT /F1 12 Tf 14 TL 50 700 Td ${lines.map((line) => `(${line}) Tj T* `).join("")}ET`;
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
    `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  let file = "%PDF-1.4\n";
  const offsets = objects.map((body, index) => {
    const offset = file.length;
    file += `${index + 1} 0 obj\n${body}\nendobj\n`;
    return `${String(offset).padStart(10, "0")} 00000 n \n`;
  });
  const start = file.length;
  file += `xref\n0 6\n0000000000 65535 f \n${offsets.join("")}trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${start}\n%%EOF`;
  return { name: "cv.pdf", mimeType: "application/pdf", buffer: Buffer.from(file) };
}

/** Connects GitHub, uploads a CV, picks a goal and adds LeetCode, starting from Home. */
export async function completeProfile(page: Page, { leetcode = true } = {}) {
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
  await expect(page.getByRole("heading", { name: "Check your details" })).toBeVisible();
  await page.goto("/home");
  await expect(page.getByRole("heading", { name: "Your profile is complete" })).toBeVisible();
  await page.getByRole("button", { name: "Backend developer" }).click();
  await expect(page.getByRole("button", { name: "Backend developer" })).toHaveAttribute("aria-pressed", "true");
  if (!leetcode) return;
  await page.getByLabel("LeetCode username").fill("ayesha_k");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByRole("button", { name: "Evaluate my skills" })).toBeVisible();
}

export async function getScores(page: Page) {
  await page.goto("/home");
  await page.getByRole("button", { name: "Evaluate my skills" }).click();
  await page.getByRole("button", { name: "Score my skills" }).click({ timeout: 15_000 });
  await expect(page.getByRole("heading", { name: "Skill scores" })).toBeVisible();
}
