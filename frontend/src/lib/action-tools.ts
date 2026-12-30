import "server-only";
import { revalidatePath } from "next/cache";
import { ApiError } from "./api";

/** What the forms that change something have in common. */
export type ActionState = { error?: string; done?: string };

export const text = (form: FormData, name: string) => {
  const value = form.get(name);
  return typeof value === "string" ? value.trim() : "";
};
export const isEmail = (value: string) => value.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);

/** Asks the API. A refusal comes back as a sentence for the person, and anything else is a real failure. */
export async function attempt<T>(run: () => Promise<T>): Promise<{ value?: T; error?: string }> {
  try {
    return { value: await run() };
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
}

/** Runs one change, then shows every page again with fresh details. */
export async function change(run: () => Promise<unknown>, done?: string): Promise<ActionState> {
  const { error } = await attempt(run);
  // Also after a refusal, because it usually means that someone else changed something first.
  revalidatePath("/", "layout");
  return error ? { error } : { done };
}
