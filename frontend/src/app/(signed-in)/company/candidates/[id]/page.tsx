import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { DecisionPanel } from "@/components/app/decision-forms";
import { MatchSum } from "@/components/app/match";
import { ScoreNumber } from "@/components/app/score-bar";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle } from "@/components/app/ui";
import { api, ApiError, requireCompanyWith, type CandidateDetail, type SkillScore, type Source, type Stage } from "@/lib/api";
import { DECISION_NAMES, dayOf, list, momentOf, STAGE_NAMES } from "@/lib/hiring";
import { SOURCE_POINTS } from "@/lib/scoring";

export const metadata: Metadata = { title: "Candidate" };

const PAD = "px-[clamp(20px,2.1vw,30px)]";
const STEPS: Stage[] = ["new", "shortlisted", "invited", "hired"];
const SOURCES: { id: Source; name: string; bar: string; weak: string }[] = [
  { id: "github", name: "GitHub", bar: "bg-[#343a38]", weak: "bg-orange" },
  { id: "quiz", name: "Quiz", bar: "bg-[#6a706e]", weak: "bg-[#d9822b]" },
  { id: "leetcode", name: "LeetCode", bar: "bg-[#8d9391]", weak: "bg-orange" },
  { id: "cv", name: "CV", bar: "bg-[#c8cccb]", weak: "bg-[#efc698]" },
];

async function load(id: string): Promise<CandidateDetail> {
  try {
    return await api<CandidateDetail>(`/me/company/candidates/${encodeURIComponent(id)}`);
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 422)) notFound();
    throw error;
  }
}

