/** The names we must show for the sites our jobs and opportunities come from. */
const SOURCES: Record<string, string> = {
  himalayas: "Himalayas",
  jobicy: "Jobicy",
  erasmus: "European Union",
  clist: "CLIST",
  links: "Learning links in roadmaps",
};

export const sourceName = (source: string) => SOURCES[source] ?? "SkillVerity";

const PAKISTAN = "Asia/Karachi";
export const longDate = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: PAKISTAN });
export const shortDate = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: PAKISTAN });
