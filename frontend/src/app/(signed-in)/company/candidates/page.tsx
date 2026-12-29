import type { Metadata } from "next";
import Link from "next/link";
import { CandidateList } from "@/components/app/candidate-list";
import { HideNamesSwitch } from "@/components/app/decision-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, primaryButton } from "@/components/app/ui";
import { api, requireCompany, type Candidate, type CompanyJob, type Stage } from "@/lib/api";
import { people, STAGE_NAMES } from "@/lib/hiring";

export const metadata: Metadata = { title: "Candidates" };

export default async function CandidatesPage({ searchParams }: PageProps<"/company/candidates">) {
  const me = await requireCompany();
  const params = await searchParams;
  const jobs = await api<CompanyJob[]>("/me/company/jobs");
  // Without a choice, start with the job that has people waiting.
  const job = jobs.find((item) => item.id === params.job) ?? jobs.find((item) => item.counts.new) ?? jobs[0];

  if (!job) {
    return (
      <AppPage name={me.full_name} title="Candidates" intro="People who apply for your jobs show here." area="employer">
        <Panel className="flex max-w-3xl flex-col items-start gap-4 px-5 py-6 sm:px-8">
          <PanelTitle>Post a job first</PanelTitle>
          <p>Students who fit it can then apply with their scores and proof.</p>
          <Link href="/company/jobs/new" className={primaryButton}>
            Post a job
          </Link>
        </Panel>
      </AppPage>
    );
  }

  const candidates = await api<Candidate[]>(`/me/company/candidates?job_id=${job.id}`);
  const stage = String(params.stage);
  return (
    <AppPage
      name={me.full_name}
      title="Candidates"
      intro={`${job.title}. ${people(candidates.length)} applied${candidates.length > 1 ? ", best match first" : ""}.`}
      area="employer"
      aside={<HideNamesSwitch jobId={job.id} hidden={job.hide_names} />}
      tabs={jobs.map((item) => ({ label: item.title, href: `/company/candidates?job=${item.id}`, current: item.id === job.id }))}
    >
      {candidates.length ? (
        <CandidateList key={`${job.id}${stage}`} candidates={candidates} startStage={stage in STAGE_NAMES ? (stage as Stage) : null} />
      ) : (
        <Panel className="flex max-w-3xl flex-col items-start gap-4 px-5 py-6 sm:px-8">
          <PanelTitle>Nobody has applied yet</PanelTitle>
          <p>You can look for students who have proven the skills this job needs, and invite them.</p>
          <Link href={`/company/people?job=${job.id}`} className={primaryButton}>
            Find people
          </Link>
        </Panel>
      )}
    </AppPage>
  );
}
