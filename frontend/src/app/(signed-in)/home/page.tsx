import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { FirstDay } from "@/components/app/first-day";
import { BAR, ChangedBar } from "@/components/app/changed-bar";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, primaryButton, secondaryButton, smallButton } from "@/components/app/ui";
import { StatusIcon } from "@/components/icons";
import { api, requireMeWith, type Applications, type Evaluations, type Job, type Opportunity, type Student } from "@/lib/api";
import { GOAL_SKILLS, PROVEN_FROM } from "@/lib/scoring";
import { shortDate } from "@/lib/sources";

export const metadata: Metadata = { title: "Home" };

const NOTICES = new Map([
  ["github-failed", "GitHub was not connected. Please try again."],
  ["github-taken", "That GitHub account is already connected to another SkillVerity profile."],
]);

type Scored = NonNullable<Evaluations["scored"]>;

function firstDayHeading(student: Student, firstName: string) {
  if (student.ready_for_evaluation) {
    return { title: `${firstName}, your profile is ready`, intro: "You have added everything we need. Now have your skills evaluated." };
  }
  if (student.profile_complete) {
    return { title: "Your profile is complete", intro: "Add your LeetCode username when you want your skills evaluated." };
  }
  return {
    title: `Hello, ${firstName}. Complete your profile`,
    intro: "Your scores come from work you have already done. Start with GitHub and your CV.",
  };
}

export default async function HomePage({ searchParams }: PageProps<"/home">) {
  // Ask for everything at once. The page waits only for the scores, and each other part shows as
  // soon as its own answer is there.
  const jobs = later(api<{ jobs: Job[] }>("/me/jobs"));
  const opportunities = later(api<Opportunity[]>("/me/opportunities"));
  const applications = later(api<Applications>("/me/applications"));
  const [me, { pending, scored }] = await requireMeWith("student", api<Evaluations>("/me/evaluation"));
  const student = me.student!;
  const firstName = me.full_name.split(" ")[0]!;
  const notice = NOTICES.get(String((await searchParams).notice));
  const alert = notice && (
    <p role="alert" className="mb-6 rounded-2xl bg-peach px-5 py-4 sm:px-8">
      {notice}
    </p>
  );
  const open = pending && <PendingBar status={pending.status} />;

  if (!scored) {
    return (
      <AppPage name={me.full_name} {...firstDayHeading(student, firstName)} area="student">
        {alert}
        {open && <Panel className="mb-6 overflow-hidden">{open}</Panel>}
        <FirstDay student={student} />
      </AppPage>
    );
  }

  const { intro, skills, next } = standing(scored, student.goal);
  return (
    <AppPage name={me.full_name} title={`Hello, ${firstName}`} intro={intro} area="student">
      {alert}
      <div className="flex flex-col gap-6">
        <Panel className="overflow-hidden">
          <div className="grid lg:grid-cols-[minmax(0,3fr)_minmax(0,5fr)_minmax(0,4fr)]">
            <Overall scored={scored} goal={student.goal} />
            <Skills skills={skills} />
            <NextSkill next={next} goal={student.goal} />
          </div>
          <Suspense>
            <InvitationBar data={applications} />
          </Suspense>
          {open || (scored.changed && <ChangedBar changed={scored.changed} canCheck={student.ready_for_evaluation} />)}
        </Panel>
        <Panel className="grid overflow-hidden lg:grid-cols-2">
          <Suspense fallback={<Waiting />}>
            <BestJobs data={jobs} />
          </Suspense>
          <Suspense fallback={<Waiting />}>
            <Soon data={opportunities} />
          </Suspense>
        </Panel>
      </div>
    </AppPage>
  );
}

/** Starts a question now that is awaited further down the page. */
function later<T>(answer: Promise<T>) {
  answer.catch(() => {}); // The part that awaits it shows the problem.
  return answer;
}

/** Holds the place of a list that is on its way. */
function Waiting() {
  return (
    <div className="p-[clamp(20px,2.1vw,32px)]">
      <p role="status" className="sr-only">
        Loading
      </p>
      <div className="h-7 w-48 rounded bg-track motion-safe:animate-pulse" />
      <div className="mt-5 h-52 rounded bg-track motion-safe:animate-pulse" />
    </div>
  );
}

