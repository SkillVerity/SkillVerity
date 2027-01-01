import "server-only";
import { cookies } from "next/headers";
import type { Role } from "./api";

/**
 * Remembers which area an account opened last time on this computer, so that signing in again
 * does not wait for a lookup. It is only a hint for where to go: every page and the API still check
 * the account and its role themselves.
 */
const NAME = "sv_area";
const ROLES: Role[] = ["student", "employer", "admin"];

export async function readArea(userId: string): Promise<Role | undefined> {
  const [id, role] = ((await cookies()).get(NAME)?.value ?? "").split(".");
  return id === userId ? ROLES.find((item) => item === role) : undefined;
}

export async function writeArea(userId: string, role: Role) {
  (await cookies()).set(NAME, `${userId}.${role}`, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    maxAge: 60 * 60 * 24 * 180,
    path: "/",
  });
}
