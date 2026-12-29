import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { AppPage, Panel, primaryButton, smallButton } from "@/components/app/ui";
import { api, requireMe, type CompanyJob } from "@/lib/api";
import { closeJob } from "@/lib/profile-actions";
import { longDate } from "@/lib/sources";

export const metadata: Metadata = { title: "Your jobs" };

export default async function CompanyJobsPage() {
  const me = await requireMe("employer");
  if (me.company?.status !== "approved") redirect("/company");
  const jobs = await api<CompanyJob[]>("/me/company/jobs");

  return (
    <AppPage
      name={me.full_name}
      title="Your jobs"
      intro={jobs.length ? "Students see your open jobs, ranked by how well they fit." : "Post your first job. Students who fit it will see it."}
      current="/company/jobs"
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
              <li key={job.id} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 px-5 py-5 sm:px-8">
                <div className="min-w-0 [overflow-wrap:anywhere]">
                  <h2 className="text-xl leading-snug font-semibold tracking-[-0.01em]">{job.title}</h2>
                  <p className="text-base text-mute">
                    {job.place}. {job.open ? `Open until ${longDate.format(new Date(job.expires_at))}` : "Closed"}
                  </p>
                  <p className="mt-1 text-base">
                    Required: {job.required_skills.join(", ")}
                    {job.preferred_skills.length > 0 && `. Preferred: ${job.preferred_skills.join(", ")}`}
                  </p>
                </div>
                {job.open && (
                  <form action={closeJob}>
                    <input type="hidden" name="job_id" value={job.id} />
                    <button className={smallButton} aria-label={`Close ${job.title}, ${job.place}`}>
                      Close job
                    </button>
                  </form>
                )}
              </li>
            ))}
          </ul>
        </Panel>
      )}
    </AppPage>
  );
}
