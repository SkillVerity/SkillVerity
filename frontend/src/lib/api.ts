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
  about: string;
  hide_names: boolean;
  ask_reason: boolean;
  approved_at: string | null;
};

export type WorkEntry = { title: string; company: string; period: string; summary: string };

/** What was read from a CV. The student checks it before anything is saved. */
export type CvDraft = {
  full_name: string;
  contact_email: string;
  phone: string;
  city: string;
  goal: string | null;
  has_degree: boolean | null;
  education: string;
  years_experience: number | null;
  about: string;
  experience: WorkEntry[];
  skills: string[];
  by_ai: boolean;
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
  contact_email: string | null;
  phone: string | null;
  about: string;
  education: string;
  experience: WorkEntry[];
  profile_complete: boolean;
  ready_for_evaluation: boolean;
  /** Decisions and invitations of companies since the student last looked. */
  new_updates: number;
  /** Whether the student lets us read private projects. "not_ready" until SkillVerity has its GitHub App. */
  private_projects: "not_ready" | "off" | "on";
};

export type Source = "github" | "quiz" | "leetcode" | "cv";

export type QuizList = {
  skills: {
    skill: string;
    total: number;
    proven: boolean;
    in_goal: boolean;
    best: number | null;
    best_on: string | null;
    /** When the same quiz can be taken again. Null when it can be taken now. */
    again_at: string | null;
  }[];
  open_id: string | null;
  left_today: number;
  ai: boolean;
  ai_service: string;
};

export type QuizQuestion = {
  kind: "choice" | "theory" | "code";
  text: string;
  /** Code that belongs to a multiple choice question. */
  code: string;
  options: string[];
  /** python, javascript or sql. Empty when the code cannot run here. */
  language: string;
  start: string;
  examples: { given: string; result: string }[];
  setup: string;
};

export type Quiz = {
  id: string;
  skill: string;
  status: "open" | "marking" | "done";
  seconds_left: number;
  questions: QuizQuestion[];
  /** The answer to each question, by its number from 0. */
  answers: Record<string, string>;
  percent: number | null;
  marks: { kind: QuizQuestion["kind"]; mark: number | null; note: string; missed: string[] }[];
};

export type CodeResult = { checks: { passed: boolean; given: string; expected: string; got: string }[]; printed: string };

export type SkillScore = {
  skill: string;
  proven: boolean;
  total: number;
  /** How many of the GitHub points come from private projects only. */
  private_points: number;
  /** Companies never get the private ones. */
  evidence: { source: Source; title: string; detail: string; worked_at: string | null; points: number; private: boolean }[];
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
    changed: "github" | "cv" | "old" | "private_on" | "private_off" | null;
    activity: { day: string; repository: string; commits: number }[];
    skills: SkillScore[];
    /** The most each source could give at the time of the check. */
    source_points: Partial<Record<Source, number>>;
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
  internship: boolean;
  match: Match;
};

export type Stage = "new" | "shortlisted" | "invited" | "hired" | "not_selected" | "withdrawn";

export type JobDetail = Job & {
  description: string;
  source_url: string | null;
  /** Empty for jobs posted here, where students apply inside SkillVerity. */
  apply_url: string | null;
  about_company: string;
  closed: boolean;
  can_apply: boolean;
  stage: Stage | null;
};

type Decided = { decision: Stage; by: string; reason: string; at: string };

export type Interview = {
  id: string;
  application_id: string;
  name: string;
  job_title: string;
  starts_at: string;
  place: "online" | "office";
  details: string;
  status: "waiting" | "accepted" | "declined" | "another_time" | "cancelled";
};

type Question = { skill: string; text: string; covers: string[] };

export type Candidate = {
  id: string;
  job_id: string;
  job_title: string;
  /** "Candidate A" while names are hidden. */
  name: string;
  names_hidden: boolean;
  study: string;
  experience: string;
  city: string;
  stage: Stage;
  applied_at: string;
  match: Match;
};

export type CandidateDetail = Candidate & {
  about: string;
  education: string;
  work: WorkEntry[];
  /** Only after the company has invited the person. */
  contact: string[];
  proof: SkillScore[];
  history: Decided[];
  interview: Interview | null;
  question: Question | null;
};

export type RecordedDecision = {
  at: string;
  name: string;
  job_title: string;
  decision: Stage;
  by: string;
  names_hidden: boolean;
  reason: string;
};

export type Overview = {
  waiting: Candidate[];
  waiting_count: number;
  jobs: CompanyJob[];
  interviews_this_week: number;
  next_interview: Interview | null;
  next_question: Question | null;
  decisions: RecordedDecision[];
};

export type Person = {
  id: string;
  name: string;
  study: string;
  city: string;
  average: number;
  skills: Match["skills"];
  state: "invited" | "applied" | null;
};

