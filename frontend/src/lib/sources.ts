/** The names we must show for the sites our jobs and opportunities come from. */
const SOURCES: Record<string, string> = {
  himalayas: "Himalayas",
  jobicy: "Jobicy",
  employers: "the employer's own page",
  remotejobs: "RemoteJobs.org",
  jooble: "Jooble",
  official: "the organiser's own page",
  "pakistan-hackathons": "Pakistan Hackathons",
  codeforces: "Codeforces",
  events: "developers.events",
  erasmus: "European Union",
  clist: "CLIST",
  "github-trends": "GitHub Innovation Graph",
  links: "Links in roadmaps and programmes",
};

export const sourceName = (source: string) => SOURCES[source] ?? "SkillVerity";

const PAKISTAN = "Asia/Karachi";
export const longDate = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: PAKISTAN });
export const shortDate = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: PAKISTAN });
export const dayAndMonth = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", timeZone: PAKISTAN });
