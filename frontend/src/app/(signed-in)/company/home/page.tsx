import type { Metadata } from "next";
import Link from "next/link";
import { QuickDecision } from "@/components/app/decision-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, primaryButton } from "@/components/app/ui";
import { api, requireCompanyWith, type CompanyJob, type Overview, type Stage } from "@/lib/api";
import { dayOf, people, provenLine, STAGE_NAMES, timeOf, weekdayOf } from "@/lib/hiring";

export const metadata: Metadata = { title: "Home" };

const PAD = "px-[clamp(20px,2.1vw,30px)]";
const HEAD = `flex items-baseline justify-between gap-4 ${PAD} pt-5 pb-4`;
const MORE = "text-base font-semibold whitespace-nowrap underline underline-offset-4";

const COLORS: [Stage, string][] = [
  ["new", "bg-[#f6c597]"],
  ["shortlisted", "bg-[#c8cccb]"],
  ["invited", "bg-[#6a706e]"],
  ["hired", "bg-forest"],
  ["not_selected", "bg-track"],
];

const HAPPENED: Partial<Record<Stage, string>> = {
  shortlisted: "was shortlisted",
  invited: "was invited to an interview",
  hired: "was hired",
  not_selected: "was not selected",
};

export default async function CompanyHomePage() {
  const [me, overview] = await requireCompanyWith(api<Overview>("/me/company/overview"));
  const { waiting, waiting_count, jobs, interviews_this_week, next_interview, next_question, decisions } = overview;
  const interviews = `${interviews_this_week} ${interviews_this_week === 1 ? "interview" : "interviews"} this week.`;
  const intro = jobs.length
    ? `${waiting_count ? `${people(waiting_count)} waiting for a first decision.` : "Nobody is waiting for a first decision."} ${interviews}`
    : "Post your first job. Students who fit it will see it.";

  return (
    <AppPage
      name={me.full_name}
      title={`Hello, ${me.full_name.split(" ")[0]}`}
      intro={intro}
      area="employer"
      aside={
        <Link href="/company/jobs/new" className={primaryButton}>
          Post a job
        </Link>
      }
    >
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div className="flex flex-col gap-6">
          <Panel className="overflow-hidden">
            <div className={HEAD}>
              <PanelTitle>Waiting for a first decision</PanelTitle>
              <Link href="/company/candidates" className={MORE}>
                All candidates
              </Link>
            </div>
            {!waiting.length && <p className={`${PAD} border-t border-line py-5 text-mute`}>New applications show here, best match first.</p>}
            <ul>
              {waiting.map((person) => (
                <li key={person.id} className={`${PAD} flex flex-wrap items-center gap-x-4 gap-y-3 border-t border-line py-3.5`}>
                  <b className="w-18 text-2xl leading-tight font-semibold tracking-[-0.03em]">{person.match.percent}%</b>
                  <span className="min-w-0 flex-[1_1_220px] [overflow-wrap:anywhere]">
                    <Link href={`/company/candidates/${person.id}`} className="text-xl leading-snug font-semibold tracking-[-0.01em] hover:underline">
                      {person.name}
                    </Link>
                    <span className="block text-base text-mute">
                      {person.job_title}. {provenLine(person.match)}
                    </span>
                  </span>
                  <QuickDecision id={person.id} name={person.name} decision="shortlisted" label="Shortlist" />
                </li>
              ))}
            </ul>
          </Panel>
          <Panel className="overflow-hidden">
            <div className={HEAD}>
              <PanelTitle>Your jobs</PanelTitle>
              <Link href="/company/jobs" className={MORE}>
                All jobs
              </Link>
            </div>
            {!jobs.length && <p className={`${PAD} border-t border-line py-5 text-mute`}>No jobs yet.</p>}
            <ul>
              {jobs.slice(0, 5).map((job) => (
                <JobLine key={job.id} job={job} />
              ))}
            </ul>
            {jobs.length > 0 && (
              <ul className={`${PAD} flex flex-wrap gap-x-5 gap-y-1 border-t border-line py-4 text-base text-mute`}>
                {COLORS.map(([stage, color]) => (
                  <li key={stage} className="inline-flex items-center gap-2">
                    <span className={`size-3.5 rounded-[3px] ${color}`} aria-hidden="true" />
                    {STAGE_NAMES[stage]}
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </div>

        <div className="flex flex-col gap-6">
          {next_interview ? (
            <section className={`rounded-2xl border border-[#f3d0ac] bg-peach ${PAD} pt-6 pb-7`}>
              <p className="text-[#5e4530]">Next interview{dayOf(next_interview.starts_at) !== "Today" && `, ${dayOf(next_interview.starts_at)}`}</p>
              <h2 className="mt-1 text-[44px] leading-[1.08] font-semibold tracking-[-0.035em]">
                {dayOf(next_interview.starts_at) === "Today" ? "Today" : weekdayOf(next_interview.starts_at)}
                <br />
                {timeOf(next_interview.starts_at)}
              </h2>
              <p className="mt-4 font-semibold [overflow-wrap:anywhere]">{next_interview.name}</p>
              <p className="text-base text-[#5e4530]">
                {next_interview.job_title}, {next_interview.place === "online" ? "online" : "our office"}.{" "}
                {next_interview.status === "waiting" && "Waiting for a reply"}
              </p>
              {next_question && (
                <p className="mt-3 text-pretty text-[#5e4530]">
                  Ask about {next_question.skill}. It is the lowest score among the skills this job needs.
                </p>
              )}
              <Link href={`/company/candidates/${next_interview.application_id}`} className={`${primaryButton} mt-6 w-full`}>
                Prepare the interview
              </Link>
            </section>
          ) : (
            <Panel className={`${PAD} py-6`}>
              <PanelTitle>No interview planned</PanelTitle>
              <p className="mt-2 text-mute">Shortlist someone, then pick a time together.</p>
            </Panel>
          )}
          <Panel className="overflow-hidden">
            <div className={HEAD}>
              <PanelTitle>Latest decisions</PanelTitle>
              <Link href="/company/reports" className={MORE}>
                Full record
              </Link>
            </div>
            {!decisions.length && <p className={`${PAD} border-t border-line py-5 text-mute`}>Each decision is recorded here.</p>}
            <ul>
              {decisions.map((item, index) => (
                <li key={index} className={`${PAD} grid grid-cols-[104px_minmax(0,1fr)] gap-x-4 border-t border-line py-3`}>
                  <span className="text-base text-mute">{dayOf(item.at)}</span>
                  <span className="[overflow-wrap:anywhere]">
                    <b className="font-semibold">{item.name}</b> {HAPPENED[item.decision]}
                    <span className="block text-base text-mute">by {item.by}</span>
                  </span>
                </li>
              ))}
            </ul>
          </Panel>
        </div>
      </div>
    </AppPage>
  );
}

function JobLine({ job }: { job: CompanyJob }) {
  const shown = COLORS.filter(([stage]) => job.counts[stage]);
  const total = shown.reduce((sum, [stage]) => sum + job.counts[stage]!, 0);
  return (
    <li className={`${PAD} grid items-center gap-x-6 gap-y-3 border-t border-line py-4 sm:grid-cols-2`}>
      <span className="min-w-0 [overflow-wrap:anywhere]">
        <Link href={`/company/candidates?job=${job.id}`} className="text-xl leading-snug font-semibold tracking-[-0.01em] hover:underline">
          {job.title}
        </Link>
        <span className="block text-base text-mute">
          {people(total)} applied, {job.counts.new ? `${job.counts.new} to review` : job.open ? "none to review" : "closed"}
        </span>
      </span>
      <span className="flex h-6 gap-0.5 overflow-hidden rounded bg-white" aria-hidden="true">
        {total ? shown.map(([stage, color]) => <span key={stage} className={color} style={{ flex: job.counts[stage] }} />) : <span className="flex-1 bg-track" />}
      </span>
    </li>
  );
}
