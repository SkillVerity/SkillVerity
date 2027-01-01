"use client";

import Link from "next/link";
import { useActionState, useRef, useState } from "react";
import { ErrorText, primaryButton, secondaryButton } from "@/components/app/ui";
import type { LearningLink, Roadmap, RoadmapStep } from "@/lib/api";
import { markStep, removeRoadmap } from "@/lib/learning-actions";
import { PROVEN_FROM } from "@/lib/scoring";

type Known = { skill: string; total: number; proof: string };
type Props = { roadmap: Roadmap; known: Known[]; checked: string | null };

/** What the panel on the right explains: a step, a skill that is proven already, or the end. */
type Shown = { step: string } | { known: string } | "end";

const hoursOf = (hours: number) => `${hours} ${hours === 1 ? "hour" : "hours"}`;

/** The height of one line beside a step. */
const PART = 27;

const LOOKS = {
  known: "border-line bg-white hover:bg-stone",
  done: "border-transparent bg-track",
  now: "border-transparent bg-[#343a38] text-white",
  later: "border-edge bg-white hover:bg-stone",
  end: "border-orange/30 bg-peach",
};

/** The steps of one roadmap from top to bottom, with the chosen one explained beside them. */
export function RoadmapMap({ roadmap, known, checked }: Props) {
  const { skill, steps, score } = roadmap;
  const now = steps.find((step) => !step.done);
  const [chosen, setChosen] = useState<Shown | null>(null);
  const details = useRef<HTMLDivElement>(null);
  // Until something is chosen, follow the step that comes next.
  const shown: Shown = chosen ?? (now ? { step: now.id } : "end");

  function show(next: Shown) {
    setChosen(next);
    // On a phone the explanation is under the map.
    if (window.matchMedia("(max-width: 1023px)").matches) details.current?.scrollIntoView({ block: "start" });
  }

  const isShown = (key: string) =>
    shown !== "end" && ("step" in shown ? shown.step === key : shown.known === key);
  const heading = (step: RoadmapStep, index: number) => {
    if (steps[index - 1]?.stage === step.stage) return undefined;
    if (step.stage === "first") return "Learn this first";
    if (step.stage === "prove") return "Then prove it";
    return index || known.length ? `Then learn ${skill}` : `Learn ${skill}`;
  };
  const index = shown !== "end" && "step" in shown ? steps.findIndex((step) => step.id === shown.step) : -1;

  return (
    <div className="grid overflow-clip rounded-2xl border border-line bg-white lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
      <ol aria-label="Steps in order" className="px-[clamp(20px,2.8vw,40px)] py-7">
        {known.map((item, place) => (
          <Node
            key={item.skill}
            stage={place ? undefined : "You know this already"}
            first={!place}
            title={item.skill}
            note={<span className="font-semibold text-green">{item.total}, proven</span>}
            look="known"
            behind
            parts={item.proof ? item.proof.split(", ") : []}
            pressed={isShown(item.skill)}
            onClick={() => show({ known: item.skill })}
          />
        ))}
        {steps.map((step, place) => (
          <Node
            key={step.id}
            stage={heading(step, place)}
            first={!place && !known.length}
            title={step.title}
            note={step.done ? "Done" : step === now ? <b className="font-semibold text-white">Now</b> : hoursOf(step.hours)}
            look={step.done ? "done" : step === now ? "now" : "later"}
            behind={step.done || step === now}
            parts={step.links.map((link) => link.title)}
            pressed={isShown(step.id)}
            onClick={() => show({ step: step.id })}
          />
        ))}
        <Node
          title={skill}
          note={<span className="font-semibold text-amber">{`${score} now, proven from ${PROVEN_FROM}`}</span>}
          look="end"
          behind={!now}
          parts={[]}
          pressed={shown === "end"}
          onClick={() => show("end")}
        />
      </ol>
      <div ref={details} className="border-line bg-stone px-[clamp(20px,2.8vw,40px)] py-7 max-lg:border-t lg:border-l">
        <div className="lg:sticky lg:top-6">
          {shown === "end" ? (
            <End skill={skill} score={score} />
          ) : "known" in shown ? (
            <Explain
              over="You know this already"
              title={shown.known}
              text={`Your score is ${known.find((item) => item.skill === shown.known)?.total}. It is proven, so this roadmap skips it.`}
            >
              <Link href="/profile" className={`${secondaryButton} mt-5`}>
                See your points
              </Link>
            </Explain>
          ) : (
            <Step
              // A new step starts without the message of the last one.
              key={shown.step}
              step={steps[index]!}
              place={index + 1}
              of={steps.length}
              skill={skill}
              checked={checked}
              onDone={() => setChosen(null)}
            />
          )}
        </div>
      </div>
    </div>
  );
}

