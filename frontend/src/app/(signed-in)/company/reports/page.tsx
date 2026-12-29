import type { Metadata } from "next";
import { DecisionRecord } from "@/components/app/decision-record";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle } from "@/components/app/ui";
import { api, requireCompany, type CompanyJob, type Report } from "@/lib/api";

export const metadata: Metadata = { title: "Reports" };

const PAD = "px-[clamp(20px,2.1vw,30px)]";

export default async function ReportsPage({ searchParams }: PageProps<"/company/reports">) {
  const me = await requireCompany();
  const jobs = await api<CompanyJob[]>("/me/company/jobs");
  const asked = (await searchParams).job;
  const job = jobs.find((item) => item.id === asked);
  const report = await api<Report>(`/me/company/reports${job ? `?job_id=${job.id}` : ""}`);
  const steps = [
    { name: "Applied", count: report.applied, color: "bg-[#f6c597]" },
    { name: "Shortlisted", count: report.shortlisted, color: "bg-[#c8cccb]", of: report.applied },
    { name: "Invited", count: report.invited, color: "bg-[#6a706e]", of: report.shortlisted },
    { name: "Hired", count: report.hired, color: "bg-forest", of: report.invited },
  ];
  const [most] = report.missing;

  return (
    <AppPage
      name={me.full_name}
      title="Reports"
      intro="How far people got, what they were missing and who decided."
      area="employer"
      tabs={[
        { label: "All jobs", href: "/company/reports", current: !job },
        ...jobs.map((item) => ({ label: item.title, href: `/company/reports?job=${item.id}`, current: item === job })),
      ]}
    >
      <div className="flex flex-col gap-6">
        <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
          <div className={`${PAD} py-7`}>
            <PanelTitle>From application to hire</PanelTitle>
            <dl className="mt-6 flex flex-col gap-6">
              {steps.map(({ name, count, color, of }) => (
                <div key={name} className="grid grid-cols-[104px_minmax(0,1fr)] items-center gap-x-4 sm:grid-cols-[132px_minmax(0,1fr)]">
                  <dt>{name}</dt>
                  <dd className="flex items-center gap-3.5">
                    <span
                      className={`h-16 min-w-1.5 rounded-r-lg rounded-l-[3px] ${count ? color : "bg-track"}`}
                      style={{ width: `${report.applied ? (count / report.applied) * 72 : 0}%` }}
                      aria-hidden="true"
                    />
                    <b className="text-[32px] leading-none font-semibold tracking-[-0.03em]">{count}</b>
                    {of !== undefined && of > 0 && <span className="text-base whitespace-nowrap text-mute">of {of}</span>}
                  </dd>
                </div>
              ))}
            </dl>
          </div>
          <div className={`${PAD} border-line py-7 max-lg:border-t lg:border-l`}>
            <PanelTitle>What applicants had not proven</PanelTitle>
            <p className="mt-1 text-mute">Skills your jobs need.</p>
            {!most && <p className="mt-5 border-t border-line pt-4 text-mute">{report.applied ? "Everyone has proven every skill." : "Nobody has applied yet."}</p>}
            <ul className="mt-5">
              {report.missing.map(({ skill, missing, people }) => (
                <li key={skill} className="grid grid-cols-[minmax(0,3fr)_minmax(0,5fr)_72px] items-center gap-3 border-t border-line py-2.5">
                  <span>{skill}</span>
                  <span className="h-4" aria-hidden="true">
                    <span className="block h-full rounded-r bg-orange" style={{ width: `${(missing / people) * 100}%` }} />
                  </span>
                  <span className="text-right text-base">
                    {missing} of {people}
                  </span>
                </li>
              ))}
            </ul>
            {most && most.missing / most.people > 0.5 && most.people > 2 && (
              <p className="mt-4 text-pretty">If too few people fit, ask for {most.skill} as a plus instead of a must.</p>
            )}
          </div>
        </Panel>
        <DecisionRecord decisions={report.decisions} />
      </div>
    </AppPage>
  );
}
