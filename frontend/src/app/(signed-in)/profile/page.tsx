import type { Metadata } from "next";
import Link from "next/link";
import { Activity } from "@/components/app/activity";
import { ChangedBar } from "@/components/app/changed-bar";
import { SourceBody } from "@/components/app/first-day";
import { StartButton } from "@/components/app/evaluation-forms";
import { SkillRow } from "@/components/app/skill-row";
import { AppPage } from "@/components/app/app-page";
import { Notes, Panel, PanelTitle, primaryButton, smallButton } from "@/components/app/ui";
import { AlertIcon } from "@/components/icons";
import { api, requireMeWith, type Evaluations } from "@/lib/api";
import { GOAL_SKILLS, PROVEN_FROM, SOURCE_POINTS } from "@/lib/scoring";
import { longDate } from "@/lib/sources";

export const metadata: Metadata = { title: "Your profile" };

const WITHOUT_QUIZ = SOURCE_POINTS.github + SOURCE_POINTS.cv;

export default async function ProfilePage() {
  const [me, { pending, scored }] = await requireMeWith("student", api<Evaluations>("/me/evaluation"));
  const student = me.student!;
  const intro = [student.city, student.goal ? `Goal: ${student.goal.toLowerCase()}` : "No goal yet"].filter(Boolean).join(". ");
  const waiting = pending && pending.status !== "failed";

  return (
    <AppPage
      name={me.full_name}
      title={me.full_name}
      intro={intro}
      area="student"
      aside={
        waiting ? (
          <Link href="/profile/check" className={smallButton}>
            {pending.status === "review" ? "Check what we found" : "See progress"}
          </Link>
        ) : (
          <div className="flex flex-wrap gap-2">
            <Link href="/profile/details" className={smallButton}>
              Your details
            </Link>
            {scored && (
              <Link href="/profile/share" className={smallButton}>
                Share profile
              </Link>
            )}
            {scored && student.ready_for_evaluation && <StartButton quiet>Check my work again</StartButton>}
          </div>
        )
      }
    >
      {scored ? (
        <div className="flex flex-col gap-6">
          {scored.changed && !waiting && (
            <Panel className="overflow-hidden">
              <ChangedBar changed={scored.changed} canCheck={student.ready_for_evaluation} />
            </Panel>
          )}
          <Scores scored={scored} goal={student.goal} />
          <Notes notes={scored.notes} />
          <Panel className="px-[clamp(20px,2.8vw,40px)] py-6">
            <SourceBody id="github" student={student} />
          </Panel>
          <Activity items={scored.activity} until={scored.scored_at} username={student.github_username} />
        </div>
      ) : (
        <Panel className="flex max-w-3xl flex-col items-start gap-4 px-5 py-6 sm:px-8">
          <PanelTitle>No scores yet</PanelTitle>
          <p>Your scores and their proof will show here once your work has been evaluated.</p>
          <Link href={waiting ? "/profile/check" : "/home"} className={primaryButton}>
            {waiting ? "See the check" : student.ready_for_evaluation ? "Go to my evaluation" : "Finish my profile"}
          </Link>
        </Panel>
      )}
    </AppPage>
  );
}

function Scores({ scored, goal }: { scored: NonNullable<Evaluations["scored"]>; goal: string | null }) {
  const needed = (goal && GOAL_SKILLS[goal]) || [];
  const proven = needed.filter((skill) => scored.skills.some((item) => item.skill === skill && item.proven)).length;
  const missing = needed.filter((skill) => !scored.skills.some((item) => item.skill === skill));

  return (
    <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,4fr)_minmax(0,9fr)]">
      <div className="flex flex-col px-[clamp(20px,2.8vw,40px)] py-9 max-lg:border-b max-lg:border-line lg:border-r lg:border-line">
        <PanelTitle>Overall score</PanelTitle>
        {scored.overall === null ? (
          <p className="mt-3">Choose a goal to see your overall score.</p>
        ) : (
          <p className="flex items-end gap-4 pt-7">
            <span className="text-[112px] leading-[0.8] font-semibold tracking-[-0.055em]">{scored.overall}</span>
            <span className="text-mute">out of 100</span>
          </p>
        )}
        <div className="mt-auto flex flex-col gap-3 pt-6 text-base text-mute">
          {scored.overall !== null && (
            <p>
              The average of the {needed.length} skills a {goal!.toLowerCase()} needs. You have proven {proven} of them.
            </p>
          )}
          <p>
            GitHub and your CV give {WITHOUT_QUIZ} points at most, so a skill needs a{" "}
            <Link href="/quizzes" className="font-semibold text-ink underline underline-offset-4">
              quiz
            </Link>{" "}
            to be proven. LeetCode is not counted yet.
          </p>
          <p>Scored on {longDate.format(new Date(scored.scored_at))}.</p>
        </div>
        <Link href={scored.overall === null ? "/settings" : "/jobs"} className={`${primaryButton} mt-5`}>
          {scored.overall === null ? "Choose a goal" : "See jobs for these skills"}
        </Link>
      </div>
      <div>
        <div className="flex flex-wrap items-baseline justify-between gap-x-4 px-[clamp(20px,2.8vw,40px)] py-5">
          <PanelTitle>Skill scores</PanelTitle>
          <span className="text-base text-mute">Proven from {PROVEN_FROM}</span>
        </div>
        {scored.skills.map((score) => (
          <SkillRow key={score.skill} score={score} most={scored.source_points} />
        ))}
        {missing.map((skill) => (
          <div key={skill} className="flex items-center justify-between gap-6 border-t border-line px-[clamp(20px,2.8vw,40px)] py-4">
            <span>
              <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{skill}</span>
              <span className="block text-base text-mute">Your goal needs this, and we found nothing yet</span>
            </span>
            <span className="inline-flex items-center gap-2 text-[32px] leading-none font-semibold tracking-[-0.035em] text-amber">
              <AlertIcon size={20} />0
            </span>
          </div>
        ))}
      </div>
    </Panel>
  );
}
