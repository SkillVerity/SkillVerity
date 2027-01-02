"use client";

import Link from "next/link";
import { useActionState, useRef, useState } from "react";
import { AiMark, ErrorText, Panel, PanelTitle, primaryButton, secondaryButton, smallButton } from "@/components/app/ui";
import type { LearningLink, Roadmap, RoadLevel, RoadTopic, TopicNote } from "@/lib/api";
import { explainTopic, markStep, openRoadmap, removeRoadmap } from "@/lib/learning-actions";
import { PROVEN_FROM } from "@/lib/scoring";

const PAD = "px-[clamp(20px,2.8vw,40px)]";
const END = "end";

const LEVEL_NAMES: Record<RoadLevel, string> = { basic: "Basic", medium: "Medium", advanced: "Advanced" };
const hoursOf = (hours: number) => `${hours} ${hours === 1 ? "hour" : "hours"}`;

const LOOKS = {
  done: "border-transparent bg-track",
  now: "border-transparent bg-[#343a38] text-white",
  project: "border-orange/40 bg-peach hover:bg-[#ffdcba]",
  later: "border-edge bg-white hover:bg-stone",
};

/** The levels of one roadmap from top to bottom, with the chosen topic explained beside them. */
export function RoadmapMap({ roadmap, checked, ai }: { roadmap: Roadmap; checked: string | null; ai: boolean }) {
  const { skill, levels } = roadmap;
  const todo = levels.filter((level) => !level.before_start).flatMap((level) => level.topics);
  const now = todo.find((topic) => !topic.done);
  const [chosen, setChosen] = useState<string | null>(null);
  const details = useRef<HTMLDivElement>(null);
  // Until something is chosen, follow the topic that comes next.
  const shown = chosen ?? now?.id ?? END;
  const all = levels.flatMap((level) => level.topics);
  const topic = all.find((item) => item.id === shown);

  function show(id: string) {
    setChosen(id);
    // On a phone the explanation is under the map.
    if (window.matchMedia("(max-width: 1023px)").matches) details.current?.scrollIntoView({ block: "start" });
  }

  return (
    <div className="grid overflow-clip rounded-2xl border border-line bg-white lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
      <div className={`${PAD} py-7`}>
        {levels.map((level) => (
          <LevelPart key={level.name} roadmap={roadmap} level={level} now={now} shown={shown} onShow={show} />
        ))}
        <button
          type="button"
          aria-pressed={shown === END}
          onClick={() => show(END)}
          className="mt-8 flex min-h-13 w-full items-center justify-between gap-3 rounded-[10px] border border-transparent bg-forest px-4 py-2.5 text-left text-white outline-offset-2 aria-pressed:outline-2 aria-pressed:outline-ink sm:max-w-[340px]"
        >
          <span className="leading-tight font-semibold">{roadmap.measured ? `Prove ${skill}` : `Show your ${skill}`}</span>
          {roadmap.measured && (
            <span className="flex-none text-base">
              {roadmap.score} of {PROVEN_FROM}
            </span>
          )}
        </button>
      </div>
      <div ref={details} className={`scroll-mt-4 border-line bg-stone ${PAD} py-7 max-lg:border-t lg:border-l`}>
        {/* A new topic starts without the message of the last one. */}
        <div className="lg:sticky lg:top-6">
          {topic ? (
            <TopicDetails key={topic.id} topic={topic} roadmap={roadmap} checked={checked} ai={ai} onDone={() => setChosen(null)} />
          ) : (
            <End roadmap={roadmap} />
          )}
        </div>
      </div>
    </div>
  );
}

type LevelProps = { roadmap: Roadmap; level: Roadmap["levels"][number]; now?: RoadTopic; shown: string; onShow: (id: string) => void };

