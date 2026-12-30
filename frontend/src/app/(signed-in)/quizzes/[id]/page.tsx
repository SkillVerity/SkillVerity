import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { AppPage } from "@/components/app/app-page";
import { MarkQuiz, QuizForm } from "@/components/app/quiz-form";
import { Panel, PanelTitle, primaryButton, secondaryButton } from "@/components/app/ui";
import { AlertIcon, TickIcon } from "@/components/icons";
import { api, ApiError, requireMeWith, type Quiz } from "@/lib/api";
import { SOURCE_POINTS } from "@/lib/scoring";

export const metadata: Metadata = { title: "Quiz" };

async function load(id: string): Promise<Quiz> {
  try {
    return await api<Quiz>(`/me/quizzes/${encodeURIComponent(id)}`);
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 422)) notFound();
    throw error;
  }
}

export default async function QuizPage({ params }: PageProps<"/quizzes/[id]">) {
  const { id } = await params;
  const [me, quiz] = await requireMeWith("student", load(id));
  const intro = {
    open: "Answer in any order. When the time is over, what you have is handed in.",
    marking: "Your answers are safe. They only wait for their marks.",
    done: "This is what you showed. Your best result for this skill counts.",
  }[quiz.status];

  return (
    <AppPage
      name={me.full_name}
      title={`${quiz.skill} quiz`}
      intro={intro}
      area="student"
      back={quiz.status === "open" ? undefined : { label: "All quizzes", href: "/quizzes" }}
    >
      {quiz.status === "open" && <QuizForm quiz={quiz} />}
      {quiz.status === "marking" && (
        <Panel className="flex max-w-3xl flex-col items-start gap-4 px-5 py-6 sm:px-8">
          <PanelTitle>Not marked yet</PanelTitle>
          <p>The AI service that reads your theory answers was busy. Try again in a minute.</p>
          <MarkQuiz id={quiz.id} />
        </Panel>
      )}
      {quiz.status === "done" && <Result quiz={quiz} />}
    </AppPage>
  );
}

function Result({ quiz }: { quiz: Quiz }) {
  const percent = quiz.percent ?? 0;
  const right = quiz.marks.filter((mark) => mark.kind === "choice" && mark.mark === 1).length;
  return (
    <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,4fr)_minmax(0,9fr)]">
      <div className="flex flex-col px-[clamp(20px,2.8vw,40px)] py-9 max-lg:border-b max-lg:border-line lg:border-r lg:border-line">
        <PanelTitle>Your result</PanelTitle>
        <p className="pt-6 text-[96px] leading-[0.8] font-semibold tracking-[-0.055em]">
          {percent}
          <span className="text-4xl tracking-normal">%</span>
        </p>
        <p className="mt-6">
          It gives {Math.round((SOURCE_POINTS.quiz * percent) / 100)} of {SOURCE_POINTS.quiz} quiz points for {quiz.skill}. You had {right} of the
          multiple choice questions right.
        </p>
        <div className="mt-auto flex flex-col gap-3 pt-6">
          <Link href="/profile" className={primaryButton}>
            See my scores
          </Link>
          <Link href={`/roadmaps?skill=${encodeURIComponent(quiz.skill)}`} className={secondaryButton}>
            What to learn next
          </Link>
        </div>
      </div>
      <ol>
        {quiz.questions.map((question, index) => {
          const mark = quiz.marks[index]!;
          const good = mark.mark === 1;
          return (
            <li key={index} className="grid gap-x-6 gap-y-1 border-line px-[clamp(20px,2.8vw,40px)] py-4 not-first:border-t sm:grid-cols-[minmax(0,1fr)_auto]">
              <span className="min-w-0 font-medium text-pretty [overflow-wrap:anywhere]">
                {index + 1}. {question.text}
              </span>
              <span className={`inline-flex items-center gap-2 self-start text-base font-semibold ${good ? "text-green" : "text-amber"}`}>
                {good ? <TickIcon /> : <AlertIcon />}
                {mark.note}
              </span>
              {mark.missed.length > 0 && (
                <span className="text-base text-mute sm:col-span-2">A full answer also says: {mark.missed.join(". ")}.</span>
              )}
            </li>
          );
        })}
      </ol>
    </Panel>
  );
}