export default async function CandidatePage({ params }: PageProps<"/company/candidates/[id]">) {
  const { id } = await params;
  const [me, person] = await requireCompanyWith(load(id));
  const required = new Map(person.match.skills.map((skill) => [skill.skill, skill.required]));

  return (
    <AppPage
      name={me.full_name}
      title={person.name}
      intro={`${person.study}. ${person.experience}. ${person.city}. Applied ${dayOf(person.applied_at).toLowerCase() === "today" ? "today" : dayOf(person.applied_at)} for ${person.job_title}`}
      area="employer"
      back={{ label: "All candidates", href: `/company/candidates?job=${person.job_id}` }}
      aside={
        <p className="flex items-end gap-3 font-semibold">
          <span className="text-[72px] leading-[0.85] tracking-[-0.05em]">{person.match.percent}%</span>
          match
        </p>
      }
    >
      <div className="flex flex-col gap-6">
        <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
          <div>
            <div className={`${PAD} flex flex-wrap items-baseline justify-between gap-x-4 py-5`}>
              <PanelTitle>Proof for each skill</PanelTitle>
              <span className="text-base text-mute">
                GitHub {SOURCE_POINTS.github}, quiz {SOURCE_POINTS.quiz}, LeetCode {SOURCE_POINTS.leetcode}, CV {SOURCE_POINTS.cv}. Proven from 50
              </span>
            </div>
            {person.proof.map((score) => (
              <SkillProof key={score.skill} score={score} required={required.get(score.skill) ?? false} />
            ))}
          </div>
          <Decision person={person} askReason={me.company.ask_reason} />
        </Panel>
        <About person={person} />
        <div className="grid items-start gap-6 lg:grid-cols-2">
          <Panel className={`${PAD} py-6`}>
            <MatchSum match={person.match} />
          </Panel>
          {person.question && (
            <Panel className={`${PAD} py-6`}>
              <PanelTitle>A question for the interview</PanelTitle>
              <p className="mt-3 border-t border-line pt-3 text-mute">{person.question.skill} has the lowest score among the required skills</p>
              <p className="mt-1 text-2xl leading-[1.3] font-semibold tracking-[-0.02em] text-balance">{person.question.text}</p>
              <p className="mt-4 font-semibold">A good answer covers</p>
              <ul className="mt-1 flex flex-col gap-1.5">
                {person.question.covers.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
            </Panel>
          )}
        </div>
      </div>
    </AppPage>
  );
}

/** What the person wrote about themselves. Empty while names are hidden. */
function About({ person }: { person: CandidateDetail }) {
  if (!person.about && !person.education && !person.work.length && !person.contact.length) return null;
  return (
    <Panel className={`${PAD} grid gap-x-10 gap-y-5 py-6 lg:grid-cols-2`}>
      <div className="flex flex-col gap-4 [overflow-wrap:anywhere]">
        <PanelTitle>In their own words</PanelTitle>
        {person.about && <p className="whitespace-pre-line">{person.about}</p>}
        {person.education && (
          <p>
            <b className="block font-semibold">Education</b>
            {person.education}
          </p>
        )}
        {person.contact.length > 0 && (
          <p>
            <b className="block font-semibold">Contact</b>
            {person.contact.join(", ")}
          </p>
        )}
      </div>
      {person.work.length > 0 && (
        <div className="[overflow-wrap:anywhere]">
          <h3 className="text-xl font-semibold tracking-[-0.01em]">Experience</h3>
          <ul className="mt-2">
            {person.work.map((work, index) => (
              <li key={index} className="border-t border-line py-3">
                <b className="font-semibold">{[work.title, work.company].filter(Boolean).join(", ")}</b>
                <span className="block text-base text-mute">{[work.period, work.summary].filter(Boolean).join(". ")}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      <p className="text-base text-mute lg:col-span-2">Written by the person. Only the proof above is checked.</p>
    </Panel>
  );
}

function SkillProof({ score, required }: { score: SkillScore; required: boolean }) {
  return (
    <div className={`${PAD} border-t border-line pt-4 pb-5`}>
      <div className="flex items-center justify-between gap-4">
        <p className="text-xl font-semibold tracking-[-0.01em]">
          {score.skill} <span className="text-base font-normal tracking-normal text-mute">{required ? "Required" : "Preferred"}</span>
        </p>
        <ScoreNumber total={score.total} proven={score.proven} />
      </div>
      <div className="relative mt-2.5 h-3 rounded bg-track" aria-hidden="true">
        <span className="flex h-full overflow-hidden rounded">
          {SOURCES.map(({ id, bar, weak }) => (
            <span key={id} className={score.proven ? bar : weak} style={{ width: `${score[id]}%` }} />
          ))}
        </span>
        <span className="absolute -top-1 left-1/2 -ml-px h-5 w-0.5 bg-ink outline outline-white" />
      </div>
      <dl className="mt-3 grid gap-x-6 gap-y-2 text-base sm:grid-cols-2">
        {SOURCES.map(({ id, name }) => {
          const titles = [...new Set(score.evidence.filter((item) => item.source === id).map((item) => (id === "quiz" ? item.detail : item.title)))];
          const more = titles.length > 2 ? [titles[0]!, `${titles.length - 1} more`] : titles;
          const secret = id === "github" ? score.private_points : 0;
          const none = { github: "no project found", quiz: "not taken", leetcode: "not counted yet", cv: "not on the CV" }[id];
          return (
            <div key={id} className="min-w-0 [overflow-wrap:anywhere]">
              <dt className="font-semibold">{name}</dt>
              <dd className="text-mute">
                {score[id]} of {SOURCE_POINTS[id]}, {more.length ? list.format(more) : secret ? "private projects only" : none}
                {secret > 0 && <span className="block">{secret} of these points come from private projects that only the student can open</span>}
              </dd>
            </div>
          );
        })}
      </dl>
    </div>
  );
}

function statusLine({ stage, interview }: CandidateDetail) {
  switch (stage) {
    case "new":
      return "Not decided yet. Look at the proof first.";
    case "shortlisted":
      return "On your shortlist. Invite them when you are ready.";
    case "hired":
      return "Hired. Well done, both of you.";
    case "not_selected":
      return "Not selected. You can change your mind.";
    default:
      break;
  }
  if (!interview) return "The interview was cancelled. You can plan another one.";
  const when = `${momentOf(interview.starts_at)}, ${interview.place === "online" ? "online" : "our office"}.`;
  return {
    waiting: `Invited for ${when} Waiting for a reply.`,
    accepted: `Interview on ${when}`,
    declined: "They declined the interview.",
    another_time: `They asked for another time than ${when}`,
    cancelled: "",
  }[interview.status];
}

function Decision({ person, askReason }: { person: CandidateDetail; askReason: boolean }) {
  const reached = STEPS.indexOf(person.stage);
  const replan = person.stage === "invited" && !["waiting", "accepted"].includes(person.interview?.status ?? "");
  return (
    <div className={`${PAD} border-line bg-stone py-6 max-lg:border-t lg:border-l`}>
      <PanelTitle>Your decision</PanelTitle>
      <ol className="mt-5 grid grid-cols-4 gap-1.5 text-base">
        {STEPS.map((step, index) => (
          <li key={step} aria-current={step === person.stage ? "step" : undefined} className={step === person.stage ? "font-semibold" : "text-mute"}>
            <span className={`mb-2 block h-2 rounded ${index <= reached ? "bg-[#343a38]" : "bg-[#d9dcdb]"}`} aria-hidden="true" />
            {STAGE_NAMES[step]}
          </li>
        ))}
      </ol>
      <p className="my-5">
        {statusLine(person)}{" "}
        {replan && (
          <a href={`/company/interviews?person=${person.id}`} className="font-semibold underline underline-offset-4">
            Pick another time
          </a>
        )}
      </p>
      <DecisionPanel key={person.stage} id={person.id} stage={person.stage} askReason={askReason} />
      <div className="mt-6 border-t border-line pt-5">
        <h3 className="text-xl font-semibold tracking-[-0.01em]">History</h3>
        <ul className="mt-3 flex flex-col gap-3">
          {person.history.map((item, index) => (
            <li key={index} className="grid grid-cols-[112px_minmax(0,1fr)] gap-x-4">
              <span className="text-base text-mute">{dayOf(item.at)}</span>
              <span className="[overflow-wrap:anywhere]">
                <b className="font-semibold">
                  {DECISION_NAMES[item.decision]} by {item.by}
                </b>
                {item.reason && <span className="block text-base text-mute">{item.reason}</span>}
              </span>
            </li>
          ))}
          <li className="grid grid-cols-[112px_minmax(0,1fr)] gap-x-4">
            <span className="text-base text-mute">{dayOf(person.applied_at)}</span>
            <span>
              <b className="font-semibold">Applied</b>
              <span className="block text-base text-mute">Shared scores and proof with your company</span>
            </span>
          </li>
        </ul>
      </div>
    </div>
  );
}
