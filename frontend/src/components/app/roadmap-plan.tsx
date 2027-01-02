"use client";

import Link from "next/link";
import { useActionState, useState, useTransition } from "react";
import { AiMark, choiceClass, ErrorText, Panel, PanelTitle, smallButton } from "@/components/app/ui";
import { AlertIcon, TickIcon } from "@/components/icons";
import type { Roadmap } from "@/lib/api";
import { askAdvice, setPace } from "@/lib/learning-actions";

const PAD = "px-[clamp(20px,2.8vw,40px)]";
const HOURS = [1, 2, 3, 4];

/** Why the roadmap looks like this for this student, what to know before it starts, and how long it takes. */
export function RoadmapPlan({ roadmap, ai }: { roadmap: Roadmap; ai: boolean }) {
  const { why, needs } = roadmap;
  return (
    <div className="mb-6 flex flex-col gap-6">
      {(ai || roadmap.advice?.summary) && <Advice roadmap={roadmap} canAsk={ai} />}
      <Panel className={`${PAD} grid gap-x-10 gap-y-7 py-6 lg:grid-cols-3`}>
        <div>
          <PanelTitle>Why it starts there</PanelTitle>
          {why.map((reason) => (
            <p key={reason} className="mt-2 text-pretty">
              {reason}
            </p>
          ))}
        </div>
        <div>
          <PanelTitle>Before you start</PanelTitle>
          {needs.length ? (
            <ul className="mt-2">
              {needs.map(({ skill, level, score, ready }) => (
                <li key={skill} className="flex items-start gap-3 py-1.5">
                  <span className={`mt-1 ${ready ? "text-green" : "text-amber"}`}>{ready ? <TickIcon /> : <AlertIcon />}</span>
                  <span>
                    <b className="font-semibold">{skill}</b>, {level} level. {ready ? `You are ready, with a score of ${score}.` : `Your score is ${score}.`}{" "}
                    {!ready && (
                      <Link href={`/roadmaps?skill=${encodeURIComponent(skill)}`} className="font-semibold underline underline-offset-4">
                        Learn {skill} first
                      </Link>
                    )}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2">You need nothing else. Start with the first topic.</p>
          )}
        </div>
        <Pace key={roadmap.skill} roadmap={roadmap} />
      </Panel>
    </div>
  );
}

const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? "" : "s"}`;

/** Such as "about 3 months". */
function howLong(hours: number, hoursADay: number) {
  const days = Math.ceil(hours / hoursADay);
  if (days < 14) return plural(days, "day");
  if (days < 60) return plural(Math.round(days / 7), "week");
  return plural(Math.round(days / 30), "month");
}

/** The roadmap stays the same. Only the estimate changes. */
function Pace({ roadmap }: { roadmap: Roadmap }) {
  const [hours, setHours] = useState(roadmap.hours_a_day);
  const [, save] = useTransition();
  const topics = roadmap.levels.filter((level) => !level.before_start).flatMap((level) => level.topics);
  const left = topics.filter((topic) => !topic.done).reduce((sum, topic) => sum + topic.hours, 0);

  function choose(value: number) {
    setHours(value);
    save(async () => {
      await setPace(roadmap.skill, value);
    });
  }

  return (
    <div>
      <PanelTitle>How long it takes</PanelTitle>
      <p className="mt-2" aria-live="polite">
        {left ? (
          <>
            With {plural(hours, "hour")} every day, you finish in about <b className="font-semibold">{howLong(left, hours)}</b>.
          </>
        ) : (
          "You finished everything."
        )}
      </p>
      <fieldset className="mt-3.5">
        <legend className="mb-2 text-base text-mute">Hours a day</legend>
        <div className="grid max-w-72 grid-cols-4 gap-2">
          {HOURS.map((value) => (
            <button key={value} type="button" aria-pressed={hours === value} onClick={() => choose(value)} className={choiceClass}>
              {value}
            </button>
          ))}
        </div>
      </fieldset>
      <p className="mt-2.5 text-base text-mute">About {plural(left, "hour")} are left. This is only an estimate.</p>
    </div>
  );
}

function Advice({ roadmap, canAsk }: { roadmap: Roadmap; canAsk: boolean }) {
  const { advice, skill } = roadmap;
  const [state, action, pending] = useActionState(askAdvice, {});
  const writing = pending || advice?.making;
  return (
    <Panel className={`${PAD} py-6`}>
      <div className="flex items-start justify-between gap-4">
        <PanelTitle>Advice for you</PanelTitle>
        <AiMark />
      </div>
      <div aria-live="polite">
        {writing ? (
          <p className="mt-2">AI is looking at your skills and this roadmap. This takes a few seconds.</p>
        ) : advice?.summary ? (
          <div className="mt-2 grid gap-x-10 gap-y-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <div>
              <p className="text-pretty">{advice.summary}</p>
              {advice.project && (
                <p className="mt-4 text-pretty">
                  <b className="font-semibold">A project for you: {advice.project_title}.</b> {advice.project}
                </p>
              )}
            </div>
            {advice.focus.length > 0 && (
              <div>
                <h3 className="font-semibold">Give these the most time</h3>
                <ul className="mt-2 flex flex-col gap-2">
                  {advice.focus.map((item) => (
                    <li key={item.step} className="text-pretty">
                      <b className="font-semibold">{item.title}.</b> {item.why}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <p className="mt-2">{advice?.problem || "AI can look at your skills, goal and jobs, and say what matters most for you in this roadmap."}</p>
        )}
      </div>
      {canAsk && !writing && (
        <form action={action} className="mt-4 flex flex-wrap items-center gap-3">
          <input type="hidden" name="skill" value={skill} />
          <button className={smallButton}>{advice ? "Ask again" : "Get advice"}</button>
          <ErrorText>{state.error}</ErrorText>
        </form>
      )}
    </Panel>
  );
}
