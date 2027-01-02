"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { attempt, change, text, type ActionState } from "./action-tools";
import { api, type PracticeAnswer, type Share, type ShareChoice } from "./api";

export async function openRoadmap(_: ActionState, form: FormData): Promise<ActionState> {
  const skill = text(form, "skill");
  const for_myself = text(form, "for") === "myself";
  if (!skill) return { error: for_myself ? "Type a skill first." : "Choose a skill first." };
  // Without a level, the score decides where the roadmap starts.
  const json = { skill, for_myself, level: text(form, "level") || null };
  // A skill without a roadmap: AI makes one.
  const isNew = text(form, "new") === "yes";
  const result = await change(() => api(isNew ? "/me/roadmaps/ask" : "/me/roadmaps", { method: "POST", json }));
  if (result.error) return result;
  redirect(`/roadmaps?${isNew ? "asked" : "skill"}=${encodeURIComponent(skill)}#roadmap`);
}

export async function askAdvice(_: ActionState, form: FormData): Promise<ActionState> {
  return change(() => api("/me/roadmaps/advice", { method: "POST", json: { skill: text(form, "skill") } }));
}

/** AI explains the subtopics of a topic. This takes a few seconds the first time. */
export async function explainTopic(_: ActionState, form: FormData): Promise<ActionState> {
  return change(() => api("/me/roadmaps/explain", { method: "POST", json: { step: text(form, "step") } }));
}

/** Changes only the estimate of how long it takes. */
export async function setPace(skill: string, hours_a_day: number): Promise<ActionState> {
  return change(() => api("/me/roadmaps/pace", { method: "PUT", json: { skill, hours_a_day } }));
}

export async function markStep(_: ActionState, form: FormData): Promise<ActionState> {
  const json = { step: text(form, "step"), done: text(form, "done") === "yes" };
  return change(() => api("/me/roadmaps/steps", { method: "PUT", json }));
}

export async function removeRoadmap(form: FormData) {
  await change(() => api(`/me/roadmaps/${encodeURIComponent(text(form, "skill"))}`, { method: "DELETE" }));
  redirect("/roadmaps");
}

type Answered = { answer?: PracticeAnswer; error?: string };

/** Sends an answer to the question of a skill, or to the follow-up of an earlier answer. */
export async function answerQuestion(json: {
  skill: string;
  question: number;
  follow_up_of: string | null;
  answer: string;
  by_voice: boolean;
}): Promise<Answered> {
  if (json.answer.trim().length < 10) return { error: "Write a sentence or two first." };
  const { value, error } = await attempt(() => api<PracticeAnswer>("/me/practice", { method: "POST", json }));
  if (value) revalidatePath("/interviews");
  return { answer: value, error };
}

/** Without an AI service, the student says which points the answer covered. */
export async function markCovered(id: string, covered: string[]): Promise<ActionState> {
  return change(() => api(`/me/practice/${encodeURIComponent(id)}/covered`, { method: "PUT", json: { covered } }));
}

export async function markUpdatesRead() {
  await change(() => api("/me/updates/read", { method: "POST" }));
}

export async function sharePage(json: ShareChoice): Promise<{ share?: Share; error?: string }> {
  const { value, error } = await attempt(() => api<Share>("/me/share", { method: "PUT", json }));
  if (value) revalidatePath("/profile/share");
  return { share: value, error };
}

export async function stopSharing() {
  await change(() => api("/me/share", { method: "DELETE" }));
}