function LevelPart({ roadmap, level, now, shown, onShow }: LevelProps) {
  const { name, topics, before_start } = level;
  const done = topics.filter((topic) => topic.done).length;
  const hours = topics.reduce((sum, topic) => sum + topic.hours, 0);
  const title = (
    <>
      <span className="text-2xl leading-tight font-semibold tracking-[-0.02em]">{LEVEL_NAMES[name]} level</span>
      <span className="text-base text-mute">{done ? `${done} of ${topics.length} done` : `${topics.length - 1} topics, 1 project, ${hoursOf(hours)}`}</span>
    </>
  );
  const list = (
    <ol aria-label={`${LEVEL_NAMES[name]} level, in order`} className="mt-4">
      {topics.map((topic, index) => (
        <Node
          key={topic.id}
          topic={topic}
          first={!index}
          last={index === topics.length - 1}
          isNow={topic === now}
          pressed={shown === topic.id}
          onClick={() => onShow(topic.id)}
        />
      ))}
    </ol>
  );
  if (!before_start) {
    return (
      <section className="not-first:mt-9">
        <h3 className="flex flex-wrap items-baseline justify-between gap-x-4">{title}</h3>
        {list}
      </section>
    );
  }
  return (
    <details className="group not-first:mt-4 rounded-[10px] border border-line px-4 py-3.5">
      <summary className="flex cursor-pointer list-none flex-wrap items-baseline justify-between gap-x-4 [&::-webkit-details-marker]:hidden">
        {title}
        <span className="w-full text-base">
          You can skip this. <span className="font-semibold underline underline-offset-4 group-open:hidden">Show it</span>
        </span>
      </summary>
      <StartHere roadmap={roadmap} level={name} />
      {list}
    </details>
  );
}

