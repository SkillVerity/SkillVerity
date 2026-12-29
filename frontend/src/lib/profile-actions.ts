"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api, ApiError, requireMe, type CvDraft, type Match, type WorkEntry } from "./api";
import { env } from "./env";
import { createSupabase } from "./supabase";

export type ActionState = { error?: string; done?: string };

const text = (form: FormData, name: string) => {
  const value = form.get(name);
  return typeof value === "string" ? value.trim() : "";
};

/** Runs one change, then shows the area it belongs to again with fresh details. */
async function change(path: "/home" | "/company" | "/admin", run: () => Promise<unknown>, done?: string): Promise<ActionState> {
  try {
    await run();
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
  // The pages of one area show parts of the same data, so they all start fresh.
  revalidatePath(path === "/admin" ? path : "/", path === "/admin" ? "page" : "layout");
  return { done };
}

export async function connectGitHub() {
  await requireMe("student");
  const supabase = await createSupabase();
  const { data, error } = await supabase.auth.linkIdentity({
    provider: "github",
    options: {
      redirectTo: `${env.siteUrl}/auth/callback`,
      skipBrowserRedirect: true,
      // Let people with several GitHub accounts pick one, instead of using the last one.
      queryParams: { prompt: "select_account" },
    },
  });
  if (error || !data.url) {
    console.error("GitHub could not be connected:", error);
    redirect("/home?notice=github-failed");
  }
  redirect(data.url);
}

export async function uploadCv(_: ActionState, form: FormData): Promise<ActionState> {
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: "Choose a PDF or Word (.docx) file." };
  const body = new FormData();
  body.set("file", file);
  const result = await change("/home", () => api("/me/cv", { method: "PUT", body }));
  if (result.error) return result;
  redirect("/profile/details?from=cv");
}

export async function removeCv(): Promise<ActionState> {
  return change("/home", () => api("/me/cv", { method: "DELETE" }));
}

export async function saveLeetCode(_: ActionState, form: FormData): Promise<ActionState> {
  const username = text(form, "leetcode_username");
  if (username && !/^[A-Za-z0-9_-]{1,40}$/.test(username)) {
    return { error: "Enter only your username, not a link. It has letters, numbers, - or _." };
  }
  return change("/home", () =>
    api("/me/student", { method: "PATCH", json: { leetcode_username: username || null } }),
  );
}

export async function saveGoal(form: FormData) {
  await change("/home", () => api("/me/student", { method: "PATCH", json: { goal: text(form, "goal") } }));
}

export async function submitCompany(_: ActionState, form: FormData): Promise<ActionState> {
  const details = {
    name: text(form, "name"),
    website: text(form, "website"),
    secp_number: text(form, "secp_number"),
    city: text(form, "city"),
    different_domain: form.get("different_domain") === "on",
  };
  if (!details.name || !details.secp_number || !details.city) return { error: "Fill in every box to continue." };
  if (!/\S+\.\S+/.test(details.website)) return { error: "Enter your website, like company.com." };
  return change("/company", () => api("/me/company", { method: "PUT", json: details }));
}

export async function decideCompany(_: ActionState, form: FormData): Promise<ActionState> {
  const id = encodeURIComponent(text(form, "company_id"));
  const json = { decision: text(form, "decision"), note: text(form, "note") };
  return change("/admin", () => api(`/admin/companies/${id}/decision`, { method: "POST", json }));
}

export async function startEvaluation(): Promise<ActionState> {
  const result = await change("/home", () => api("/me/evaluation", { method: "POST" }));
  if (result.error) return result;
  redirect("/profile/check");
}

export async function confirmSkills(_: ActionState, form: FormData): Promise<ActionState> {
  const json = {
    evaluation_id: text(form, "evaluation_id"),
    removed_skills: form.getAll("removed").filter((value) => typeof value === "string"),
  };
  const result = await change("/home", () => api("/me/evaluation/confirm", { method: "POST", json }));
  if (result.error) return result;
  redirect("/profile");
}

/** The Settings form: a name, a goal and what job matching compares besides skills. */
export async function saveDetails(_: ActionState, form: FormData): Promise<ActionState> {
  const fullName = text(form, "full_name");
  const degree = text(form, "has_degree");
  const years = Number(text(form, "years_experience") || "0");
  if (!fullName || fullName.length > 120) return { error: "Enter your name." };
  if (!Number.isInteger(years) || years < 0 || years > 50) return { error: "Enter your years of experience, like 0 or 2." };
  const json = {
    goal: text(form, "goal") || null,
    city: text(form, "city") || null,
    has_degree: degree === "yes" ? true : degree === "no" ? false : null,
    years_experience: years,
    visible_to_companies: text(form, "visible") === "yes",
  };
  return change(
    "/home",
    async () => {
      await api("/me", { method: "PATCH", json: { full_name: fullName } });
      await api("/me/student", { method: "PATCH", json });
    },
    "Saved.",
  );
}

