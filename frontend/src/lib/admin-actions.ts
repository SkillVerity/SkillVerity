"use server";

import { redirect } from "next/navigation";
import { change, isEmail, text, type ActionState } from "./action-tools";
import { api, type Rules } from "./api";

const id = (form: FormData, name: string) => encodeURIComponent(text(form, name));

export async function decideCompany(_: ActionState, form: FormData): Promise<ActionState> {
  const id = encodeURIComponent(text(form, "company_id"));
  const json = { decision: text(form, "decision"), note: text(form, "note") };
  return change(() => api(`/admin/companies/${id}/decision`, { method: "POST", json }));
}

/** Adds an opportunity, or changes the one with the given id. */
export async function saveOpportunity(_: ActionState, form: FormData): Promise<ActionState> {
  const json = {
    kind: text(form, "kind"),
    title: text(form, "title"),
    organiser: text(form, "organiser"),
    summary: text(form, "summary"),
    place: text(form, "place"),
    url: text(form, "url"),
    closes_on: text(form, "closes_on"),
  };
  if (!json.title || !json.organiser || !json.place || !json.closes_on) return { error: "Fill in every box to continue." };
  if (!/^https?:\/\/\S+\.\S+$/.test(json.url)) return { error: "Enter a full link that starts with https://." };
  const old = id(form, "opportunity_id");
  const result = await change(() =>
    old ? api(`/admin/opportunities/${old}`, { method: "PUT", json }) : api("/admin/opportunities", { method: "POST", json }),
  );
  if (result.error) return result;
  redirect("/admin/opportunities");
}

export async function removeOpportunity(form: FormData) {
  await change(() => api(`/admin/opportunities/${id(form, "opportunity_id")}`, { method: "DELETE" }));
  redirect("/admin/opportunities");
}

export async function pauseAccount(_: ActionState, form: FormData): Promise<ActionState> {
  const json = { paused: text(form, "paused") === "yes", reason: text(form, "reason") };
  if (json.paused && !json.reason) return { error: "Write a reason, so other admins know why." };
  return change(() => api(`/admin/people/${id(form, "person_id")}/pause`, { method: "PUT", json }));
}

export async function addAdmin(_: ActionState, form: FormData): Promise<ActionState> {
  const email = text(form, "email");
  if (!isEmail(email)) return { error: "Enter the email of an account that already exists." };
  return change(() => api("/admin/admins", { method: "POST", json: { email } }), "Added. They see the admin screens after they sign in again.");
}

export async function switchSource(name: string, paused: boolean): Promise<ActionState> {
  return change(() => api(`/admin/sources/${encodeURIComponent(name)}`, { method: "PUT", json: { paused } }));
}

export async function readSourceNow(name: string): Promise<ActionState> {
  return change(() => api(`/admin/sources/${encodeURIComponent(name)}/read`, { method: "POST" }), "Reading. Refresh in a few minutes.");
}

export async function decideRepeat(form: FormData) {
  const json = { first: text(form, "first"), second: text(form, "second"), same: text(form, "same") === "yes" };
  await change(() => api("/admin/repeats", { method: "POST", json }));
}

export async function addSkillName(_: ActionState, form: FormData): Promise<ActionState> {
  const json = { alias: text(form, "alias"), skill: text(form, "skill") };
  if (json.alias.length < 2) return { error: "Type the other name first." };
  if (!json.skill) return { error: "Choose the skill it means." };
  return change(() => api("/admin/skills/names", { method: "POST", json }), `Added to ${json.skill}. New CVs and job ads use it from now on.`);
}

export async function removeSkillName(form: FormData) {
  await change(() => api(`/admin/skills/names/${id(form, "alias")}`, { method: "DELETE" }));
}

/** AI writes new questions and checks them once more. This takes a few seconds. */
export async function writeQuestions(_: ActionState, form: FormData): Promise<ActionState> {
  let found = { added: 0, thrown_away: 0 };
  const result = await change(async () => {
    found = await api("/admin/questions", { method: "POST", json: { skill: text(form, "skill") } });
  });
  if (result.error) return result;
  return { done: `${found.added} new, ${found.thrown_away} thrown away` };
}

export async function saveRoadmap(_: ActionState, form: FormData): Promise<ActionState> {
  const path = `/admin/roadmaps/${id(form, "roadmap_id")}`;
  return change(() => api(path, { method: "PUT", json: { content: text(form, "content") } }), "Saved. Students see that a person checked it.");
}

export async function removeAiRoadmap(form: FormData) {
  await change(() => api(`/admin/roadmaps/${id(form, "roadmap_id")}`, { method: "DELETE" }));
}

export async function removeFoundLink(form: FormData) {
  await change(() => api(`/admin/roadmaps/links/${id(form, "link_id")}`, { method: "DELETE" }));
}

export async function decideQuestion(form: FormData) {
  const path = `/admin/questions/${id(form, "question_id")}`;
  const accept = text(form, "accept") === "yes";
  await change(() => api(accept ? `${path}/accept` : path, { method: accept ? "POST" : "DELETE" }));
}

export async function saveRules(rules: Rules, note: string): Promise<ActionState> {
  if (note.trim().length < 3) return { error: "Write in a few words what you changed." };
  return change(() => api("/admin/scoring", { method: "POST", json: { ...rules, note } }), "Saved. New scores and matches use these rules.");
}
