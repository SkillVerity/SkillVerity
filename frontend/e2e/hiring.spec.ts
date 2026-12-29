import { expect, test } from "@playwright/test";
import { checkedCompany, postJob, studentWith } from "./helpers";

const AD = "You will write Python, build REST APIs and use PostgreSQL and Docker.\nRedis is a plus.\nFresh graduates are welcome.";
const TITLE = "Junior backend developer";

test("a company goes from applications to a hire", async ({ browser }) => {
  test.setTimeout(120_000);
  const { page } = await checkedCompany(browser, "Northline Systems");
  await expect(page.getByText("Post your first job.")).toBeVisible();
  await postJob(page, TITLE, AD);

  const bilal = await studentWith(browser, "Bilal Ahmed", { Python: 72, "REST APIs": 64, PostgreSQL: 70, Docker: 58 });
  const ayesha = await studentWith(browser, "Ayesha Khan", { Python: 78, "REST APIs": 64, PostgreSQL: 61, Docker: 6 });
  for (const student of [ayesha, bilal]) {
    await student.goto("/jobs");
    await student.getByRole("link", { name: /Northline Systems/ }).click();
    await student.getByRole("button", { name: "Apply with my scores" }).click();
    await expect(student).toHaveURL("/jobs/applications");
  }

  // Best match first, with names hidden on request.
  await page.goto("/company/candidates");
  await expect(page.getByText("2 people applied, best match first.")).toBeVisible();
  const people = page.getByRole("listitem").filter({ has: page.getByRole("checkbox") });
  await expect(people.nth(0)).toContainText("Bilal Ahmed");
  await expect(people.nth(0)).toContainText("80%");
  await expect(people.nth(1)).toContainText("3 of 4 proven, not Docker");
  await page.getByRole("switch", { name: "Hide names" }).click();
  await expect(people.nth(0)).toContainText("Candidate B");
  await expect(page.getByText("Bilal")).toHaveCount(0);

  await page.getByRole("checkbox", { name: "Compare Candidate A" }).check();
  await page.getByRole("checkbox", { name: "Compare Candidate B" }).check();
  await page.getByRole("link", { name: "Compare", exact: true }).click();
  await expect(page.getByRole("columnheader", { name: "80% Candidate B" })).toBeVisible();
  await page.getByRole("button", { name: "Shortlist: Candidate B" }).click();
  await expect(page.getByRole("link", { name: "Invite to interview: Candidate B" })).toBeVisible();

  // A refusal needs a reason.
  await page.goto("/company/home");
  await page.getByRole("link", { name: "Candidate A" }).click();
  await page.getByRole("button", { name: "Not this time" }).click();
  await expect(page.getByText("Write a reason for the record first.")).toBeVisible();
  await page.getByLabel("Reason for the record").fill("Docker is not proven yet");
  await page.getByRole("button", { name: "Not this time" }).click();
  await expect(page.getByText("Not selected by Sana Malik")).toBeVisible();

  await page.goto("/company/interviews?week=2027-01-11");
  await page.getByRole("button", { name: /Candidate B/ }).click();
  await page.getByLabel("Time").selectOption("11");
  await page.getByLabel("Link to the call").fill("https://meet.example/room");
  await page.getByRole("button", { name: "Send invitation" }).click();
  // Inviting someone shows who they are.
  await expect(page.getByText("Bilal Ahmed, Junior backend developer. Waiting for a reply")).toBeVisible();

  await bilal.goto("/home");
  await expect(bilal.getByText("Northline Systems invites you to an interview.")).toBeVisible();
  await bilal.getByRole("link", { name: "Answer" }).click();
  await expect(bilal.getByText("Monday 11 January, 11:00, Pakistani time. Online.")).toBeVisible();
  await bilal.getByRole("button", { name: "Accept this time" }).click();
  await expect(bilal.getByRole("heading", { name: "Your interview" })).toBeVisible();
  await expect(bilal.getByRole("link", { name: "https://meet.example/room" })).toBeVisible();
  await ayesha.goto("/jobs/applications");
  await expect(ayesha.getByText("Not selected this time.")).toBeVisible();
  await expect(ayesha.getByText("Docker is not proven yet")).toHaveCount(0);

  await page.goto("/company/home");
  await expect(page.getByRole("heading", { name: "Monday 11:00" })).toBeVisible();
  await page.getByRole("link", { name: "Prepare the interview" }).click();
  await expect(page.getByText("Your container runs on your laptop but fails on the server.")).toBeVisible();
  await page.getByRole("button", { name: "Mark as hired" }).click();
  await expect(page.getByText("Hired by Sana Malik")).toBeVisible();

  await page.goto("/company/reports");
  await expect(page.getByText("3 of 4 decisions made with names hidden.")).toBeVisible();
  await expect(page.getByRole("cell", { name: "Docker is not proven yet" })).toBeVisible();
});

test("a company finds a student who then applies", async ({ browser }) => {
  test.setTimeout(90_000);
  const { page } = await checkedCompany(browser, "Margalla Software");
  await postJob(page, "Python developer", "You know Python and Git.");
  const name = `Iqra ${Date.now()}`;
  const iqra = await studentWith(browser, name, { Python: 74, Git: 60 });
  await studentWith(browser, `Hidden ${name}`, { Python: 90, Git: 90 }, { visible: false });

  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Find people" }).click();
  await expect(page.getByText(name, { exact: true })).toBeVisible();
  await expect(page.getByText(`Hidden ${name}`)).toHaveCount(0);
  await page.getByRole("button", { name: `Invite ${name} to apply` }).click();
  await expect(page.getByText("Invited", { exact: true })).toBeVisible();

  await iqra.goto("/home");
  await expect(iqra.getByText("Margalla Software found you.")).toBeVisible();
  await iqra.goto("/jobs/applications");
  await iqra.getByRole("link", { name: "See the job" }).click();
  await iqra.getByRole("button", { name: "Apply with my scores" }).click();
  await expect(iqra.getByText("You applied", { exact: true })).toBeVisible();
  await iqra.getByRole("button", { name: "Withdraw from Python developer" }).click();
  await iqra.getByRole("button", { name: "Yes, withdraw" }).click();
  await expect(iqra.getByText("You withdrew this application.")).toBeVisible();
  await page.goto("/company/candidates");
  await expect(page.getByRole("heading", { name: "Nobody has applied yet" })).toBeVisible();
});

test("a company sets fair hiring rules and adds a teammate", async ({ browser }) => {
  const { page, domain } = await checkedCompany(browser, "Kohsar Tools");
  await page.goto("/company");
  await page.getByLabel("About the company").fill("We build booking tools.");
  await page.getByRole("switch", { name: "Hide names on new jobs" }).click();
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("About the company")).toHaveValue("We build booking tools.");
  await expect(page.getByRole("switch", { name: "Hide names on new jobs" })).toHaveAttribute("aria-checked", "true");

  await page.getByLabel("Work email", { exact: true }).fill("imran@other.example");
  await page.getByRole("button", { name: "Add to team" }).click();
  await expect(page.getByText(`Use an email that ends in @${domain}.`)).toBeVisible();
  await page.getByLabel("Work email", { exact: true }).fill(`imran@${domain}`);
  await page.getByRole("button", { name: "Add to team" }).click();
  await expect(page.getByText("Has not joined yet")).toBeVisible();
});
