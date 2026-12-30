import type { Metadata } from "next";
import Link from "next/link";
import { BAR } from "@/components/app/changed-bar";
import { AppPage } from "@/components/app/app-page";
import { StartQuiz } from "@/components/app/quiz-form";
import { Panel, PanelTitle, smallButton } from "@/components/app/ui";
import { StatusIcon } from "@/components/icons";
import { api, requireMeWith, type QuizList } from "@/lib/api";
import { SOURCE_POINTS } from "@/lib/scoring";
import { dayAndMonth } from "@/lib/sources";

export const metadata: Metadata = { title: "Quizzes" };

const PAD = "px-[clamp(20px,2.8vw,40px)]";

export default async function QuizzesPage({ searchParams }: PageProps<"/quizzes">) {
  const [me, { skills, open_id, left_today, ai, ai_service }] = await requireMeWith("student", api<QuizList>("/me/quizzes"));
  // A link such as "Take the Docker quiz" brings its skill to the top.
  const asked = (await searchParams).skill;
  const sorted = [...skills].sort((a, b) => Number(b.skill === asked) - Number(a.skill === asked));

  return (
    <AppPage
      name={me.full_name}
      title="Quizzes"
      intro={`Show what you know in 30 minutes. A quiz gives up to ${SOURCE_POINTS.quiz} points for its skill.`}
      area="student"
    >
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,340px)]">
        <Panel className="overflow-hidden">
          {open_id && (
            <div className={BAR}>
              <p className="flex-[1_1_300px]">
                <b className="font-semibold">You have a quiz that is not finished.</b> The time keeps running while you are away.
              </p>
              <Link href={`/quizzes/${open_id}`} className={smallButton}>
                Go on
              </Link>
            </div>
          )}
          <ul>
            {sorted.map((row) => (
              <li key={row.skill} className={`${PAD} grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-6 gap-y-2 border-line py-3.5 not-first:border-t`}>
                <span className="min-w-0">
                  <span className="flex flex-wrap items-baseline gap-x-3">
                    <b className="text-xl leading-snug font-semibold tracking-[-0.01em]">{row.skill}</b>
                    <span className={`inline-flex items-center gap-1.5 text-base font-semibold ${row.proven ? "text-green" : "text-amber"}`}>
                      <StatusIcon proven={row.proven} />
                      <span className="sr-only">{row.proven ? "Proven, " : "Needs proof, "}</span>
                      {row.total}
                    </span>
                  </span>
                  <span className="block text-base text-mute">
                    {row.best === null
                      ? row.in_goal
                        ? "Your goal needs this skill"
                        : "Not taken yet"
                      : `Best result ${row.best}%, on ${dayAndMonth.format(new Date(row.best_on!))}`}
                  </span>
                </span>
                {row.again_at ? (
                  <span className="text-right text-base text-mute">Again from {dayAndMonth.format(new Date(row.again_at))}</span>
                ) : (
                  !open_id && left_today > 0 && <StartQuiz skill={row.skill} again={row.best !== null} />
                )}
              </li>
            ))}
          </ul>
          {!skills.length && <p className={`${PAD} py-6 text-mute`}>There are no quizzes yet.</p>}
        </Panel>
        <Panel className="px-6 py-6">
          <PanelTitle>How it works</PanelTitle>
          <ul className="mt-3 flex flex-col gap-3">
            <li>8 multiple choice questions, 2 questions to answer in your own words, and 1 task where you write code.</li>
            <li>You have 30 minutes. The time cannot be stopped, so start when nobody will disturb you.</li>
            <li>Your best result counts. You can try the same quiz again after 3 days, and take 3 quizzes a day.</li>
            <li>
              Multiple choice gives half of the result, code 30% and theory 20%. Every student is marked with the same rules.
            </li>
            {ai && (
              <li className="text-base text-mute">
                {ai_service} (AI) compares your theory answers, and code that cannot run here, with a fixed list of points. It gets the answers, never
                your name.
              </li>
            )}
          </ul>
          <p className="mt-4 border-t border-line pt-4 text-base text-mute">
            {left_today ? `You can start ${left_today} more ${left_today === 1 ? "quiz" : "quizzes"} today.` : "You took 3 quizzes today. Come back tomorrow."}
          </p>
        </Panel>
      </div>
    </AppPage>
  );
}
