"use server";

import { redirect } from "next/navigation";
import { attempt, change, text, type ActionState } from "./action-tools";
import { api, type CodeResult, type Quiz } from "./api";

const path = (id: string) => `/me/quizzes/${encodeURIComponent(id)}`;

export async function startQuiz(_: ActionState, form: FormData): Promise<ActionState> {
  let id = "";
  const result = await change(async () => {
    ({ id } = await api<Quiz>("/me/quizzes", { method: "POST", json: { skill: text(form, "skill") } }));
  });
  if (result.error) return result;
  redirect(`/quizzes/${id}`);
}

export async function saveAnswers(id: string, answers: Record<string, string>): Promise<ActionState> {
  const { error } = await attempt(() => api(`${path(id)}/answers`, { method: "PUT", json: { answers } }));
  return { error };
}

export async function runAnswer(id: string, question: number, code: string) {
  return attempt(() => api<CodeResult>(`${path(id)}/run`, { method: "POST", json: { question, code } }));
}

/** Saves the last answers, then hands in the quiz. When the time is over, the saved ones count. */
export async function finishQuiz(id: string, answers?: Record<string, string>): Promise<ActionState> {
  if (answers) await saveAnswers(id, answers);
  return change(() => api(`${path(id)}/finish`, { method: "POST" }));
}