export async function deleteAccount(_: ActionState, form: FormData): Promise<ActionState> {
  if (text(form, "confirm").toLowerCase() !== "delete") return { error: "Type the word delete to go on." };
  try {
    await api("/me", { method: "DELETE" });
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
  const supabase = await createSupabase();
  await supabase.auth.signOut({ scope: "local" });
  redirect("/");
}

export async function checkAd(_: { error?: string; match?: Match }, form: FormData): Promise<{ error?: string; match?: Match }> {
  const ad = text(form, "ad");
  if (!ad) return { error: "Paste a job ad first." };
  if (ad.length > 20_000) return { error: "This ad is too long. Paste only the part that says what the job needs." };
  try {
    return { match: await api<Match>("/me/job-ad", { method: "POST", json: { text: ad } }) };
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
}

export type AdSkills = { required: string[]; preferred: string[]; min_years: number | null; needs_degree: boolean };

export async function findAdSkills(ad: string): Promise<AdSkills | null> {
  if (!ad.trim()) return null;
  try {
    return await api<AdSkills>("/me/company/jobs/skills", { method: "POST", json: { text: ad.slice(0, 20_000) } });
  } catch (error) {
    if (error instanceof ApiError) return null;
    throw error;
  }
}

export async function postJob(_: ActionState, form: FormData): Promise<ActionState> {
  const json = {
    title: text(form, "title"),
    city: text(form, "city"),
    description: text(form, "description"),
    remote: form.get("remote") === "on",
    needs_degree: form.get("needs_degree") === "on",
    min_years: Number(text(form, "min_years") || "0"),
    required_skills: form.getAll("required"),
    preferred_skills: form.getAll("preferred"),
  };
  if (!json.title || !json.city || !json.description) return { error: "Fill in the job title, city and job ad." };
  if (!json.required_skills.length) return { error: "Mark at least one skill as required." };
  if (!Number.isInteger(json.min_years) || json.min_years < 0 || json.min_years > 20) {
    return { error: "Enter the years of experience as a number from 0 to 20." };
  }
  const result = await change("/company", () => api("/me/company/jobs", { method: "POST", json }));
  if (result.error) return result;
  redirect("/company/jobs");
}

export async function closeJob(form: FormData) {
  const id = encodeURIComponent(text(form, "job_id"));
  await change("/company", () => api(`/me/company/jobs/${id}/close`, { method: "POST" }));
}

export async function addOpportunity(_: ActionState, form: FormData): Promise<ActionState> {
  const names = ["kind", "title", "organiser", "summary", "place", "url", "closes_on"] as const;
  const json = Object.fromEntries(names.map((name) => [name, text(form, name)]));
  if (!json.title || !json.organiser || !json.place || !json.closes_on) return { error: "Fill in every box to continue." };
  if (!/^https?:\/\/\S+\.\S+$/.test(json.url ?? "")) return { error: "Enter a full link that starts with https://." };
  return change("/admin", () => api("/admin/opportunities", { method: "POST", json }), "Added.");
}

export async function removeOpportunity(form: FormData) {
  const id = encodeURIComponent(text(form, "opportunity_id"));
  await change("/admin", () => api(`/admin/opportunities/${id}`, { method: "DELETE" }));
}

/** Sends the CV text to the AI service. Only called when the student presses the button that says so. */
export async function readCvWithAi(): Promise<{ draft?: CvDraft; error?: string }> {
  try {
    return { draft: await api<CvDraft>("/me/cv/read", { method: "POST", json: { use_ai: true } }) };
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
}

export type Details = {
  full_name: string;
  contact_email: string;
  phone: string;
  city: string;
  goal: string | null;
  has_degree: boolean | null;
  education: string;
  years_experience: string;
  about: string;
  experience: WorkEntry[];
};

export async function saveCvDetails(details: Details): Promise<ActionState> {
  const { full_name, years_experience, contact_email, phone, city, ...rest } = details;
  const years = Number(years_experience || "0");
  if (!full_name.trim()) return { error: "Enter your name." };
  if (contact_email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contact_email.trim())) return { error: "Check your contact email." };
  if (phone && !/^\+?[\d\s()-]{7,25}$/.test(phone.trim())) return { error: "Check your phone number. It can have digits, spaces and +." };
  if (!Number.isInteger(years) || years < 0 || years > 50) return { error: "Enter your years of experience, like 0 or 2." };
  if (rest.experience.some((work) => !work.title.trim())) return { error: "Give each job a title, or remove it." };
  const json = {
    ...rest,
    years_experience: years,
    contact_email: contact_email.trim() || null,
    phone: phone.trim() || null,
    city: city.trim() || null,
  };
  const result = await change("/home", async () => {
    await api("/me", { method: "PATCH", json: { full_name: full_name.trim() } });
    await api("/me/student", { method: "PATCH", json });
  });
  if (result.error) return result;
  redirect("/home");
}
