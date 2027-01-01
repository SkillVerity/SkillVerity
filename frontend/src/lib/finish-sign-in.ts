import "server-only";
import type { User } from "@supabase/supabase-js";
import { api, ApiError, HOME, type Me } from "./api";
import { readArea, writeArea } from "./area-cookie";
import { clearNote, readNote } from "./sign-up-cookie";

const text = (value: unknown) => (typeof value === "string" ? value.trim().slice(0, 120) : "");

/** Creates the profile on the first sign-in, and returns the page to open. */
export async function finishSignIn(user: User): Promise<string> {
  const known = await readArea(user.id);
  if (known) {
    await clearNote();
    return HOME[known];
  }
  const note = await readNote();
  let me = await api<Me>("/me");
  if (!me.role) {
    const role = note.role ?? user.user_metadata.role;
    if (role !== "student" && role !== "employer") return "/welcome";
    const fullName =
      text(user.user_metadata.full_name) || text(user.user_metadata.name) || text(note.fullName) || "New member";
    try {
      me = await api<Me>("/me", { method: "POST", json: { role, full_name: fullName } });
    } catch (error) {
      if (error instanceof ApiError) return "/welcome";
      throw error;
    }
  }
  await clearNote();
  if (me.role) await writeArea(user.id, me.role);
  return me.role ? HOME[me.role] : "/welcome";
}
