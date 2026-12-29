import type { Metadata } from "next";
import Link from "next/link";
import { AppPage } from "@/components/app/app-page";
import { Panel, primaryButton, secondaryButton } from "@/components/app/ui";
import { api, requireCompany, type CompanyJob, type Stage } from "@/lib/api";
import { list, people, STAGE_NAMES } from "@/lib/hiring";
import { closeJob } from "@/lib/profile-actions";
import { longDate } from "@/lib/sources";

export const metadata: Metadata = { title: "Jobs" };

const STAGES: Stage[] = ["new", "shortlisted", "invited", "hired"];

export default async function CompanyJobsPage() {
  const me = await requireCompany();
  const jobs = await api<CompanyJob[]>("/me/company/jobs");
  return (
    <AppPage
      name={me.full_name}
      title="Jobs"
      intro={jobs.length ? "Pick a stage to see the people in it." : "Post your first job. Students who fit it will see it."}
      area="employer"
      aside={
        <Link href="/company/jobs/new" className={primaryButton}>
          Post a job
        </Link>
      }
    >
      {jobs.length > 0 && (
        <Panel className="overflow-hidden">
          <ul className="divide-y divide-line">
            {jobs.map((job) => (
              <JobRow key={job.id} job={job} />
            ))}
          </ul>
        </Panel>
      )}
    </AppPage>
  );
}

function JobRow({ job }: { job: CompanyJob }) {
  const waiting = job.counts.new ?? 0;
  const plus = job.preferred_skills.length ? `. ${list.format(job.preferred_skills)} ${job.preferred_skills.length === 1 ? "is" : "are"} a plus` : "";
  return (
    <li className="grid items-center gap-x-8 gap-y-5 px-[clamp(20px,2.1vw,30px)] py-6 xl:grid-cols-[minmax(0,4fr)_minmax(0,6fr)_214px]">
      <div className="min-w-0 [overflow-wrap:anywhere]">
        <h2 className="text-2xl leading-tight font-semibold tracking-[-0.02em]">{job.title}</h2>
        <p className="mt-1 text-mute">
          {job.place}. Posted {longDate.format(new Date(job.posted_at))}
          {!job.open && ", closed"}
        </p>
        <p className="mt-2 text-base text-mute">
          Needs {list.format(job.required_skills)}
          {plus}
        </p>
        {job.open && (
          <form action={closeJob} className="mt-1">
            <input type="hidden" name="job_id" value={job.id} />
            <button className="min-h-11 text-base font-semibold underline underline-offset-4" aria-label={`Close ${job.title}, ${job.place}`}>
              Close job
            </button>
          </form>
        )}
      </div>
      <div className="grid grid-cols-2 gap-1 overflow-hidden rounded-xl sm:grid-cols-4">
        {STAGES.map((stage) => {
          const count = job.counts[stage] ?? 0;
          return (
            <Link
              key={stage}
              href={`/company/candidates?job=${job.id}&stage=${stage}`}
              className={`rounded-sm bg-stone px-3.5 py-2.5 hover:bg-track ${count ? "" : "text-mute"}`}
            >
              <span className="block text-2xl leading-tight font-semibold tracking-[-0.02em]">{count}</span>
              <span className="text-base">{STAGE_NAMES[stage]}</span>
            </Link>
          );
        })}
      </div>
      <Link
        href={`/company/candidates?job=${job.id}`}
        aria-label={`${waiting ? `Review ${people(waiting)}` : "See the people"}: ${job.title}`}
        className={waiting ? primaryButton : secondaryButton}
      >
        {waiting ? `Review ${people(waiting)}` : "See the people"}
      </Link>
    </li>
  );
}