export type Report = {
  applied: number;
  shortlisted: number;
  invited: number;
  hired: number;
  missing: { skill: string; missing: number; people: number }[];
  decisions: RecordedDecision[];
};

export type TeamMember = { id: string | null; name: string | null; email: string; owner: boolean; joined: boolean };

export type Applications = {
  applications: { id: string; job: Job; stage: Stage; applied_at: string; history: Decided[]; interview: Interview | null }[];
  invites: { job: Job; invited_at: string }[];
};

export type CompanyJob = {
  id: string;
  title: string;
  place: string;
  required_skills: string[];
  preferred_skills: string[];
  posted_at: string;
  expires_at: string;
  open: boolean;
  hide_names: boolean;
  counts: Partial<Record<Stage, number>>;
};

/** A free page or video that teaches something. */
export type LearningLink = { kind: "doc" | "read" | "do" | "watch"; title: string; source: string; url: string; views: number | null; likes: number | null; by_ai: boolean };

type NotePart = { title: string; text: string; example: string };
/** What AI explained about a topic. */
export type TopicNote = { purpose: string; parts: NotePart[]; more: NotePart[]; mistake: string };

/** What AI wrote for this student. With a problem, the rest is empty. */
export type RoadAdvice = {
  making: boolean;
  problem: string;
  summary: string;
  focus: { step: string; title: string; why: string }[];
  project_title: string;
  project: string;
  made_at: string;
};

export type RoadLevel = "basic" | "medium" | "advanced";

/** One thing to learn, or the project at the end of a level. */
export type RoadTopic = {
  id: string;
  title: string;
  is_project: boolean;
  goal: string;
  /** What is special for this student. Empty when there is nothing to say. */
  why: string;
  hours: number;
  done: boolean;
  /** For a project: what it must be able to do. */
  subtopics: string[];
  links: LearningLink[];
  note: TopicNote | null;
};

export type Roadmap = {
  skill: string;
  score: number;
  for_myself: boolean;
  hours_a_day: number;
  /** AI made this roadmap, and an admin checked it or not. */
  by_ai: boolean;
  checked: boolean;
  links_coming: boolean;
  /** We have a quiz and a score for this skill. */
  measured: boolean;
  advice: RoadAdvice | null;
  paid: LearningLink[];
  start: RoadLevel;
  /** The level that the score suggests. */
  suggested: RoadLevel;
  why: string[];
  needs: { skill: string; level: RoadLevel; score: number; ready: boolean }[];
  levels: { name: RoadLevel; before_start: boolean; topics: RoadTopic[] }[];
};

export type Roadmaps = {
  /** Skills that jobs ask for, with the best job for each. The job is empty when the goal asks for it. */
  wanted: { skill: string; job: string }[];
  others: string[];
  roadmaps: Roadmap[];
  links_checked_at: string | null;
  /** What this student asked AI to make in the last hour. */
  asked: { asked: string; skill: string | null; problem: string | null }[];
  /** Who gets the text when AI is used. Empty: there is no AI. */
  ai: string;
};

export type Trend = {
  skill: string;
  /** People in Pakistan who pushed code in it, for every quarter of the page. */
  developers: number[];
  score: number;
  /** How many of the student's matched jobs name it. */
  jobs: number;
};

export type Trends = {
  quarters: { year: number; quarter: number }[];
  trends: Trend[];
  matched_jobs: number;
  checked_at: string | null;
};

export type PracticeAnswer = {
  id: string;
  skill: string;
  question: string;
  by_voice: boolean;
  /** False when the student compared the answer with the points. */
  by_ai: boolean;
  covered: string[];
  missed: string[];
  follow_up: string;
  created_at: string;
};

export type Practice = {
  skills: { skill: string; questions: string[] }[];
  past: PracticeAnswer[];
  ai: boolean;
  ai_service: string;
};

export type Update = {
  kind: "decision" | "invite" | "scores";
  at: string;
  new: boolean;
  decision: Stage | null;
  company: string;
  job_title: string;
  place: string;
  job_id: string | null;
  first: boolean;
  /** The biggest change first. */
  changes: { skill: string; before: number; now: number }[];
};

export type ShareChoice = {
  show_city: boolean;
  show_unproven: boolean;
  show_other_skills: boolean;
  show_links: boolean;
  /** Empty: until the student stops it. */
  days: 7 | 30 | null;
};

/** The page with scores that a student can share. */
export type Sheet = {
  name: string;
  goal: string | null;
  city: string | null;
  study: string;
  overall: number | null;
  skills: { skill: string; total: number; proven: boolean; in_goal: boolean; repositories: number; private_points: number; cv_lines: number }[];
  links: string[];
  scored_at: string;
};

export type Share = { sheet: Sheet | null; token: string | null; expires_at: string | null; chosen: ShareChoice | null };

export type Opportunity = {
  id: string;
  source: string;
  kind: "hackathon" | "competition" | "internship" | "scholarship" | "programme" | "workshop" | "event";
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
  paused: boolean;
  /** What students can see now from this source. */
  shown: number;
};

