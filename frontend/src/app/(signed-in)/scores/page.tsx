import type { Metadata } from "next";
import Link from "next/link";
import { ReviewForm, StartButton, WaitForResult } from "@/components/app/evaluation-forms";
import { proofLine, SkillRow } from "@/components/app/skill-row";
import { AppPage, Panel, PanelTitle, primaryButton } from "@/components/app/ui";
import { AlertIcon } from "@/components/icons";
import { api, requireMe, type Evaluations, type Student } from "@/lib/api";
import { PROFILE_STEPS } from "@/lib/profile-steps";
import { GOAL_SKILLS, PROVEN_FROM, SOURCE_POINTS } from "@/lib/scoring";

export const metadata: Metadata = { title: "Your scores" };

const MOST_FOR_NOW = SOURCE_POINTS.github + SOURCE_POINTS.cv;
const date = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", timeZone: "Asia/Karachi" });

function heading({ pending, scored }: Evaluations, ready: boolean) {
  if (pending?.status === "review") return { title: "Check the skills we found", intro: "Remove any skill you did not use yourself. We score the rest." };
  if (pending?.status === "collecting") return { title: "We are reading your work", intro: "This can take a few minutes. You can leave this page and come back." };
  if (scored) return { title: "Your scores", intro: `Scored on ${date.format(new Date(scored.scored_at))}. Open a skill to see where every point came from.` };
  if (!ready) return { title: "Your scores", intro: "A few things are missing before we can evaluate your skills." };
  return { title: "Your scores", intro: "We read your public GitHub projects and your CV, then show you what we found." };
}

export default async function ScoresPage() {
  const me = await requireMe("student");
  const student = me.student!;
  const state = await api<Evaluations>("/me/evaluation");
  const { pending, scored } = state;
  const { title, intro } = heading(state, student.ready_for_evaluation);
  const busy = pending?.status === "collecting" || pending?.status === "review";

  return (
    <AppPage name={me.full_name} title={title} intro={intro} current="/scores">
      <div className="flex flex-col gap-6">
        {pending?.status === "failed" && (
          <Panel className="flex flex-col items-start gap-4 px-5 py-6 sm:px-8">
            <PanelTitle>We could not finish the check</PanelTitle>
            <p>{pending.problem}</p>
            {student.ready_for_evaluation && <StartButton>Try again</StartButton>}
          </Panel>
        )}
        {pending?.status === "collecting" && (
          <Panel className="px-5 py-6 sm:px-8">
            <WaitForResult />
            <p role="status">Reading your public GitHub projects and your CV.</p>
          </Panel>
        )}
        {pending?.status === "review" && (
          <Panel className="max-w-3xl px-5 py-6 sm:px-8">
            <Notes notes={pending.notes} />
            {pending.skills.length ? (
              <ReviewForm
                key={pending.id}
                id={pending.id}
                found={pending.skills.map(({ skill, evidence }) => ({ skill, proof: proofLine(evidence) }))}
                alreadyRemoved={pending.removed_skills}
              />
            ) : (
              <div className="flex flex-col items-start gap-4">
                <p>We found no skills we know. Add a public project on GitHub, or describe your work in your CV.</p>
                <StartButton>Check again</StartButton>
              </div>
            )}
          </Panel>
        )}
        {!student.ready_for_evaluation && !busy && !scored && (
          <MissingSteps student={student} />
        )}
        {student.ready_for_evaluation && !pending && !scored && <StartButton>Evaluate my skills</StartButton>}
        {scored && !busy && <Scores scored={scored} goal={student.goal} canCheck={student.ready_for_evaluation && !pending} />}
      </div>
    </AppPage>
  );
}

const STEP_NAMES = { github: "Connect GitHub", cv: "Upload your CV", leetcode: "Add your LeetCode username" };

function MissingSteps({ student }: { student: Student }) {
  const missing = PROFILE_STEPS.filter((step) => !step.isDone(student));
  return (
    <Panel className="flex max-w-3xl flex-col items-start gap-4 px-5 py-6 sm:px-8">
      <PanelTitle>{missing.length === 1 ? "One step is left" : `${missing.length} steps are left`}</PanelTitle>
      <ul className="w-full border-b border-line">
        {missing.map(({ id }) => (
          <li key={id} className="flex items-center gap-3 border-t border-line py-3 font-semibold">
            <AlertIcon className="text-amber" />
            {STEP_NAMES[id]}
          </li>
        ))}
      </ul>
      <Link href="/profile" className={primaryButton}>
        {missing.length === 1 ? STEP_NAMES[missing[0]!.id] : "Finish my profile"}
      </Link>
    </Panel>
  );
}

function Notes({ notes }: { notes: string[] }) {
  return notes.map((note) => (
    <p key={note} className="mb-4 rounded-[10px] bg-peach px-4 py-3 text-base [overflow-wrap:anywhere]">
      {note}
    </p>
  ));
}

type ScoresProps = { scored: NonNullable<Evaluations["scored"]>; goal: string | null; canCheck: boolean };

function Scores({ scored, goal, canCheck }: ScoresProps) {
  const needed = (goal && GOAL_SKILLS[goal]) || [];
  const proven = needed.filter((skill) => scored.skills.some((item) => item.skill === skill && item.proven)).length;
  const missing = needed.filter((skill) => !scored.skills.some((item) => item.skill === skill));

  return (
    <>
      <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,4fr)_minmax(0,9fr)]">
        <div className="flex flex-col gap-4 border-line px-5 py-6 max-lg:border-b sm:px-8 lg:border-r">
          <PanelTitle>Overall score</PanelTitle>
          {scored.overall === null ? (
            <>
              <p>Choose a goal to see your overall score.</p>
              <Link href="/profile" className={`${primaryButton} self-start`}>
                Choose a goal
              </Link>
            </>
          ) : (
            <>
              <p className="flex items-end gap-3">
                <span className="text-[112px] leading-[0.8] font-semibold tracking-[-0.055em]">{scored.overall}</span>
                <span className="text-mute">out of 100</span>
              </p>
              <p className="mt-2 text-base text-mute">
                The average of the {needed.length} skills a {goal!.toLowerCase()} needs. You have proven {proven} of them.
              </p>
            </>
          )}
          <p className="text-base text-mute">
            LeetCode is not counted yet, so a skill can reach {MOST_FOR_NOW} points at most for now.
          </p>
          <div className="mt-auto pt-2">{canCheck && <StartButton quiet>Check my work again</StartButton>}</div>
        </div>
        <div>
          <div className="flex flex-wrap items-baseline justify-between gap-x-4 px-5 py-5 sm:px-8">
            <PanelTitle>Skill scores</PanelTitle>
            <span className="text-base text-mute">Proven from {PROVEN_FROM}</span>
          </div>
          {scored.skills.map((score) => (
            <SkillRow key={score.skill} score={score} />
          ))}
          {missing.map((skill) => (
            <div key={skill} className="flex items-center justify-between gap-6 border-t border-line px-5 py-4 sm:px-8">
              <span>
                <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{skill}</span>
                <span className="block text-base text-mute">Your goal needs this, and we found nothing yet</span>
              </span>
              <span className="text-[32px] leading-none font-semibold tracking-[-0.035em] text-amber">0</span>
            </div>
          ))}
        </div>
      </Panel>
      <Notes notes={scored.notes} />
    </>
  );
}
