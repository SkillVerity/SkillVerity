"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api, ApiError, type PracticeAnswer, type Share, type ShareChoice } from "./api";

export type LearningState = { error?: string };

export async function openRoadmap(_: LearningState, form: FormData): Promise<LearningState> {
  const skill = String(form.get("skill") ?? "").trim();
  const for_myself = form.get("for") === "myself";
  if (!skill) return { error: for_myself ? "Type a skill first." : "Choose a skill first." };
  try {
    await api("/me/roadmaps", { method: "POST", json: { skill, for_myself, hours_a_week: Number(form.get("hours")) } });
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
  revalidatePath("/roadmaps");
  redirect(`/roadmaps?skill=${encodeURIComponent(skill)}#roadmap`);
}

export async function markStep(_: LearningState, form: FormData): Promise<LearningState> {
  try {
    await api("/me/roadmaps/steps", { method: "PUT", json: { step: String(form.get("step")), done: form.get("done") === "yes" } });
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
  revalidatePath("/roadmaps");
  return {};
}

export async function removeRoadmap(form: FormData) {
  await api(`/me/roadmaps/${encodeURIComponent(String(form.get("skill")))}`, { method: "DELETE" });
  revalidatePath("/roadmaps");
  redirect("/roadmaps");
}

export type Answered = { answer?: PracticeAnswer; error?: string };

/** Sends an answer to the question of a skill, or to the follow-up of an earlier answer. */
export async function answerQuestion(json: {
  skill: string;
  question: number;
  follow_up_of: string | null;
  answer: string;
  by_voice: boolean;
}): Promise<Answered> {
  if (json.answer.trim().length < 10) return { error: "Write a sentence or two first." };
  try {
    const answer = await api<PracticeAnswer>("/me/practice", { method: "POST", json });
    revalidatePath("/interviews");
    return { answer };
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
}

/** Without an AI service, the student says which points the answer covered. */
export async function markCovered(id: string, covered: string[]): Promise<Answered> {
  try {
    const answer = await api<PracticeAnswer>(`/me/practice/${encodeURIComponent(id)}/covered`, { method: "PUT", json: { covered } });
    revalidatePath("/interviews");
    return { answer };
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
}

export async function markUpdatesRead() {
  await api("/me/updates/read", { method: "POST" });
  revalidatePath("/", "layout");
}

export async function sharePage(choice: ShareChoice): Promise<{ share?: Share; error?: string }> {
  try {
    const share = await api<Share>("/me/share", { method: "PUT", json: choice });
    revalidatePath("/profile/share");
    return { share };
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
}

export async function stopSharing() {
  await api("/me/share", { method: "DELETE" });
  revalidatePath("/profile/share");
}
