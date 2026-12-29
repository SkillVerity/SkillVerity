import "server-only";
import { cookies } from "next/headers";

/**
 * Remembers what someone typed or chose while they leave to confirm an email or
 * sign in with GitHub. Kept in a short-lived cookie so it never shows in an address.
 */
export type SignUpNote = {
  role?: "student" | "employer";
  fullName?: string;
  email?: string;
  /** Set when the next sign-in link is for choosing a new password. */
  resetPassword?: boolean;
};

const NAME = "sv_sign_up";

export async function readNote(): Promise<SignUpNote> {
  try {
    const note: unknown = JSON.parse((await cookies()).get(NAME)?.value ?? "{}");
    return note && typeof note === "object" ? note : {};
  } catch {
    return {};
  }
}

export async function writeNote(note: SignUpNote) {
  (await cookies()).set(NAME, JSON.stringify(note), {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    maxAge: 60 * 60,
    path: "/",
  });
}

export async function clearNote() {
  (await cookies()).delete(NAME);
}