/** A company asks for an interview, or asks the student to apply. */
async function InvitationBar({ data }: { data: Promise<Applications> }) {
  const { applications, invites } = await data;
  const meeting = applications.find((item) => item.stage === "invited" && item.interview?.status === "waiting");
  const invite = invites[0];
  if (!meeting && !invite) return null;
  return (
    <div className={BAR}>
      <p className="flex-[1_1_300px] [overflow-wrap:anywhere]">
        <b className="font-semibold">
          {meeting ? `${meeting.job.company_name} invites you to an interview.` : `${invite!.job.company_name} found you.`}
        </b>{" "}
        {meeting ? `For ${meeting.job.title}. Answer when you can.` : `They ask you to apply for ${invite!.job.title}.`}
      </p>
      <Link href="/jobs/applications" className={smallButton}>
        {meeting ? "Answer" : "See the job"}
      </Link>
    </div>
  );
}

type SkillLine = { skill: string; total: number; proven: boolean };

/** The goal's skills with their scores, or the strongest skills when there is no goal. */
function standing(scored: Scored, goal: string | null) {
  const strongest = scored.skills.slice(0, 4).map((item) => item.skill);
  const needed = goal ? (GOAL_SKILLS[goal] ?? []) : strongest;

  const skills: SkillLine[] = needed.map((skill) => {
    const found = scored.skills.find((item) => item.skill === skill);
    return { skill, total: found?.total ?? 0, proven: found?.proven ?? false };
  });
  const proven = skills.filter((item) => item.proven);
  // The closest to the line comes first, because it takes the least work.
  const missing = skills.filter((item) => !item.proven).sort((a, b) => b.total - a.total);
  const next = missing[0];

  let intro = "Choose a goal in Settings to see how close you are to it.";
  if (goal) {
    intro = `You have proven ${proven.length} of the ${skills.length} skills a ${goal.toLowerCase()} needs.`;
    if (next) intro += ` ${next.skill} is next.`;
  }
  return { skills, next, intro };
}

function Overall({ scored, goal }: { scored: Scored; goal: string | null }) {
  return (
    <div className="flex flex-col px-[clamp(20px,2.8vw,40px)] pt-7 pb-6">
      {scored.overall === null ? (
        <PanelTitle>No goal yet</PanelTitle>
      ) : (
        <span className="-ml-[0.04em] text-[112px] leading-[0.8] font-semibold tracking-[-0.055em]">{scored.overall}</span>
      )}
      <b className="mt-5 font-semibold">{scored.overall === null ? "Your overall score needs a goal" : "Overall score out of 100"}</b>
      <span className="mb-5 text-base text-mute">{goal ? `Goal: ${goal.toLowerCase()}` : "It is the average of the skills your goal needs."}</span>
      <Link href={goal ? "/profile" : "/settings"} className={`${secondaryButton} mt-auto`}>
        {goal ? "See your profile" : "Choose a goal"}
      </Link>
    </div>
  );
}

function Skills({ skills }: { skills: SkillLine[] }) {
  return (
    <div className="flex flex-col border-line px-[clamp(20px,2.1vw,32px)] py-6 max-lg:border-t lg:border-l">
      <PanelTitle>Your skills</PanelTitle>
      <ul className="flex flex-1 flex-col">
        {skills.map(({ skill, total, proven }) => (
          <li key={skill} className="grid min-h-11 flex-1 grid-cols-[112px_minmax(0,1fr)_64px] items-center gap-3 sm:grid-cols-[minmax(0,5fr)_minmax(0,8fr)_72px] sm:gap-4">
            <span className="font-medium">{skill}</span>
            <span className="relative block h-2.5 rounded bg-track" aria-hidden="true">
              <span className={`block h-full rounded ${proven ? "bg-green" : "bg-orange"}`} style={{ width: `${total}%` }} />
              <span className="absolute -top-1 left-1/2 -ml-px h-[18px] w-0.5 bg-ink" />
            </span>
            <span
              className={`inline-flex items-center justify-end gap-[7px] text-2xl leading-none font-semibold tracking-[-0.02em] ${proven ? "text-green" : "text-amber"}`}
            >
              <StatusIcon proven={proven} />
              <span className="sr-only">{proven ? "Proven, " : "Needs proof, "}</span>
              {total}
            </span>
          </li>
        ))}
      </ul>
      <p className="text-base text-mute">The line on each bar marks {PROVEN_FROM}, where a skill is proven.</p>
    </div>
  );
}

