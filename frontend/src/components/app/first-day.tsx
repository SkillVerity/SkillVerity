import Link from "next/link";
import { StartButton } from "@/components/app/evaluation-forms";
import { CvForm, LeetCodeForm } from "@/components/app/profile-forms";
import { choiceClass, Panel, PanelTitle, primaryButton, smallButton } from "@/components/app/ui";
import { AlertIcon, GitHubIcon, TickIcon } from "@/components/icons";
import type { Student } from "@/lib/api";
import { connectGitHub, pickPrivateProjects, saveGoal, stopPrivateProjects } from "@/lib/profile-actions";
import { PROFILE_STEPS, type StepId } from "@/lib/profile-steps";
import { GOAL_SKILLS, GOALS, PROVEN_FROM, SOURCE_POINTS } from "@/lib/scoring";

export const SOURCE_NAMES: Record<StepId, string> = { github: "GitHub", cv: "CV", leetcode: "LeetCode" };

/** The controls to add or change one source. Settings uses them too. */
export function SourceBody({ id, student }: { id: StepId; student: Student }) {
  switch (id) {
    case "github":
      return (
        <>
          <form action={connectGitHub} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
            {student.github_username ? (
              <>
                <p>
                  Connected as <b className="font-semibold">{student.github_username}</b>
                  <span className="block text-base text-mute">We read all of this account’s own public projects.</span>
                </p>
                <button className={smallButton}>Use a different GitHub account</button>
              </>
            ) : (
              <>
                <p>Sign in to GitHub to show the work is yours.</p>
                <button className={`${primaryButton} gap-2.5`}>
                  <GitHubIcon />
                  Connect GitHub
                </button>
              </>
            )}
          </form>
          {student.github_username && <PrivateProjects state={student.private_projects} />}
        </>
      );
    case "cv":
      return <CvForm filename={student.cv?.filename ?? null} />;
    case "leetcode":
      return <LeetCodeForm username={student.leetcode_username} />;
  }
}

/** Lets the student share private projects. GitHub itself asks which ones. */
function PrivateProjects({ state }: { state: Student["private_projects"] }) {
  if (state === "not_ready") return null;
  const on = state === "on";
  return (
    <div className="mt-4 flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-t border-line pt-4">
      <p className="flex-[1_1_300px]">
        <b className="font-semibold">Private projects</b>
        <span className="block text-base text-mute">
          {on
            ? "We may read the ones you picked on GitHub. Companies see how many points they give, never their names or code."
            : "You pick them on GitHub, and we can only read them. Companies see how many points they give, never their names or code."}
        </span>
      </p>
      <div className="flex flex-wrap gap-2">
        <form action={pickPrivateProjects}>
          <button className={smallButton}>{on ? "Change my choice" : "Choose private projects"}</button>
        </form>
        {on && (
          <form action={stopPrivateProjects}>
            <button className={smallButton}>Stop sharing</button>
          </form>
        )}
      </div>
    </div>
  );
}

function Status({ done, neededFor }: { done: boolean; neededFor: "profile" | "evaluation" }) {
  if (done) {
    return (
      <span className="inline-flex items-center gap-2 text-base font-semibold text-green">
        <TickIcon />
        Added
      </span>
    );
  }
  return neededFor === "profile" ? (
    <span className="inline-flex items-center gap-2 text-base font-semibold text-amber">
      <AlertIcon />
      Needed
    </span>
  ) : (
    <span className="text-base text-mute">Needed before your evaluation</span>
  );
}

/** What a student sees on Home until the first scores are there. */
export function FirstDay({ student }: { student: Student }) {
  const needed = (student.goal && GOAL_SKILLS[student.goal]) || [];
  return (
    <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
      <Panel className="divide-y divide-line">
        {PROFILE_STEPS.map(({ id, neededFor, isDone }) => (
          <div key={id} className="flex flex-col gap-4 px-5 py-6 sm:px-[30px]">
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <PanelTitle>{SOURCE_NAMES[id]}</PanelTitle>
              <Status done={isDone(student)} neededFor={neededFor} />
            </div>
            <SourceBody id={id} student={student} />
            <p className="text-base text-mute">Up to {SOURCE_POINTS[id]} points a skill</p>
          </div>
        ))}
      </Panel>

      <Panel className="px-5 py-6 sm:px-[30px]">
        <PanelTitle>{student.goal ? `What a ${student.goal.toLowerCase()} needs` : "Your goal"}</PanelTitle>
        <p className="mt-1 text-mute">
          {student.goal ? "Nothing is scored until we have read your work." : "Choose one to see the skills it needs."}
        </p>
        <form action={saveGoal} className="mt-4 grid gap-2 sm:grid-cols-3">
          {GOALS.map((goal) => (
            <button key={goal} name="goal" value={goal} aria-pressed={student.goal === goal} className={choiceClass}>
              {goal}
            </button>
          ))}
        </form>
        {needed.length > 0 && (
          <>
            <ul className="mt-5 border-b border-line">
              {needed.map((skill) => (
                <li
                  key={skill}
                  className="grid min-h-[60px] grid-cols-[minmax(0,5fr)_minmax(0,7fr)_auto] items-center gap-4 border-t border-line"
                >
                  <span className="font-semibold">{skill}</span>
                  <span className="relative h-3 rounded bg-track" aria-hidden="true">
                    <span className="absolute -top-1 left-1/2 -ml-px h-5 w-0.5 bg-ink" />
                  </span>
                  <span className="text-base text-mute">No score</span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-base text-mute">The line marks {PROVEN_FROM}, where a skill counts as proven.</p>
          </>
        )}
        {student.ready_for_evaluation ? (
          <div className="mt-6">
            <StartButton>Evaluate my skills</StartButton>
          </div>
        ) : (
          <Link href="/#scores" className={`${smallButton} mt-6 min-h-13 w-full text-lg`}>
            How scores work
          </Link>
        )}
      </Panel>
    </div>
  );
}
