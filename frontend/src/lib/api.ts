import "server-only";
import { cache } from "react";
import { redirect } from "next/navigation";
import { env } from "./env";
import { createSupabase } from "./supabase";

export type Role = "student" | "employer" | "admin";

export type Company = {
  id: string;
  name: string;
  website: string;
  work_email: string;
  secp_number: string;
  city: string;
  status: "pending" | "needs_correction" | "approved" | "rejected";
  review_note: string | null;
  updated_at: string;
};

export type Student = {
  goal: string | null;
  github_username: string | null;
  leetcode_username: string | null;
  cv: { filename: string; size_bytes: number; uploaded_at: string } | null;
  visible_to_companies: boolean;
  city: string | null;
  has_degree: boolean | null;
  years_experience: number | null;
  profile_complete: boolean;
  ready_for_evaluation: boolean;
};

export type Source = "github" | "leetcode" | "cv";

export type SkillScore = {
  skill: string;
  proven: boolean;
  total: number;
  evidence: { source: Source; title: string; detail: string; worked_at: string | null; points: number }[];
} & Record<Source, number>;

export type Evaluations = {
  /** A check that is still open. The student decides which skills are theirs. */
  pending: {
    id: string;
    status: "collecting" | "review" | "failed";
    problem: string | null;
    notes: string[];
    skills: SkillScore[];
    removed_skills: string[];
  } | null;
  /** The latest scores. They stay until newer ones are confirmed. */
  scored: {
    scored_at: string;
    overall: number | null;
    notes: string[];
    /** What the student changed since, so the scores are out of date. */
    changed: "github" | "cv" | null;
    activity: { day: string; repository: string; commits: number }[];
    skills: SkillScore[];
  } | null;
};

export type Match = {
  percent: number;
  skills: { skill: string; required: boolean; score: number; proven: boolean }[];
  parts: { name: string; reason: string; points: number; max: number }[];
};

export type Job = {
  id: string;
  /** "skillverity", or the site the job came from. */
  source: string;
  title: string;
  company_name: string;
  place: string;
  employment_type: string | null;
  posted_at: string;
  match: Match;
};

export type JobDetail = Job & { description: string; source_url: string | null; apply_url: string; closed: boolean };

export type CompanyJob = {
  id: string;
  title: string;
  place: string;
  required_skills: string[];
  preferred_skills: string[];
  posted_at: string;
  expires_at: string;
  open: boolean;
};

export type Opportunity = {
  id: string;
  source: string;
  kind: "hackathon" | "competition" | "workshop" | "scholarship" | "programme";
  title: string;
  organiser: string;
  summary: string;
  place: string;
  url: string;
  starts_at: string | null;
  closes_at: string | null;
};

export type JobSource = {
  source: string;
  /** False while a site still needs its key. */
  ready: boolean;
  finished_at: string | null;
  found: number;
  problem: string | null;
};

export type Me = {
  email: string;
  role: Role | null;
  full_name: string | null;
  student: Student | null;
  company: Company | null;
};

/** An answer from the API that is safe to show to the person. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

async function accessToken(): Promise<string | null> {
  const supabase = await createSupabase();
  // The API checks the token itself, so reading it from the cookie is enough here.
  const { data } = await supabase.auth.getSession();
  return data.session?.access_token ?? null;
}

export async function api<T>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const token = await accessToken();
  if (!token) redirect("/sign-in");
  const { json, ...options } = init;
  const headers = new Headers({ Authorization: `Bearer ${token}` });
  if (json !== undefined) headers.set("Content-Type", "application/json");

  const response = await fetch(`${env.apiUrl}${path}`, {
    ...options,
    headers,
    body: json === undefined ? options.body : JSON.stringify(json),
    cache: "no-store",
    signal: AbortSignal.timeout(40_000),
  });
  if (response.status === 204) return undefined as T;
  if (response.ok) return response.json() as Promise<T>;
  const body: unknown = await response.json().catch(() => null);
  const detail = body && typeof body === "object" && "detail" in body ? body.detail : null;
  throw new ApiError(
    response.status,
    typeof detail === "string" ? detail : "Something is not right. Check what you entered and try again.",
  );
}

export const HOME: Record<Role, string> = { student: "/home", employer: "/company", admin: "/admin" };

/** The signed-in person, or null. Asked once per page, however many parts need it. */
export const getMe = cache(async (): Promise<Me | null> => {
  if (!(await accessToken())) return null;
  try {
    return await api<Me>("/me");
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
});

/** Use at the top of every signed-in page. Sends people to the page that is theirs. */
export async function requireMe<R extends Role>(role: R): Promise<Me & { role: R; full_name: string }> {
  const me = await getMe();
  if (!me) redirect("/sign-in");
  if (!me.role) redirect("/welcome");
  if (me.role !== role) redirect(HOME[me.role]);
  return me as Me & { role: R; full_name: string };
}

export async function redirectIfSignedIn() {
  const me = await getMe();
  if (me) redirect(me.role ? HOME[me.role] : "/welcome");
}