type NodeProps = {
  /** The heading above it, when a new part starts here. */
  stage?: string;
  first?: boolean;
  title: string;
  note: React.ReactNode;
  look: keyof typeof LOOKS;
  /** The student is already past the line that leads here. */
  behind: boolean;
  parts: string[];
  pressed: boolean;
  onClick: () => void;
};

function Node({ stage, first, title, note, look, behind, parts, pressed, onClick }: NodeProps) {
  const line = `mx-auto block w-0.5 ${behind ? "bg-[#343a38]" : "bg-[#c4c9c7]"}`;
  return (
    <li className="grid items-end sm:grid-cols-[minmax(0,340px)_48px_minmax(0,1fr)]">
      <div>
        {!first && <span className={`${line} h-3.5`} aria-hidden="true" />}
        {stage && (
          <>
            <b className="block py-1 text-center text-xl leading-snug font-semibold tracking-[-0.01em]">{stage}</b>
            <span className={`${line} h-3.5`} aria-hidden="true" />
          </>
        )}
        <button
          type="button"
          aria-pressed={pressed}
          onClick={onClick}
          className={`flex min-h-13 w-full items-center justify-between gap-3 rounded-[10px] border px-4 py-2.5 text-left outline-offset-2 aria-pressed:outline-2 aria-pressed:outline-ink ${LOOKS[look]}`}
        >
          <span className="leading-tight font-semibold">{title}</span>
          <span className={`flex-none text-base ${look === "now" ? "" : "text-mute"}`}>{note}</span>
        </button>
      </div>
      {parts.length > 0 && (
        <>
          <span className="flex h-13 items-center self-end max-sm:hidden" aria-hidden="true">
            <span className="h-0.5 flex-1 bg-[#c4c9c7]" />
            {parts.length > 1 && <span className="w-0.5 bg-[#c4c9c7]" style={{ height: PART * (parts.length - 1) + 2 }} />}
          </span>
          <span className="flex h-13 flex-col justify-center self-end max-sm:hidden">
            {parts.map((part) => (
              <span key={part} className="flex flex-none items-center gap-2.5 text-base leading-tight" style={{ height: PART }}>
                <span className={`h-0.5 flex-none bg-[#c4c9c7] ${parts.length > 1 ? "w-3" : "w-0"}`} aria-hidden="true" />
                <span className="truncate">{part}</span>
              </span>
            ))}
          </span>
        </>
      )}
    </li>
  );
}

const KINDS: Record<LearningLink["kind"], string> = { read: "Read", practise: "Practise", watch: "Watch" };

function LinkList({ links }: { links: LearningLink[] }) {
  return (
    <ul className="overflow-hidden rounded-[10px] border border-line bg-white">
      {links.map((link) => (
        <li key={link.url} className="not-first:border-t not-first:border-line">
          <a
            href={link.url}
            target="_blank"
            rel="noopener"
            className="flex min-h-17 items-center justify-between gap-4 px-4 py-2.5 -outline-offset-4 hover:bg-[#fafafb]"
          >
            <span className="min-w-0">
              <span className="block leading-snug font-semibold">{link.title}</span>
              <span className="block text-base text-mute">{link.source}</span>
            </span>
            <span className="text-base font-semibold">{KINDS[link.kind]}</span>
          </a>
        </li>
      ))}
    </ul>
  );
}

