"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api, ApiError } from "./api";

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
