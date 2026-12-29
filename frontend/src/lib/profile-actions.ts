"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api, ApiError, requireMe } from "./api";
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
    options: { redirectTo: `${env.siteUrl}/auth/callback`, skipBrowserRedirect: true },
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
