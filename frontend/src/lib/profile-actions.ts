"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api, ApiError, requireMe, type Match } from "./api";
import { env } from "./env";
import { createSupabase } from "./supabase";

export type ActionState = { error?: string; done?: string };

const text = (form: FormData, name: string) => {
  const value = form.get(name);
  return typeof value === "string" ? value.trim() : "";
};

/** Runs one change, then shows the page again with fresh details. */
async function change(path: string, run: () => Promise<unknown>, done?: string): Promise<ActionState> {
  try {
    await run();
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
  revalidatePath(path);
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
    redirect("/profile?notice=github-failed");
  }
  redirect(data.url);
}

export async function uploadCv(_: ActionState, form: FormData): Promise<ActionState> {
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: "Choose a PDF or Word (.docx) file." };
  const body = new FormData();
  body.set("file", file);
  return change("/profile", () => api("/me/cv", { method: "PUT", body }));
}

export async function removeCv(): Promise<ActionState> {
  return change("/profile", () => api("/me/cv", { method: "DELETE" }));
}

export async function saveLeetCode(_: ActionState, form: FormData): Promise<ActionState> {
  const username = text(form, "leetcode_username");
  if (username && !/^[A-Za-z0-9_-]{1,40}$/.test(username)) {
    return { error: "Enter only your username, not a link. It has letters, numbers, - or _." };
  }
  return change("/profile", () =>
    api("/me/student", { method: "PATCH", json: { leetcode_username: username || null } }),
  );
}

export async function saveGoal(form: FormData) {
  await change("/profile", () => api("/me/student", { method: "PATCH", json: { goal: text(form, "goal") } }));
}

export async function saveVisibility(form: FormData) {
  const visible = text(form, "visible") === "yes";
  await change("/profile", () =>
    api("/me/student", { method: "PATCH", json: { visible_to_companies: visible } }),
  );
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
  return change("/scores", () => api("/me/evaluation", { method: "POST" }));
}

export async function confirmSkills(_: ActionState, form: FormData): Promise<ActionState> {
  const json = {
    evaluation_id: text(form, "evaluation_id"),
    removed_skills: form.getAll("removed").filter((value) => typeof value === "string"),
  };
  return change("/scores", () => api("/me/evaluation/confirm", { method: "POST", json }));
}

/** The details that job matching compares besides skills. */
export async function saveAbout(_: ActionState, form: FormData): Promise<ActionState> {
  const degree = text(form, "has_degree");
  const years = Number(text(form, "years_experience") || "0");
  if (!Number.isInteger(years) || years < 0 || years > 50) return { error: "Enter your years of experience, like 0 or 2." };
  const json = {
    city: text(form, "city") || null,
    has_degree: degree === "yes" ? true : degree === "no" ? false : null,
    years_experience: years,
  };
  return change("/profile", () => api("/me/student", { method: "PATCH", json }), "Saved.");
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
    apply_url: text(form, "apply_url"),
    remote: form.get("remote") === "on",
    needs_degree: form.get("needs_degree") === "on",
    min_years: Number(text(form, "min_years") || "0"),
    required_skills: form.getAll("required"),
    preferred_skills: form.getAll("preferred"),
  };
  if (!json.title || !json.city || !json.description) return { error: "Fill in the job title, city and job ad." };
  if (!/^(https?:\/\/\S+\.\S+|[^\s@]+@[^\s@]+\.[^\s@]+)$/.test(json.apply_url)) {
    return { error: "Say where to apply: a link that starts with https://, or an email address." };
  }
  if (!json.required_skills.length) return { error: "Mark at least one skill as required." };
  if (!Number.isInteger(json.min_years) || json.min_years < 0 || json.min_years > 20) {
    return { error: "Enter the years of experience as a number from 0 to 20." };
  }
  const result = await change("/company/jobs", () => api("/me/company/jobs", { method: "POST", json }));
  if (result.error) return result;
  redirect("/company/jobs");
}

export async function closeJob(form: FormData) {
  const id = encodeURIComponent(text(form, "job_id"));
  await change("/company/jobs", () => api(`/me/company/jobs/${id}/close`, { method: "POST" }));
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