/** Whole courses for the skill, for someone who likes to learn in another way. */
export function MorePlaces({ skill, courses }: { skill: string; courses: LearningLink[] }) {
  // Its terms allow only a link to the homepage, and nothing copied from it.
  const map: LearningLink = { title: "Bigger maps for many jobs", source: "roadmap.sh", url: "https://roadmap.sh", kind: "read" };
  return (
    <section className="mt-6 rounded-2xl border border-line bg-white px-[clamp(20px,2.8vw,40px)] py-7">
      <h3 className="text-2xl leading-tight font-semibold tracking-[-0.02em]">More places to learn {skill}</h3>
      <p className="mt-1 mb-5 text-mute">
        Free courses, if you would rather follow one teacher from start to end. A video can show an older version. When something looks different, the
        official guides above are right.
      </p>
      <LinkList links={[...courses, map]} />
    </section>
  );
}

function Explain({ over, title, text, children }: { over: string; title: string; text: string; children?: React.ReactNode }) {
  return (
    <>
      <p className="text-mute">{over}</p>
      <h3 className="mt-1 text-[28px] leading-[1.15] font-semibold tracking-[-0.028em] text-balance">{title}</h3>
      <p className="mt-2.5 text-pretty">{text}</p>
      {children}
    </>
  );
}

function End({ skill, score }: { skill: string; score: number }) {
  return (
    <Explain
      over="Where this roadmap ends"
      title={`${skill}, proven`}
      text={`A skill is proven from ${PROVEN_FROM} points. Yours is at ${score}. Finishing the steps does not change your score. A quiz and the project you put on GitHub do.`}
    >
      <div className="mt-5 flex flex-wrap gap-3">
        <Link href={`/quizzes?skill=${encodeURIComponent(skill)}`} className={primaryButton}>
          Take the quiz
        </Link>
        <Link href="/profile" className={secondaryButton}>
          Check my work again
        </Link>
        <form action={removeRoadmap}>
          <input type="hidden" name="skill" value={skill} />
          <button className={secondaryButton}>Remove this roadmap</button>
        </form>
      </div>
    </Explain>
  );
}

type StepProps = { step: RoadmapStep; place: number; of: number; skill: string; checked: string | null; onDone: () => void };

function Step({ step, place, of, skill, checked, onDone }: StepProps) {
  const [state, action, pending] = useActionState(async (previous: { error?: string }, form: FormData) => {
    const result = await markStep(previous, form);
    if (!result.error) onDone();
    return result;
  }, {});
  const over = `${step.stage === "first" ? "Learn this first, step" : "Step"} ${place} of ${of}, about ${hoursOf(step.hours)}`;
  return (
    <Explain over={over} title={step.title} text={`${step.goal}.`}>
      {step.why && (
        <p className="mt-3.5 border-t border-line pt-3.5 text-pretty">
          <b className="font-semibold">Why first?</b> {step.why}
        </p>
      )}
      {step.links.length > 0 && (
        <div className="mt-4">
          <LinkList links={step.links} />
        </div>
      )}
      {step.more.length > 0 && (
        <>
          <h4 className="mt-5 mb-2 font-semibold">Easier lessons and practice</h4>
          <LinkList links={step.more} />
        </>
      )}
      {step.id.endsWith("/practice") && (
        <Link href={`/interviews?skill=${encodeURIComponent(skill)}`} className={`${secondaryButton} mt-5`}>
          Practise {skill} questions
        </Link>
      )}
      <form action={action} className="mt-5 flex flex-wrap items-center gap-3">
        <input type="hidden" name="step" value={step.id} />
        <input type="hidden" name="done" value={step.done ? "no" : "yes"} />
        <button disabled={pending} className={step.done ? secondaryButton : primaryButton}>
          {step.done ? "Mark as not done" : `Mark step ${place} as done`}
        </button>
        <ErrorText>{state.error}</ErrorText>
      </form>
      {step.id.endsWith("/project") ? (
        <p className="mt-4 text-base text-pretty text-mute">
          This is the step that adds points for {skill}. When it is online, check your work again on your profile.
        </p>
      ) : (
        step.links.length > 0 && (
          <p className="mt-4 text-base text-pretty text-mute">
            All of these are free to learn from.{checked && ` We check every link once a week. Last check: ${checked}.`}
          </p>
        )
      )}
    </Explain>
  );
}
