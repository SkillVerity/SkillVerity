import type { Metadata } from "next";
import Link from "next/link";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, primaryButton, secondaryButton, smallChoice } from "@/components/app/ui";
import { AlertIcon, TickIcon } from "@/components/icons";
import { api, requireMe, type Job } from "@/lib/api";
import { jobTabs } from "@/lib/hiring";
import { sourceName } from "@/lib/sources";

export const metadata: Metadata = { title: "Jobs for you" };

export default async function JobsPage({ searchParams }: PageProps<"/jobs">) {
  const me = await requireMe("student");
  const { has_scores, jobs } = await api<{ has_scores: boolean; jobs: Job[] }>("/me/jobs");
  const internships = jobs.filter((job) => job.internship);
  const only = (await searchParams).show === "internships";
  const shown = only ? internships : jobs;
  const intro = !has_scores
    ? "We compare jobs with your skill scores."
    : jobs.length
      ? `${jobs.length} ${jobs.length === 1 ? "job" : "jobs"} related to your skills, best match first.`
      : "No open job asks for your skills right now. We look for new jobs twice a day.";

  return (
    <AppPage
      name={me.full_name}
      title="Jobs for you"
      intro={intro}
      area="student"
      tabs={jobTabs("jobs")}
      aside={
        <div className="flex flex-wrap gap-2">
          <Link href="/jobs-abroad" className={secondaryButton}>
            Jobs abroad
          </Link>
          {has_scores && (
            <Link href="/jobs/check" className={primaryButton}>
              Check a job ad
            </Link>
          )}
        </div>
      }
    >
      {!has_scores && (
        <Panel className="flex max-w-3xl flex-col items-start gap-4 px-5 py-6 sm:px-8">
          <PanelTitle>Get your scores first</PanelTitle>
          <p>Then you will see the jobs that fit what you have proven, and what is missing for each one.</p>
          <Link href="/home" className={primaryButton}>
            Get my scores
          </Link>
        </Panel>
      )}
      {(internships.length > 0 || only) && (
        <nav aria-label="Kind of job" className="mb-6 flex flex-wrap gap-2">
          {[
            { label: `All ${jobs.length}`, href: "/jobs", current: !only },
            { label: `Internships ${internships.length}`, href: "/jobs?show=internships", current: only },
          ].map(({ label, href, current }) => (
            <Link
              key={href}
              href={href}
              aria-current={current ? "page" : undefined}
              className={`${smallChoice} inline-flex items-center px-4 hover:bg-stone aria-[current=page]:inset-ring-2 aria-[current=page]:inset-ring-ink`}
            >
              {label}
            </Link>
          ))}
        </nav>
      )}
      {shown.length > 0 && (
        <Panel className="overflow-hidden">
          <ul className="divide-y divide-line">
            {shown.map((job) => (
              <JobRow key={job.id} job={job} />
            ))}
          </ul>
        </Panel>
      )}
    </AppPage>
  );
}

function JobRow({ job }: { job: Job }) {
  const proven = job.match.skills.filter((skill) => skill.proven).length;
  const missing = job.match.skills.filter((skill) => !skill.proven).map((skill) => skill.skill);
  const shown = missing.slice(0, 3).join(", ") + (missing.length > 3 ? ` and ${missing.length - 3} more` : "");
  return (
    <li>
      <Link
        href={`/jobs/${job.id}`}
        className="grid grid-cols-[92px_minmax(0,1fr)] items-center gap-x-4 gap-y-2 px-5 py-4 -outline-offset-4 hover:bg-stone sm:px-8 lg:grid-cols-[112px_minmax(0,6fr)_130px_minmax(0,5fr)_20px]"
      >
        <span>
          <span className="block text-[32px] leading-none font-semibold tracking-[-0.035em]">{job.match.percent}%</span>
          <span className="text-base text-mute">match</span>
        </span>
        <span className="min-w-0">
          <span className="block text-xl leading-snug font-semibold tracking-[-0.01em] [overflow-wrap:anywhere]">{job.title}</span>
          <span className="block text-base text-mute [overflow-wrap:anywhere]">
            {job.company_name}, {job.place}. From {sourceName(job.source)}
          </span>
        </span>
        <span className="inline-flex items-center gap-2 text-base font-semibold text-green max-lg:col-start-2">
          <TickIcon />
          {proven} matched
        </span>
        <span className="flex gap-2 text-base font-semibold text-amber max-lg:col-start-2">
          {missing.length > 0 && (
            <>
              <AlertIcon className="mt-0.5" />
              Missing {shown}
            </>
          )}
        </span>
        <span aria-hidden="true" className="max-lg:hidden">
          →
        </span>
      </Link>
    </li>
  );
}
