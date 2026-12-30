import type { Metadata } from "next";
import Link from "next/link";
import { InviteButton } from "@/components/app/invite-button";
import { AppPage } from "@/components/app/app-page";
import { smallChoice, Panel, PanelTitle } from "@/components/app/ui";
import { StatusIcon } from "@/components/icons";
import { api, requireCompanyWith, type CompanyJob, type Person } from "@/lib/api";
import { list, people as count } from "@/lib/hiring";
import { GOAL_SKILLS } from "@/lib/scoring";

export const metadata: Metadata = { title: "Find people" };

const MAX_SKILLS = 6;
const PAD = "px-[clamp(20px,2.1vw,30px)]";
/** A Set keeps each skill once. */
const COMMON = [...new Set([...Object.values(GOAL_SKILLS).flat(), "React", "TypeScript", "Testing"])];

/** A name can be in the address once or many times, so always make a list of it. */
function many(value: string | string[] | undefined) {
  if (value === undefined) return [];
  return Array.isArray(value) ? value : [value];
}

export default async function PeoplePage({ searchParams }: PageProps<"/company/people">) {
  const params = await searchParams;
  const [me, allJobs] = await requireCompanyWith(api<CompanyJob[]>("/me/company/jobs"));
  const jobs = allJobs.filter((job) => job.open);
  const job = jobs.find((item) => item.id === params.job) ?? jobs[0];
  // Start with what the job needs, until the company chooses skills itself.
  let chosen = job?.required_skills ?? [];
  if (params.skill !== undefined) chosen = many(params.skill).filter((skill) => skill !== "");
  chosen = chosen.slice(0, MAX_SKILLS);
  const city = many(params.city)[0] ?? "";

  const query = new URLSearchParams();
  for (const skill of chosen) query.append("skill", skill);
  if (city) query.set("city", city);
  if (job) query.set("job_id", job.id);
  const { people, cities } = await api<{ people: Person[]; cities: string[] }>(`/me/company/people?${query}`);

  /** The address of this page with one thing changed. */
  const link = (change: { skills?: string[]; city?: string; job?: string }) => {
    const skills = change.skills ?? chosen;
    const nextCity = change.city ?? city;
    const nextJob = change.job ?? job?.id;
    const next = new URLSearchParams();
    for (const skill of skills) next.append("skill", skill);
    // An empty skill says "none chosen". Without it, the page would start with the job's skills again.
    if (!skills.length) next.append("skill", "");
    if (nextCity) next.set("city", nextCity);
    if (nextJob) next.set("job", nextJob);
    return `/company/people?${next}`;
  };
  const jobSkills = job ? [...job.required_skills, ...job.preferred_skills] : [];
  const options = [...new Set([...jobSkills, ...COMMON, ...chosen])];
  const exact = people.filter((person) => person.skills.every((skill) => skill.proven));
  const close = people.filter((person) => !exact.includes(person));
  const choice = `${smallChoice} inline-flex items-center px-4 aria-[current=true]:inset-ring-2 aria-[current=true]:inset-ring-ink`;

  return (
    <AppPage name={me.full_name} title="Find people" intro="Students who chose to be seen by verified companies." area="employer">
      <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
        <div className={`${PAD} flex flex-col gap-6 border-line bg-stone py-6 max-lg:border-b lg:border-r`}>
          <nav aria-label="Skills they have proven">
            <h2 className="mb-2.5 text-xl font-semibold tracking-[-0.01em]">Skills they have proven</h2>
            <div className="flex flex-wrap gap-2">
              {options.map((skill) => {
                const on = chosen.includes(skill);
                const skills = on ? chosen.filter((item) => item !== skill) : [...chosen, skill].slice(-MAX_SKILLS);
                return (
                  <Link key={skill} href={link({ skills })} scroll={false} aria-current={on || undefined} className={choice}>
                    {skill}
                  </Link>
                );
              })}
            </div>
          </nav>
          {cities.length > 1 && (
            <nav aria-label="City">
              <h2 className="mb-2.5 text-xl font-semibold tracking-[-0.01em]">City</h2>
              <div className="flex flex-wrap gap-2">
                <Link href={link({ city: "" })} scroll={false} aria-current={!city || undefined} className={choice}>
                  All
                </Link>
                {cities.map((item) => (
                  <Link key={item} href={link({ city: item })} scroll={false} aria-current={item === city || undefined} className={choice}>
                    {item}
                  </Link>
                ))}
              </div>
            </nav>
          )}
          <nav aria-label="Invite them to">
            <h2 className="mb-2.5 text-xl font-semibold tracking-[-0.01em]">Invite them to</h2>
            <div className="flex flex-col gap-2">
              {jobs.map((item) => (
                <Link key={item.id} href={link({ job: item.id })} scroll={false} aria-current={item.id === job?.id || undefined} className={choice}>
                  {item.title}
                </Link>
              ))}
              {!jobs.length && (
                <Link href="/company/jobs/new" className="font-semibold underline underline-offset-4">
                  Post a job to invite people
                </Link>
              )}
            </div>
            <p className="mt-4 text-base text-mute">An invitation shows them your job. They choose if they want to apply.</p>
          </nav>
        </div>
        <div>
          <div className={`${PAD} flex flex-wrap items-baseline justify-between gap-x-4 py-5`}>
            <PanelTitle>
              {chosen.length ? `${count(exact.length)} ${exact.length === 1 ? "has" : "have"} proven ${list.format(chosen)}` : "Choose at least one skill"}
            </PanelTitle>
            {exact.length > 1 && <span className="text-base text-mute">Highest scores first</span>}
          </div>
          {chosen.length > 0 && !exact.length && (
            <p className={`${PAD} border-t border-line py-5 text-mute`}>Nobody who can be found has proven all of these yet. Try fewer skills.</p>
          )}
          <People people={exact} jobId={job?.id} />
          {close.length > 0 && (
            <>
              <div className={`${PAD} flex flex-wrap items-baseline justify-between gap-x-4 border-t border-line bg-stone py-4`}>
                <h2 className="text-xl font-semibold tracking-[-0.01em]">Close</h2>
                <span className="text-base text-mute">One chosen skill is below 50</span>
              </div>
              <People people={close} jobId={job?.id} />
            </>
          )}
        </div>
      </Panel>
    </AppPage>
  );
}

