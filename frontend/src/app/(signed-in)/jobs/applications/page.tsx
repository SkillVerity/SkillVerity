import type { Metadata } from "next";
import Link from "next/link";
import { AnswerForm, WithdrawForm } from "@/components/app/application-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, primaryButton, smallButton } from "@/components/app/ui";
import { api, requireMe, type Applications, type Stage } from "@/lib/api";
import { dayOf, jobTabs, momentOf, STAGE_NAMES } from "@/lib/hiring";
import { dismissInvite } from "@/lib/hiring-actions";

export const metadata: Metadata = { title: "Your applications" };

const PAD = "px-[clamp(20px,2.1vw,30px)]";
const STEPS: Stage[] = ["new", "shortlisted", "invited", "hired"];
const HAPPENED: Partial<Record<Stage, string>> = {
  shortlisted: "Shortlisted you",
  invited: "Invited you to an interview",
  hired: "Hired you",
  not_selected: "Did not select you",
};

export default async function ApplicationsPage() {
  const me = await requireMe("student");
  const { applications, invites } = await api<Applications>("/me/applications");
  const waiting = invites.length + applications.filter((item) => item.stage === "invited" && item.interview?.status === "waiting").length;
  const intro = waiting
    ? `${waiting} ${waiting === 1 ? "invitation is" : "invitations are"} waiting for your answer.`
    : applications.length
      ? "Follow what happens with each one."
      : "Jobs you apply for on SkillVerity show here.";

  return (
    <AppPage name={me.full_name} title="Your applications" intro={intro} area="student" tabs={jobTabs("applications")}>
      <div className="flex flex-col gap-6">
        {invites.map(({ job }) => (
          <section key={job.id} className={`rounded-2xl bg-peach ${PAD} py-6`}>
            <p className="text-[#5e4530]">{job.company_name} found you, and asks you to apply</p>
            <h2 className="mt-1 text-[28px] leading-tight font-semibold tracking-[-0.028em] [overflow-wrap:anywhere]">{job.title}</h2>
            <p className="mt-1 mb-5">
              {job.place}. {job.match.percent}% match
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <Link href={`/jobs/${job.id}`} className={primaryButton}>
                See the job
              </Link>
              <form action={dismissInvite}>
                <input type="hidden" name="job_id" value={job.id} />
                <button className={`${smallButton} min-h-13`}>Not interested</button>
              </form>
            </div>
          </section>
        ))}
        {!applications.length && !invites.length && (
          <Panel className="flex max-w-3xl flex-col items-start gap-4 px-5 py-6 sm:px-8">
            <PanelTitle>No applications yet</PanelTitle>
            <p>Look at the jobs that fit your skills. Jobs from other sites open on their own page, so they do not show here.</p>
            <Link href="/jobs" className={primaryButton}>
              See my jobs
            </Link>
          </Panel>
        )}
        {applications.map((application) => (
          <ApplicationPanel key={application.id} application={application} />
        ))}
      </div>
    </AppPage>
  );
}

function ApplicationPanel({ application }: { application: Applications["applications"][number] }) {
  const { job, stage, interview, history } = application;
  const reached = STEPS.indexOf(stage);
  const open = interview && (interview.status === "waiting" || interview.status === "accepted");
  const active = reached >= 0 && stage !== "hired";
  // Newest first, so the application itself comes last.
  const events = history.map((item) => ({ at: item.at, text: HAPPENED[item.decision] }));
  events.push({ at: application.applied_at, text: "You applied" });
  return (
    <Panel className="overflow-hidden">
      <div className={`${PAD} flex flex-wrap items-end justify-between gap-x-8 gap-y-3 pt-6`}>
        <div className="min-w-0">
          <h2 className="text-[32px] leading-tight font-semibold tracking-[-0.03em] [overflow-wrap:anywhere]">
            <Link href={`/jobs/${job.id}`} className="hover:underline">
              {job.title}
            </Link>
          </h2>
          <p className="mt-1 text-mute">
            {job.company_name}, {job.place}
          </p>
        </div>
        <p className="flex items-end gap-2 text-mute">
          <span className="text-[44px] leading-none font-semibold tracking-[-0.04em] text-ink">{job.match.percent}%</span>
          match
        </p>
      </div>
      {reached >= 0 ? (
        <ol className={`${PAD} mt-5 mb-6 grid grid-cols-4 gap-1.5 text-base`}>
          {STEPS.map((step, index) => (
            <li key={step} aria-current={step === stage ? "step" : undefined} className={step === stage ? "font-semibold" : "text-mute"}>
              <span className={`mb-2 block h-2 rounded ${index <= reached ? "bg-[#343a38]" : "bg-track"}`} aria-hidden="true" />
              {step === "new" ? "Applied" : STAGE_NAMES[step]}
            </li>
          ))}
        </ol>
      ) : (
        <p className={`${PAD} mt-4 mb-6 font-semibold`}>
          {stage === "withdrawn" ? "You withdrew this application." : "Not selected this time. Your scores can still fit other jobs."}
        </p>
      )}
      {stage === "invited" && interview && (
        <div className={`${PAD} ${open ? "bg-peach" : "bg-stone"} py-6`}>
          <h3 className="text-2xl font-semibold tracking-[-0.02em]">
            {{
              waiting: "Can you come to an interview?",
              accepted: "Your interview",
              declined: "You declined the interview",
              another_time: "You asked for another time",
              cancelled: "The interview was cancelled",
            }[interview.status]}
          </h3>
          <p className="mt-1">
            {interview.status === "another_time"
              ? "The company can now suggest a new one."
              : `${momentOf(interview.starts_at)}, Pakistani time. ${interview.place === "online" ? "Online" : "At their office"}.`}
          </p>
          {open && interview.details && (
            <p className="mt-1 [overflow-wrap:anywhere]">
              {/^https:\/\/\S+$/.test(interview.details) ? (
                <a href={interview.details} target="_blank" rel="noopener" className="font-semibold underline underline-offset-4">
                  {interview.details}
                </a>
              ) : (
                interview.details
              )}
            </p>
          )}
          {open && (
            <div className="mt-5">
              <AnswerForm interviewId={interview.id} accepted={interview.status === "accepted"} />
            </div>
          )}
        </div>
      )}
      <div className={`${PAD} grid gap-x-10 gap-y-6 border-t border-line py-6 lg:grid-cols-2`}>
        <div>
          <h3 className="text-xl font-semibold tracking-[-0.01em]">What happened</h3>
          <ul className="mt-2">
            {events.map((item, index) => (
              <li key={index} className="grid grid-cols-[120px_minmax(0,1fr)] gap-x-4 border-t border-line py-2.5">
                <span className="text-base text-mute">{dayOf(item.at)}</span>
                <span>{item.text}</span>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-xl font-semibold tracking-[-0.01em]">What they see</h3>
          <ul className="mt-2">
            {job.match.skills.map(({ skill, score }) => (
              <li key={skill} className="flex justify-between gap-4 border-t border-line py-2.5">
                {skill}
                <b className="font-semibold">{score}</b>
              </li>
            ))}
            <li className="flex justify-between gap-4 border-t border-line py-2.5">
              Your CV file
              <b className="font-semibold">Hidden</b>
            </li>
          </ul>
        </div>
        {active && <WithdrawForm applicationId={application.id} title={job.title} />}
      </div>
    </Panel>
  );
}
