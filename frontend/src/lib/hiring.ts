import type { Candidate, Stage } from "./api";

/** Words and dates that several hiring pages share. Safe to use in the browser. */
export const STAGE_NAMES: Record<Stage, string> = {
  new: "New",
  shortlisted: "Shortlisted",
  invited: "Invited",
  hired: "Hired",
  not_selected: "Not selected",
  withdrawn: "Withdrawn",
};

export const DECISION_NAMES: Partial<Record<Stage, string>> = {
  shortlisted: "Shortlisted",
  invited: "Invited to interview",
  hired: "Hired",
  not_selected: "Not selected",
};

export const list = new Intl.ListFormat("en-GB", { type: "conjunction" });

const zone = { timeZone: "Asia/Karachi" } as const;
const day = new Intl.DateTimeFormat("en-GB", { ...zone, day: "numeric", month: "long" });
const clock = new Intl.DateTimeFormat("en-GB", { ...zone, hour: "2-digit", minute: "2-digit" });
const weekday = new Intl.DateTimeFormat("en-GB", { ...zone, weekday: "long" });
const isoDay = (date: Date) => date.toLocaleDateString("en-CA", zone);

export const dayOf = (iso: string) => {
  const today = new Date();
  if (isoDay(new Date(iso)) === isoDay(today)) return "Today";
  if (isoDay(new Date(iso)) === isoDay(new Date(today.getTime() - 86_400_000))) return "Yesterday";
  return day.format(new Date(iso));
};
export const timeOf = (iso: string) => clock.format(new Date(iso));
export const weekdayOf = (iso: string) => weekday.format(new Date(iso));
/** Such as "Wednesday 30 December, 11:00". */
export const momentOf = (iso: string) => `${weekdayOf(iso)} ${day.format(new Date(iso))}, ${timeOf(iso)}`;

/** Such as "3 of 4 proven, not Docker". */
export function provenLine(match: Candidate["match"]) {
  const needed = match.skills.filter((skill) => skill.required);
  const missing = needed.filter((skill) => !skill.proven).map((skill) => skill.skill);
  if (!missing.length) return needed.length === 1 ? "The required skill is proven" : `All ${needed.length} required skills proven`;
  const proven = needed.length - missing.length;
  return `${proven} of ${needed.length} proven, not ${missing.length > 2 ? `${missing.length} others` : list.format(missing)}`;
}

export const people = (count: number) => `${count} ${count === 1 ? "person" : "people"}`;

/** The two views of a student's jobs. */
export const jobTabs = (current: "jobs" | "applications") => [
  { label: "Jobs for you", href: "/jobs", current: current === "jobs" },
  { label: "Your applications", href: "/jobs/applications", current: current === "applications" },
];