function People({ people, jobId }: { people: Person[]; jobId?: string }) {
  return (
    <ul>
      {people.map((person) => (
        <li key={person.id} className={`${PAD} flex flex-wrap items-center gap-x-6 gap-y-3 border-t border-line py-4`}>
          <span className="w-17">
            <span className="block text-2xl leading-tight font-semibold tracking-[-0.02em]">{person.average}</span>
            <span className="text-base text-mute">average</span>
          </span>
          <span className="min-w-0 flex-[1_1_200px] [overflow-wrap:anywhere]">
            <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{person.name}</span>
            <span className="block text-base text-mute">
              {person.study}. {person.city}
            </span>
          </span>
          <span className="flex flex-[1_1_220px] flex-wrap gap-x-5 gap-y-1 text-base">
            {person.skills.map(({ skill, score, proven }) => (
              <span key={skill} className="inline-flex items-center gap-2">
                {skill}
                <span className={`inline-flex items-center gap-1.5 font-semibold ${proven ? "text-green" : "text-amber"}`}>
                  <StatusIcon proven={proven} size={16} />
                  <span className="sr-only">{proven ? "Proven, " : "Needs proof, "}</span>
                  {score}
                </span>
              </span>
            ))}
          </span>
          {person.state ? (
            <span className="text-base font-semibold">{person.state === "applied" ? "Applied" : "Invited"}</span>
          ) : (
            jobId && <InviteButton jobId={jobId} personId={person.id} name={person.name} />
          )}
        </li>
      ))}
    </ul>
  );
}
