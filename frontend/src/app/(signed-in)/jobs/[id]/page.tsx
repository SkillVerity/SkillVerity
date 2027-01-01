import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { ApplyForm } from "@/components/app/application-forms";
import { MatchSkills, MatchSum } from "@/components/app/match";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, primaryButton, secondaryButton } from "@/components/app/ui";
import { api, ApiError, requireMeWith, type Job, type JobDetail } from "@/lib/api";
import { longDate, sourceName } from "@/lib/sources";

export const metadata: Metadata = { title: "Job" };

async function loadJob(id: string): Promise<JobDetail> {
  try {
    return await api<JobDetail>(`/me/jobs/${encodeURIComponent(id)}`);
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 422)) notFound();
    throw error;
  }
}

export default async function JobPage({ params }: PageProps<"/jobs/[id]">) {
  const { id } = await params;
  // Asked now, but the page does not wait for it. Without an answer the list is simply not there.
  const similar = api<Job[]>(`/me/jobs/${encodeURIComponent(id)}/similar`).catch(() => []);
  const [me, job] = await requireMeWith("student", loadJob(id));
  const details = [`${job.company_name}, ${job.place}`, job.employment_type, `Posted ${longDate.format(new Date(job.posted_at))}`];

  return (
    <AppPage
      name={me.full_name}
      title={job.title}
      intro={details.filter(Boolean).join(". ")}
      area="student"
      back={{ label: "All jobs", href: "/jobs" }}
      aside={
        <p className="flex items-end gap-3 font-semibold">
          <span className="text-[72px] leading-[0.85] tracking-[-0.05em]">{job.match.percent}%</span>
          match
        </p>
      }
    >
      <div className="flex flex-col gap-6">
        {job.closed && <p className="rounded-2xl bg-peach px-5 py-4 sm:px-8">This job is closed. You can no longer apply.</p>}
        <MatchSkills match={job.match} />
        <Panel className="grid gap-10 px-5 py-6 sm:px-8 lg:grid-cols-2">
          <div className="min-w-0">
            <PanelTitle>About the job</PanelTitle>
            <p className="mt-3 text-base whitespace-pre-line [overflow-wrap:anywhere]">{job.description}</p>
            {job.about_company && (
              <>
                <h3 className="mt-6 text-xl font-semibold tracking-[-0.01em]">About {job.company_name}</h3>
                <p className="mt-2 text-base whitespace-pre-line [overflow-wrap:anywhere]">{job.about_company}</p>
              </>
            )}
          </div>
          <div className="flex flex-col gap-6">
            <MatchSum match={job.match} />
            <div className="flex flex-col items-start gap-3 border-t border-line pt-6">
              {!job.closed && job.apply_url && (
                <a href={job.apply_url} className={primaryButton} target="_blank" rel="noopener">
                  Apply on {sourceName(job.source)}
                </a>
              )}
              {job.can_apply && <ApplyForm jobId={job.id} company={job.company_name} />}
              {job.stage && job.stage !== "withdrawn" && (
                <>
                  <p className="font-semibold">You applied for this job.</p>
                  <Link href="/jobs/applications" className={secondaryButton}>
                    Follow your application
                  </Link>
                </>
              )}
              <p className="text-base text-mute">
                {job.source_url ? (
                  <>
                    This job comes from{" "}
                    <a href={job.source_url} target="_blank" rel="noopener" className="underline underline-offset-4">
                      {sourceName(job.source)}
                    </a>
                    . We read the skills from its ad, so check the ad before you apply.
                  </>
                ) : (
                  "Posted on SkillVerity by a company we have checked. The company makes the decision."
                )}
              </p>
            </div>
          </div>
        </Panel>
        <Suspense>
          <SimilarJobs data={similar} />
        </Suspense>
      </div>
    </AppPage>
  );
}

async function SimilarJobs({ data }: { data: Promise<Job[]> }) {
  const jobs = await data;
  if (!jobs.length) return null;
  return (
    <Panel className="overflow-hidden">
      <div className="px-5 py-6 sm:px-8">
        <PanelTitle>Similar jobs</PanelTitle>
        <p className="mt-1 text-mute">About the same kind of work, also when the ad uses other words.</p>
      </div>
      <ul>
        {jobs.map((job) => (
          <li key={job.id} className="border-t border-line">
            <Link href={`/jobs/${job.id}`} className="flex items-center gap-4 px-5 py-4 -outline-offset-4 hover:bg-[#fafafb] sm:px-8">
              <b className="w-19 flex-none text-2xl leading-tight font-semibold tracking-[-0.03em]">{job.match.percent}%</b>
              <span className="min-w-0 [overflow-wrap:anywhere]">
                <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{job.title}</span>
                <span className="block text-base text-mute">
                  {job.company_name}, {job.place}. From {sourceName(job.source)}
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </Panel>
  );
}
