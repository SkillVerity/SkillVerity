"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api, ApiError } from "./api";
import type { ActionState } from "./profile-actions";

const text = (form: FormData, name: string) => {
  const value = form.get(name);
  return typeof value === "string" ? value.trim() : "";
};
const id = (form: FormData, name: string) => encodeURIComponent(text(form, name));

async function change(run: () => Promise<unknown>, done?: string): Promise<ActionState> {
  let error: string | undefined;
  try {
    await run();
  } catch (problem) {
    if (!(problem instanceof ApiError)) throw problem;
    error = problem.message;
  }
  // Also after a refusal, because it usually means that someone else changed something first.
  revalidatePath("/", "layout");
  return error ? { error } : { done };
}

export async function decide(_: ActionState, form: FormData): Promise<ActionState> {
  const json = { decision: text(form, "decision"), reason: text(form, "reason") };
  return change(() => api(`/me/company/candidates/${id(form, "application_id")}/decision`, { method: "POST", json }), "Saved.");
}

export async function setHideNames(jobId: string, hide: boolean) {
  await change(() => api(`/me/company/jobs/${encodeURIComponent(jobId)}/hide-names`, { method: "PUT", json: { hide } }));
}

export async function inviteToApply(_: ActionState, form: FormData): Promise<ActionState> {
  const json = { job_id: text(form, "job_id"), person_id: text(form, "person_id") };
  return change(() => api("/me/company/invites", { method: "POST", json }));
}

export async function inviteToInterview(_: ActionState, form: FormData): Promise<ActionState> {
  const [day, hour] = [text(form, "day"), text(form, "hour")];
  if (!text(form, "application_id")) return { error: "Choose a person from your shortlist." };
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || !/^\d{2}$/.test(hour)) return { error: "Choose a day and a time." };
  const json = {
    application_id: text(form, "application_id"),
    // Interview times are always Pakistani time, whatever the computer is set to.
    starts_at: `${day}T${hour}:00:00+05:00`,
    place: text(form, "place") === "office" ? "office" : "online",
    details: text(form, "details"),
  };
  return change(() => api("/me/company/interviews", { method: "POST", json }), "Invitation sent.");
}

export async function cancelInterview(form: FormData) {
  await change(() => api(`/me/company/interviews/${id(form, "interview_id")}/cancel`, { method: "POST" }));
}

export async function saveCompany(_: ActionState, form: FormData): Promise<ActionState> {
  const json = {
    about: text(form, "about"),
    hide_names: form.get("hide_names") === "on",
    ask_reason: form.get("ask_reason") === "on",
  };
  return change(() => api("/me/company", { method: "PATCH", json }), "Saved.");
}

export async function addToTeam(_: ActionState, form: FormData): Promise<ActionState> {
  const email = text(form, "email");
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { error: "Enter a work email." };
  return change(() => api("/me/company/team", { method: "POST", json: { email } }), "Added.");
}

export async function removeFromTeam(form: FormData) {
  await change(() => api(`/me/company/team/${id(form, "member_id")}`, { method: "DELETE" }));
}

export async function joinTeam(): Promise<ActionState> {
  const result = await change(() => api("/me/company/join", { method: "POST" }));
  if (result.error) return result;
  redirect("/company/home");
}

export async function applyForJob(_: ActionState, form: FormData): Promise<ActionState> {
  const result = await change(() => api(`/me/jobs/${id(form, "job_id")}/apply`, { method: "POST" }));
  if (result.error) return result;
  redirect("/jobs/applications");
}

export async function dismissInvite(form: FormData) {
  await change(() => api(`/me/jobs/${id(form, "job_id")}/dismiss-invite`, { method: "POST" }));
}

export async function withdraw(_: ActionState, form: FormData): Promise<ActionState> {
  return change(() => api(`/me/applications/${id(form, "application_id")}/withdraw`, { method: "POST" }));
}

export async function answerInterview(_: ActionState, form: FormData): Promise<ActionState> {
  const json = { answer: text(form, "answer") };
  return change(() => api(`/me/interviews/${id(form, "interview_id")}/answer`, { method: "POST", json }));
}