export type AdminCompany = Company & { contact_name: string; jobs: number; updated_at: string };

export type PersonRow = {
  id: string;
  name: string;
  email: string;
  role: Role;
  github: boolean;
  leetcode: boolean;
  cv: boolean;
  applied: boolean;
  joined_at: string;
  paused: boolean;
};

type JobSummary = Pick<Job, "id" | "source" | "title" | "company_name" | "place" | "posted_at"> & { required_skills: string[] };
export type Repeat = { first: JobSummary; second: JobSummary };

export type AdminSkills = {
  skills: { skill: string; names: string[]; added: string[]; open_jobs: number }[];
  words: { word: string; jobs: number }[];
};

/** The rules that an admin can change. All of them are whole numbers from 0 to 100. */
export type Rules = Record<
  "required" | "preferred" | "experience" | "education" | "location" | "after_month" | "after_half_year" | "after_year",
  number
>;

export type Scoring = {
  current: Rules;
  source_points: Record<Source, number>;
  proven_from: number;
  versions: { id: number; note: string; by: string; at: string; rules: Rules }[];
};

export type LogRow = {
  id: number;
  at: string;
  action: string;
  details: Record<string, unknown>;
  by: string;
  role: string;
  company: string;
};

export type AdminQuestions = {
  skills: { skill: string; ready: number; by_ai: number; waiting: number }[];
  /** With the right answer, so only for an admin. */
  waiting: { id: number; skill: string; text: string; code: string; right: string; wrong: string[] }[];
  ai: boolean;
};

export type AdminRoadmaps = {
  ai: boolean;
  youtube: boolean;
  roadmaps: {
    id: number;
    name: string;
    status: "writing" | "linking" | "ready" | "failed";
    problem: string | null;
    accepted: boolean;
    content: string;
    created_at: string;
  }[];
  replaced: { id: number; topic: string; old: string; title: string; url: string }[];
  gone: string[];
  explained: number;
  topics: number;
};

export type AdminHome = {
  companies_waiting: number;
  oldest_company: string;
  oldest_since: string | null;
  repeats: number;
  problems: JobSource[];
  students: number;
  /** New students in each of the last twelve weeks, oldest first. */
  weeks: number[];
  connected: number;
  proved: number;
  applied: number;
  shortlisted: number;
  sources: JobSource[];
  activity: LogRow[];
};

export type Me = {
  email: string;
  role: Role | null;
  full_name: string | null;
  student: Student | null;
  company: Company | null;
  /** False for a teammate, who can decide but not change the company. */
  owns_company: boolean;
  /** The company that asked this person to join its team. */
  team_invite: string | null;
  /** An admin paused this account, so every page is closed. */
  paused: boolean;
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

/** For the few pages that need no sign-in. */
async function publicApi<T>(path: string): Promise<T | null> {
  const response = await fetch(`${env.apiUrl}${path}`, { cache: "no-store", signal: AbortSignal.timeout(40_000) });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`The page could not be read: ${response.status}`);
  return response.json() as Promise<T>;
}

/** The page behind a shared link. */
export const getShared = (token: string) => publicApi<Sheet>(`/shared/${encodeURIComponent(token)}`);

export type Adzuna = {
  /** False until ADZUNA_LIVE is on and the key is in the .env file. */
  ready: boolean;
  problem: boolean;
  jobs: { id: string; title: string; company: string; place: string; summary: string; url: string; posted_at: string }[];
};

export const getAdzuna = (query: URLSearchParams) => publicApi<Adzuna>(`/adzuna?${query}`);

export const HOME: Record<Role, string> = { student: "/home", employer: "/company/home", admin: "/admin" };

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
  if (me.paused) redirect("/paused");
  if (!me.role) redirect("/welcome");
  if (me.role !== role) redirect(HOME[me.role]);
  return me as Me & { role: R; full_name: string };
}

/**
 * Asks who is signed in and what the page shows at the same time, so that a page waits only once.
 * The first answer wins: someone with another role is sent away before a refusal can show.
 */
export async function requireMeWith<R extends Role, T>(role: R, data: Promise<T>) {
  data.catch(() => {}); // It is awaited below. This only stops a warning when we leave before that.
  const me = await requireMe(role);
  return [me, await data] as const;
}

export async function requireCompanyWith<T>(data: Promise<T>) {
  data.catch(() => {});
  const me = await requireCompany();
  return [me, await data] as const;
}

/** Use at the top of every company page that opens only after the company was checked. */
export async function requireCompany() {
  const me = await requireMe("employer");
  if (me.company?.status !== "approved") redirect("/company");
  return { ...me, company: me.company };
}

export async function redirectIfSignedIn() {
  const me = await getMe();
  if (me) redirect(me.role ? HOME[me.role] : "/welcome");
}
