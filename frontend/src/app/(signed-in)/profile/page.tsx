import type { Metadata } from "next";
import Link from "next/link";
import { AboutForm, CvForm, LeetCodeForm } from "@/components/app/profile-forms";
import { AppPage, choiceClass, Panel, PanelTitle, primaryButton, smallButton } from "@/components/app/ui";
import { AlertIcon, GitHubIcon, TickIcon } from "@/components/icons";
import { requireMe, type Student } from "@/lib/api";
import { connectGitHub, saveGoal, saveVisibility } from "@/lib/profile-actions";
import { PROFILE_STEPS, type StepId } from "@/lib/profile-steps";
import { GOAL_SKILLS, GOALS, PROVEN_FROM, SOURCE_POINTS } from "@/lib/scoring";

export const metadata: Metadata = { title: "Your profile" };

const NOTICES = new Map([
  ["github-failed", "GitHub was not connected. Please try again."],
  ["github-taken", "That GitHub account is already connected to another SkillVerity profile."],
]);

const NAMES: Record<StepId, string> = { github: "GitHub", cv: "CV", leetcode: "LeetCode" };

function heading(student: Student, firstName: string) {
  if (student.ready_for_evaluation) return { title: `${firstName}, your profile is ready`, intro: "You have added everything we need. Open Scores to have your skills evaluated." };
  if (student.profile_complete) return { title: "Your profile is complete", intro: "Add your LeetCode username when you want your skills evaluated." };
  return { title: `Hello, ${firstName}. Complete your profile`, intro: "Your scores come from work you have already done. Start with GitHub and your CV." };
}

function StepBody({ id, student }: { id: StepId; student: Student }) {
  switch (id) {
    case "github":
      return student.github_username ? (
        <form action={connectGitHub} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
          <p>
            Connected as <b className="font-semibold">{student.github_username}</b>
            <span className="block text-base text-mute">We read public work only.</span>
          </p>
          <button className={smallButton}>Use a different GitHub account</button>
        </form>
      ) : (
        <form action={connectGitHub} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
          <p>Sign in to GitHub to show the work is yours.</p>
          <button className={`${primaryButton} gap-2.5`}>
            <GitHubIcon />
            Connect GitHub
          </button>
        </form>
      );
    case "cv":
      return <CvForm filename={student.cv?.filename ?? null} />;
    case "leetcode":
      return <LeetCodeForm username={student.leetcode_username} />;
  }
}

function StepStatus({ done, neededFor }: { done: boolean; neededFor: "profile" | "evaluation" }) {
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

export default async function ProfilePage({ searchParams }: PageProps<"/profile">) {
  const me = await requireMe("student");
  const student = me.student!;
  const { title, intro } = heading(student, me.full_name.split(" ")[0]!);
  const notice = NOTICES.get(String((await searchParams).notice));

  return (
    <AppPage name={me.full_name} title={title} intro={intro} current="/profile">
      {student.ready_for_evaluation && (
        <Link href="/scores" className={`${primaryButton} mb-6`}>
          Open my scores
        </Link>
      )}
      {notice && (
        <p role="alert" className="mb-6 rounded-2xl bg-peach px-6 py-4">
          {notice}
        </p>
      )}
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <Panel className="divide-y divide-line">
          {PROFILE_STEPS.map(({ id, neededFor, isDone }) => (
            <div key={id} className="flex flex-col gap-4 px-5 py-6 sm:px-8">
              <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                <PanelTitle>{NAMES[id]}</PanelTitle>
                <StepStatus done={isDone(student)} neededFor={neededFor} />
              </div>
              <StepBody id={id} student={student} />
              <p className="text-base text-mute">Up to {SOURCE_POINTS[id]} points a skill</p>
            </div>
          ))}
        </Panel>

        <div className="flex flex-col gap-6">
          <Panel className="px-5 py-6 sm:px-8">
            <PanelTitle>Your goal</PanelTitle>
            <form action={saveGoal} className="mt-4 grid gap-2 sm:grid-cols-3">
              {GOALS.map((goal) => (
                <button key={goal} name="goal" value={goal} aria-pressed={student.goal === goal} className={choiceClass}>
                  {goal}
                </button>
              ))}
            </form>
            {student.goal ? (
              <>
                <ul className="mt-5 border-b border-line">
                  {GOAL_SKILLS[student.goal]?.map((skill) => (
                    <li key={skill} className="border-t border-line py-3 font-semibold">
                      {skill}
                    </li>
                  ))}
                </ul>
                <p className="mt-3 text-base text-mute">This goal needs these skills. Each counts as proven from {PROVEN_FROM} points.</p>
              </>
            ) : (
              <p className="mt-3 text-base text-mute">Choose one to see the skills it needs. You can change it later.</p>
            )}
          </Panel>

          <Panel className="px-5 py-6 sm:px-8">
            <PanelTitle>For job matching</PanelTitle>
            <p className="mt-1 mb-4 text-base text-mute">Jobs compare these with what they ask for.</p>
            <AboutForm city={student.city} hasDegree={student.has_degree} years={student.years_experience} />
          </Panel>

          <Panel className="px-5 py-6 sm:px-8">
            <PanelTitle>Who can see your scores</PanelTitle>
            <form action={saveVisibility} className="mt-4 grid grid-cols-2 gap-2">
              <button name="visible" value="yes" aria-pressed={student.visible_to_companies} className={choiceClass}>
                Verified companies
              </button>
              <button name="visible" value="no" aria-pressed={!student.visible_to_companies} className={choiceClass}>
                Only me
              </button>
            </form>
            <p className="mt-3 text-base text-mute">
              {student.visible_to_companies
                ? "Companies we have checked will be able to see your scores and proof."
                : "No company can find you until you change this."}
            </p>
          </Panel>
        </div>
      </div>
    </AppPage>
  );
}
