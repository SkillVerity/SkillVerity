import type { Metadata } from "next";
import Link from "next/link";
import { Panel, PanelTitle, secondaryButton, smallButton, smallChoice } from "@/components/app/ui";
import { Brand } from "@/components/brand";
import { getAdzuna } from "@/lib/api";
import { shortDate } from "@/lib/sources";

export const metadata: Metadata = {
  title: "Jobs abroad",
  description: "Remote and foreign technology jobs from Adzuna. No account needed.",
};

/** Each country with Adzuna's own site for it, which its terms ask us to link to. */
const COUNTRIES: Record<string, { name: string; site: string }> = {
  gb: { name: "United Kingdom", site: "https://www.adzuna.co.uk" },
  us: { name: "United States", site: "https://www.adzuna.com" },
  ca: { name: "Canada", site: "https://www.adzuna.ca" },
  au: { name: "Australia", site: "https://www.adzuna.com.au" },
  de: { name: "Germany", site: "https://www.adzuna.de" },
  sg: { name: "Singapore", site: "https://www.adzuna.sg" },
};
const FIELDS: Record<string, string> = {
  software: "Software",
  web: "Web",
  mobile: "Mobile",
  data: "Data",
  internship: "Internships",
};
const REMOTE: Record<string, string> = { true: "Remote", false: "All jobs" };

export default async function JobsAbroadPage({ searchParams }: PageProps<"/jobs-abroad">) {
  const asked = await searchParams;
  const pick = (name: string, choices: object, first: string) => {
    const value = String(asked[name]);
    return Object.hasOwn(choices, value) ? value : first;
  };
  const chosen = { country: pick("country", COUNTRIES, "gb"), field: pick("field", FIELDS, "software"), remote: pick("remote", REMOTE, "true") };
  const found = await getAdzuna(new URLSearchParams(chosen));
  const site = COUNTRIES[chosen.country]!.site;
  const groups = [
    { name: "remote", label: "Where you work", choices: Object.entries(REMOTE) },
    { name: "field", label: "Field", choices: Object.entries(FIELDS) },
    { name: "country", label: "Country", choices: Object.entries(COUNTRIES).map(([id, { name }]) => [id, name] as const) },
  ] as const;

  return (
    <div className="min-h-screen bg-stone text-lg leading-normal text-ink">
      <header className="border-b border-line bg-white px-[clamp(20px,2.7vw,48px)] pb-8">
        <div className="flex flex-wrap items-center justify-between gap-4 py-3.5">
          <Link href="/" aria-label="SkillVerity AI, home" className="inline-flex min-h-11 items-center text-[22px]">
            <Brand />
          </Link>
          <Link href="/jobs" className={smallButton}>
            Jobs for you
          </Link>
        </div>
        <h1 className="pt-4 text-[clamp(36px,3.6vw,52px)] leading-[1.06] font-semibold tracking-[-0.04em]">Jobs abroad</h1>
        <p className="mt-2 max-w-3xl text-pretty text-mute">
          Technology jobs from Adzuna. Many are only for people who may already work in that country, so read who can apply first.
        </p>
      </header>
      <main className="px-[clamp(20px,2.7vw,48px)] py-6 pb-16">
        <div className="mb-6 grid gap-4">
          {groups.map(({ name, label, choices }) => (
            <nav key={name} aria-label={label} className="flex flex-wrap gap-2">
              {choices.map(([id, text]) => (
                <Link
                  key={id}
                  href={`/jobs-abroad?${new URLSearchParams({ ...chosen, [name]: id })}`}
                  // Each choice is a question to Adzuna, so none is asked before someone wants it.
                  prefetch={false}
                  aria-current={chosen[name] === id ? "page" : undefined}
                  className={`${smallChoice} inline-flex items-center px-4 hover:bg-stone aria-[current=page]:inset-ring-2 aria-[current=page]:inset-ring-ink`}
                >
                  {text}
                </Link>
              ))}
            </nav>
          ))}
        </div>
        {found?.jobs.length ? (
          <Panel className="overflow-hidden">
            <ul className="divide-y divide-line">
              {found.jobs.map((job) => (
                <li key={job.id} className="grid gap-x-8 gap-y-3 px-5 py-5 sm:px-8 md:grid-cols-[minmax(0,1fr)_auto] md:items-center">
                  <div className="min-w-0 [overflow-wrap:anywhere]">
                    <h2 className="text-xl leading-snug font-semibold tracking-[-0.01em]">{job.title}</h2>
                    <p className="text-base text-mute">
                      {[job.company, job.place, shortDate.format(new Date(job.posted_at))].filter(Boolean).join(", ")}
                    </p>
                    <p className="mt-1 line-clamp-2 text-base">{job.summary}</p>
                    <a href={site} target="_blank" rel="noopener" className="mt-1 inline-flex min-h-7 min-w-32 items-center text-base font-semibold underline underline-offset-4">
                      Jobs by Adzuna
                    </a>
                  </div>
                  <a href={job.url} target="_blank" rel="noopener" aria-label={`See ${job.title} on Adzuna`} className={`${secondaryButton} justify-self-start`}>
                    See the job
                  </a>
                </li>
              ))}
            </ul>
          </Panel>
        ) : (
          <Panel className="px-5 py-7 sm:px-8">
            <PanelTitle>{!found?.ready ? "Coming soon" : found.problem ? "Adzuna did not answer" : "No jobs here right now"}</PanelTitle>
            <p className="mt-2 text-mute">
              {!found?.ready
                ? "Adzuna is not connected to SkillVerity yet."
                : found.problem
                  ? "Try again in a few minutes."
                  : "Choose another field or country, or show all jobs."}
            </p>
          </Panel>
        )}
      </main>
    </div>
  );
}