/** Starts the roadmap at another level, for example to learn the basics again. */
function StartHere({ roadmap, level }: { roadmap: Roadmap; level: RoadLevel }) {
  const [state, action, pending] = useActionState(openRoadmap, {});
  return (
    <form action={action} className="mt-4">
      <input type="hidden" name="skill" value={roadmap.skill} />
      <input type="hidden" name="for" value={roadmap.for_myself ? "myself" : "job"} />
      <input type="hidden" name="level" value={level} />
      <button disabled={pending} className={smallButton}>
        Learn the {level} level again
      </button>
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}

type NodeProps = { topic: RoadTopic; first: boolean; last: boolean; isNow: boolean; pressed: boolean; onClick: () => void };

function Node({ topic, first, last, isNow, pressed, onClick }: NodeProps) {
  const look = topic.done ? "done" : isNow ? "now" : topic.is_project ? "project" : "later";
  const line = "mx-auto block w-0.5 flex-1 min-h-2";
  return (
    <li className="grid sm:grid-cols-[minmax(0,340px)_40px_minmax(0,1fr)]">
      <div className="flex flex-col">
        <span className={`${line} ${first ? "" : "bg-[#c4c9c7]"}`} aria-hidden="true" />
        <button
          type="button"
          aria-pressed={pressed}
          onClick={onClick}
          className={`flex min-h-13 w-full items-center justify-between gap-3 rounded-[10px] border px-4 py-2.5 text-left outline-offset-2 aria-pressed:outline-2 aria-pressed:outline-ink ${LOOKS[look]}`}
        >
          <span className="leading-tight font-semibold">
            {topic.is_project && <span className="block text-base font-normal">Project</span>}
            {topic.title}
          </span>
          <span className={`flex-none text-base ${isNow ? "font-semibold" : "text-mute"}`}>{topic.done ? "Done" : isNow ? "Now" : hoursOf(topic.hours)}</span>
        </button>
        <span className={`${line} ${last ? "" : "bg-[#c4c9c7]"}`} aria-hidden="true" />
      </div>
      {!topic.is_project && (
        <>
          <span className="flex items-center max-sm:hidden" aria-hidden="true">
            <span className="h-0.5 w-full bg-[#c4c9c7]" />
          </span>
          <ul className="my-2.5 self-center border-l-2 border-[#c4c9c7] py-0.5 pl-3.5 text-base leading-snug max-sm:hidden">
            {topic.subtopics.map((part) => (
              <li key={part} className="py-0.5">
                {part}
              </li>
            ))}
            {topic.note?.more.map((part) => (
              <li key={part.title} className="flex items-center gap-2 py-0.5">
                {part.title} <AiMark />
              </li>
            ))}
          </ul>
        </>
      )}
    </li>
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

function End({ roadmap: { skill, score, measured } }: { roadmap: Roadmap }) {
  const remove = (
    <form action={removeRoadmap}>
      <input type="hidden" name="skill" value={skill} />
      <button className={secondaryButton}>Remove this roadmap</button>
    </form>
  );
  if (!measured) {
    return (
      <Explain
        over="Where this roadmap ends"
        title={`Show your ${skill}`}
        text={`We have no quiz and no score for ${skill} yet. Put the projects of this roadmap on GitHub and name ${skill} in your CV, so that companies can see it.`}
      >
        <div className="mt-5">{remove}</div>
      </Explain>
    );
  }
  return (
    <Explain
      over="Where this roadmap ends"
      title={`${skill}, proven`}
      text={`A skill is proven from ${PROVEN_FROM} points. Yours is at ${score}. Finishing topics does not change your score. A quiz and the projects you put on GitHub do.`}
    >
      <div className="mt-5 flex flex-wrap gap-3">
        <Link href={`/quizzes?skill=${encodeURIComponent(skill)}`} className={primaryButton}>
          Take the quiz
        </Link>
        <Link href={`/interviews?skill=${encodeURIComponent(skill)}`} className={secondaryButton}>
          Practise interview questions
        </Link>
        <Link href="/profile" className={secondaryButton}>
          Check my work again
        </Link>
        {remove}
      </div>
    </Explain>
  );
}

const KINDS: { kind: LearningLink["kind"]; name: string }[] = [
  { kind: "doc", name: "Documentation" },
  { kind: "read", name: "Articles and lessons" },
  { kind: "watch", name: "Videos" },
  { kind: "do", name: "Practice" },
];

type DetailsProps = { topic: RoadTopic; roadmap: Roadmap; checked: string | null; ai: boolean; onDone: () => void };

function TopicDetails({ topic, roadmap, checked, ai, onDone }: DetailsProps) {
  const { note } = topic;
  const [state, action, pending] = useActionState(async (previous: { error?: string }, form: FormData) => {
    const result = await markStep(previous, form);
    if (!result.error) onDone();
    return result;
  }, {});
  return (
    <Explain over={`${topic.is_project ? "Project" : "Topic"}, about ${hoursOf(topic.hours)}`} title={topic.title} text={`${topic.goal}.`}>
      {topic.why && (
        <p className="mt-3.5 rounded-[10px] bg-[#dfeee6] px-4 py-3 text-pretty">
          <b className="font-semibold">For you:</b> {topic.why}
        </p>
      )}
      {note && (
        <Added title="Why learn this">
          <p className="text-pretty">{note.purpose}</p>
        </Added>
      )}
      <h4 className="mt-5 font-semibold">{topic.is_project ? "It is finished when" : "What to learn, in this order"}</h4>
      <ol className="mt-2 flex flex-col gap-1.5">
        {topic.subtopics.map((part, index) => (
          <li key={part} className="flex gap-3">
            <span className="w-5 flex-none text-mute">{index + 1}</span>
            {part}
          </li>
        ))}
      </ol>
      {note && <Explanation note={note} />}
      {!note && !topic.is_project && ai && <AskExplanation step={topic.id} />}
      {topic.is_project && (
        <p className="mt-4 text-base text-pretty text-mute">
          Put it on GitHub with a readme that says how to start it. Then check your work again on your profile, because this is what adds points.
        </p>
      )}
      {roadmap.links_coming && !topic.is_project && (
        <p className="mt-5 text-pretty" role="status">
          AI is looking for good pages and videos now. They appear here in a few minutes, and you can start to read already.
        </p>
      )}
      {KINDS.map(({ kind, name }) => {
        const links = topic.links.filter((link) => link.kind === kind);
        return (
          links.length > 0 && (
            <section key={kind} className="mt-5">
              <h4 className="mb-2 font-semibold">{name}</h4>
              <LinkList links={links} />
            </section>
          )
        );
      })}
      <form action={action} className="mt-6 flex flex-wrap items-center gap-3">
        <input type="hidden" name="step" value={topic.id} />
        <input type="hidden" name="done" value={topic.done ? "no" : "yes"} />
        <button disabled={pending} className={topic.done ? secondaryButton : primaryButton}>
          {topic.done ? "Mark as not done" : "Mark as done"}
        </button>
        <ErrorText>{state.error}</ErrorText>
      </form>
      {topic.links.length > 0 && (
        <p className="mt-4 text-base text-pretty text-mute">
          All of these are free to learn from. A video can show an older version, so trust the documentation when they differ.
          {topic.links.some((link) => link.views !== null) && " Views and likes come from YouTube."}
          {checked && ` We check every link once a week. Last check: ${checked}.`}
        </p>
      )}
    </Explain>
  );
}

/** A part that AI added, with its sign in the corner. */
function Added({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="mt-5 rounded-[10px] border border-line bg-white px-4 py-3.5">
      <div className="mb-1.5 flex items-start justify-between gap-3">
        <h4 className="font-semibold">{title}</h4>
        <AiMark />
      </div>
      {children}
    </section>
  );
}

/** Each subtopic in a few words, with an example. They open one by one, so the list stays short. */
function Explanation({ note }: { note: TopicNote }) {
  return (
    <Added title="Explained, with examples">
      {[...note.parts, ...note.more].map((part, index) => (
        <details key={part.title} className="group border-t border-line py-2.5 first-of-type:border-t-0">
          <summary className="flex cursor-pointer list-none items-baseline justify-between gap-3 font-medium [&::-webkit-details-marker]:hidden">
            {part.title}
            <span className="flex-none text-base font-normal text-mute">
              {index >= note.parts.length && "Extra. "}
              <span className="underline underline-offset-4 group-open:hidden">Show</span>
              <span className="hidden underline underline-offset-4 group-open:inline">Hide</span>
            </span>
          </summary>
          <p className="mt-1.5 text-pretty">{part.text}</p>
          {part.example && <pre className="mt-2 rounded-lg bg-stone px-3 py-2 font-mono text-base leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere]">{part.example}</pre>}
        </details>
      ))}
      {note.mistake && (
        <p className="border-t border-line pt-2.5 text-pretty">
          <b className="font-semibold">A common mistake:</b> {note.mistake}
        </p>
      )}
    </Added>
  );
}

function AskExplanation({ step }: { step: string }) {
  const [state, action, pending] = useActionState(explainTopic, {});
  return (
    <form action={action} className="mt-4 flex flex-wrap items-center gap-3">
      <input type="hidden" name="step" value={step} />
      <button disabled={pending} className={`${smallButton} gap-2`}>
        {pending ? "AI is writing" : "Explain with examples"} <AiMark />
      </button>
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}

const short = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });

/** Paid courses for the whole skill. We show no price or rating, because they change all the time. */
export function PaidCourses({ skill, links }: { skill: string; links: LearningLink[] }) {
  return (
    <Panel className={`mt-6 ${PAD} py-6`}>
      <div className="flex items-start justify-between gap-4">
        <PanelTitle>Paid courses for {skill}</PanelTitle>
        <AiMark />
      </div>
      <p className="mt-2 mb-4 text-pretty text-mute">
        You do not need these: everything above is free. Look at the price, the reviews and the date on the course page before you buy.
      </p>
      <LinkList links={links} paid />
    </Panel>
  );
}

function LinkList({ links, paid = false }: { links: LearningLink[]; paid?: boolean }) {
  return (
    <ul className="overflow-hidden rounded-[10px] border border-line bg-white">
      {links.map((link) => (
        <li key={link.url} className="not-first:border-t not-first:border-line">
          <a href={link.url} target="_blank" rel="noopener" className="block px-4 py-2.5 -outline-offset-4 [overflow-wrap:anywhere] hover:bg-[#fafafb]">
            <span className="flex items-start justify-between gap-3">
              <span className="leading-snug font-semibold">{link.title}</span>
              {link.by_ai && !paid && <AiMark />}
            </span>
            <span className="block text-base text-mute">
              {paid && "Paid, on "}
              {link.source}
              {link.views !== null && `, ${short.format(link.views)} views`}
              {link.likes !== null && `, ${short.format(link.likes)} likes`}
            </span>
          </a>
        </li>
      ))}
    </ul>
  );
}
