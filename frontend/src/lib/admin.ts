import type { LogRow } from "./api";
import { sourceName } from "./sources";

/** What each action in the record means, in plain words. {name} is filled in from its details. */
const ACTIONS: Record<string, string> = {
  "profile.created": "Created an account",
  "account.deleted": "Deleted an account",
  "account.paused": "Paused an account",
  "account.opened": "Opened a paused account",
  "admin.granted": "Added an administrator",
  "company.submitted": "Sent the company details",
  "company.approved": "Verified {name}",
  "company.needs_correction": "Asked {name} for a correction",
  "company.rejected": "Turned down {name}",
  "evaluation.scored": "Got new skill scores",
  "job.posted": "Posted a job",
  "job.closed": "Closed a job",
  "job.applied": "Applied for a job",
  "job.withdrawn": "Withdrew an application",
  "job.invited": "Asked a student to apply",
  "job.names_hidden": "Turned on hidden names for a job",
  "job.names_shown": "Turned off hidden names for a job",
  "jobs.same": "Kept one of two repeated job ads: {title}",
  "jobs.kept_apart": "Kept two similar job ads: {title}",
  "interview.cancelled": "Cancelled an interview",
  "team.invited": "Invited a teammate",
  "team.joined": "Joined a company's team",
  "team.removed": "Removed a teammate",
  "opportunity.added": "Added the opportunity {title}",
  "opportunity.changed": "Changed the opportunity {title}",
  "opportunity.removed": "Removed the opportunity {title}",
  "profile.shared": "Shared a page with scores",
  "profile.share_stopped": "Stopped sharing a page with scores",
  "github.private_allowed": "Allowed private projects to be read",
  "github.private_stopped": "Stopped sharing private projects",
  "cv.read_by_ai": "Let AI read a CV",
  "quiz.done": "Finished the {skill} quiz with {percent}%",
  "questions.written": "Let AI write quiz questions",
  "question.accepted": "Accepted a {skill} question",
  "question.thrown_away": "Threw a {skill} question away",
  "roadmap.asked": "Asked AI for a new roadmap",
  "roadmap.advice": "Got AI advice about a roadmap",
  "roadmap.checked": "Checked the {skill} roadmap that AI made",
  "roadmap.removed": "Removed the {skill} roadmap that AI made",
  "roadmap.link_removed": "Removed a link that AI found",
  "topic.explained": "Let AI explain a topic",
  "practice.checked": "Got AI feedback on a practice answer",
  "rules.changed": "Changed the scoring rules",
  "source.started": "Turned on {source}",
  "source.stopped": "Turned off {source}",
  "source.read": "Read {source} again",
  "skill.name_added": "Added “{name}” as another name for {skill}",
  "skill.name_removed": "Removed “{name}” as another name",
};

/** The title and the second line for one entry of the record. */
export function describeAction({ action, details, by, company }: LogRow) {
  let title = ACTIONS[action] ?? action;
  for (const [key, value] of Object.entries(details)) {
    const words = key === "source" ? sourceName(String(value)) : String(value);
    title = title.replace(`{${key}}`, words);
  }
  // Older entries have no details, so take out what could not be filled in.
  title = title.replace(/:? ?\{\w+\}/g, "");
  const why = details.reason || details.note;
  // A deleted account has no name any more. The first admin is made with a command on the server.
  const unknown = action === "admin.granted" ? "On the server" : "A deleted account";
  const who = [by || unknown, company].filter(Boolean).join(", ");
  return { title, why: why ? String(why) : "", who };
}