function NextSkill({ next, goal }: { next?: SkillLine; goal: string | null }) {
  const big = "mt-1 text-[28px] leading-[1.15] font-semibold tracking-[-0.028em]";
  return (
    <div className="flex flex-col border-line bg-stone px-[clamp(20px,2.1vw,32px)] py-6 max-lg:border-t lg:border-l">
      <p className="text-mute">{next ? "Your next skill" : "Well done"}</p>
      <h2 className={big}>{next ? `Prove ${next.skill}` : goal ? "You reached your goal" : "Every skill here is proven"}</h2>
      <p className="mt-2.5 mb-5 text-pretty">
        {next
          ? `You have ${next.total} of the ${PROVEN_FROM} points it needs. The quiz gives the most points, and your roadmap shows what to learn first.`
          : "Look for a job that asks for these skills."}
      </p>
      <div className="mt-auto flex flex-wrap gap-2">
        <Link href={next ? `/quizzes?skill=${encodeURIComponent(next.skill)}` : "/jobs"} className={`${primaryButton} flex-1`}>
          {next ? "Take the quiz" : "See my jobs"}
        </Link>
        {next && (
          <Link href={`/roadmaps?skill=${encodeURIComponent(next.skill)}`} className={`${secondaryButton} flex-1`}>
            See the roadmap
          </Link>
        )}
      </div>
    </div>
  );
}

function PendingBar({ status }: { status: "collecting" | "review" | "failed" }) {
  const [strong, rest, button] = {
    collecting: ["We are reading your work.", "This can take a few minutes.", "See progress"],
    review: ["We found your skills.", "Check them before we score them.", "Check skills"],
    failed: ["We could not finish the last check.", "Open it to see why.", "See why"],
  }[status];
  return (
    <div className={BAR}>
      <p className="flex-[1_1_300px]">
        <b className="font-semibold">{strong}</b> {rest}
      </p>
      <Link href="/profile/check" className={smallButton}>
        {button}
      </Link>
    </div>
  );
}

const ROW = "flex min-h-[74px] items-center gap-4 border-t border-line px-[clamp(20px,2.1vw,32px)] py-3";
const HEAD = "flex items-baseline justify-between gap-4 px-[clamp(20px,2.1vw,32px)] pt-5 pb-3.5";
const MORE = "text-base font-semibold whitespace-nowrap underline underline-offset-4";

async function BestJobs({ data }: { data: Promise<{ jobs: Job[] }> }) {
  const jobs = (await data).jobs.slice(0, 3);
  return (
    <div>
      <div className={HEAD}>
        <PanelTitle>Best job matches</PanelTitle>
        <Link href="/jobs" className={MORE}>
          All jobs
        </Link>
      </div>
      {!jobs.length && <p className={`${ROW} text-mute`}>No open job asks for your skills right now.</p>}
      <ul>
        {jobs.map((job) => {
          const missing = job.match.skills.find((skill) => !skill.proven);
          return (
            <li key={job.id}>
              <Link href={`/jobs/${job.id}`} className={`${ROW} -outline-offset-4 hover:bg-[#fafafb]`}>
                <b className="w-19 flex-none text-2xl leading-tight font-semibold tracking-[-0.03em]">{job.match.percent}%</b>
                <span className="min-w-0 flex-1 [overflow-wrap:anywhere]">
                  <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{job.title}</span>
                  <span className="block text-base text-mute">
                    {job.company_name}, {job.place}
                  </span>
                </span>
                {missing && <span className="max-w-36 text-right text-base text-mute max-sm:hidden">Missing {missing.skill}</span>}
              </Link>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function daysLeft(date: string) {
  const days = Math.ceil((new Date(date).getTime() - Date.now()) / 86_400_000);
  return days <= 1 ? "Last day" : `${days} days left`;
}

async function Soon({ data }: { data: Promise<Opportunity[]> }) {
  const items = (await data).filter((item) => item.kind !== "event").slice(0, 3);
  return (
    <div className="border-line max-lg:border-t lg:border-l">
      <div className={HEAD}>
        <PanelTitle>{items.some((item) => item.closes_at) ? "Closing soon" : "Opportunities"}</PanelTitle>
        <Link href="/opportunities" className={MORE}>
          All opportunities
        </Link>
      </div>
      {!items.length && <p className={`${ROW} text-mute`}>Nothing is open right now.</p>}
      <ul>
        {items.map((item) => (
          <li key={item.id}>
            <a href={item.url} target="_blank" rel="noopener" className={`${ROW} -outline-offset-4 hover:bg-[#fafafb]`}>
              <b className="w-19 flex-none text-2xl leading-tight font-semibold tracking-[-0.03em]">
                {item.closes_at ? shortDate.format(new Date(item.closes_at)) : <span className="text-base tracking-normal">Open</span>}
              </b>
              <span className="min-w-0 flex-1 [overflow-wrap:anywhere]">
                <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{item.title}</span>
                <span className="block text-base text-mute first-letter:uppercase">
                  {item.kind}, {item.place}
                </span>
              </span>
              {item.closes_at && <span className="text-right text-base text-mute max-sm:hidden">{daysLeft(item.closes_at)}</span>}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
