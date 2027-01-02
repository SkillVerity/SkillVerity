"use client";

import { useActionState, useId, useState } from "react";
import { choiceClass, ErrorText, inputClass, Panel, primaryButton } from "@/components/app/ui";
import type { RoadLevel } from "@/lib/api";
import { openRoadmap } from "@/lib/learning-actions";

type Props = { wanted: string[]; fromJobs: boolean; others: string[]; picked?: string; level?: RoadLevel; /** Who gets the text when AI is used. */ ai: string };

const HEADING = "mb-2.5 text-xl leading-[1.3] font-semibold tracking-[-0.01em]";

const STARTS: { value: RoadLevel | ""; name: string }[] = [
  { value: "", name: "The level of my score" },
  { value: "basic", name: "Basic" },
  { value: "medium", name: "Medium" },
  { value: "advanced", name: "Advanced" },
];

/** Choose a skill and where to start. For a skill without a roadmap, AI makes one. */
export function RoadmapMaker({ wanted, fromJobs, others, picked, level, ai }: Props) {
  const id = useId();
  const skills = [...wanted, ...others].sort((a, b) => a.localeCompare(b));
  const [state, action, pending] = useActionState(openRoadmap, {});
  const [mine, setMine] = useState(picked ? !wanted.includes(picked) : !wanted.length);
  const [skill, setSkill] = useState(picked ?? wanted[0] ?? "");
  const [start, setStart] = useState<RoadLevel | "">(level ?? "");
  // Accept "docker" for "Docker".
  const known = skills.find((item) => item.toLowerCase() === skill.trim().toLowerCase());
  const name = known ?? skill.trim();
  const isNew = Boolean(ai && name && !known);

  function choose(forMyself: boolean) {
    setMine(forMyself);
    setSkill(forMyself ? "" : (wanted[0] ?? ""));
  }

  return (
    <Panel className="px-[clamp(20px,2.8vw,40px)] py-6">
      <form
        action={action}
        className="grid gap-x-7 gap-y-5 min-[1100px]:grid-cols-[auto_minmax(0,1fr)] min-[1100px]:items-start"
      >
        <input type="hidden" name="skill" value={name} />
        <input type="hidden" name="for" value={mine ? "myself" : "job"} />
        <input type="hidden" name="new" value={isNew ? "yes" : ""} />
        <input type="hidden" name="level" value={start} />
        <fieldset>
          <legend className={HEADING}>Make a roadmap</legend>
          <div className="grid grid-cols-2 gap-2">
            {[false, true].map((value) => (
              <button key={String(value)} type="button" aria-pressed={mine === value} onClick={() => choose(value)} className={choiceClass}>
                {value ? "For myself" : "For a job"}
              </button>
            ))}
          </div>
        </fieldset>
        {mine ? (
          <div>
            <label htmlFor={id} className={`${HEADING} block`}>
              Any skill you want to learn
            </label>
            <input
              id={id}
              list={`${id}-skills`}
              value={skill}
              onChange={(event) => setSkill(event.target.value)}
              placeholder="For example, Docker"
              autoComplete="off"
              maxLength={40}
              className={inputClass}
            />
            <datalist id={`${id}-skills`}>
              {skills.map((item) => (
                <option key={item} value={item} />
              ))}
            </datalist>
          </div>
        ) : (
          <fieldset>
            <legend className={HEADING}>{fromJobs ? "Skills your jobs ask for" : "Skills your goal needs"}</legend>
            {wanted.length ? (
              <div className="flex flex-wrap gap-2">
                {wanted.map((item) => (
                  <button key={item} type="button" aria-pressed={skill === item} onClick={() => setSkill(item)} className={`${choiceClass} px-4`}>
                    {item}
                  </button>
                ))}
              </div>
            ) : (
              <p className="flex min-h-13 items-center text-base text-mute">Nothing is missing right now. Choose “For myself” to learn more.</p>
            )}
          </fieldset>
        )}
        <div className="flex flex-wrap items-end justify-between gap-5 min-[1100px]:col-span-full">
        <fieldset>
          <legend className={HEADING}>Start at</legend>
          <div className="flex flex-wrap gap-2">
            {STARTS.map(({ value, name: label }) => (
              <button key={label} type="button" aria-pressed={start === value} onClick={() => setStart(value)} className={`${choiceClass} px-4`}>
                {label}
              </button>
            ))}
          </div>
        </fieldset>
        <button disabled={pending} className={primaryButton}>
          {pending ? "Opening" : isNew ? "Create roadmap with AI" : "Open roadmap"}
        </button>
        </div>
        {ai && (
          <p className="text-base text-pretty text-mute min-[1100px]:col-span-full">
            {isNew && `We have no roadmap for “${name}” yet. AI writes one in a few seconds, and then looks for the links. `}
            AI also writes advice for you. For that, {ai} gets your scores, skills, goal and the titles of your matched jobs, but not your name, CV or code.
          </p>
        )}
        {state.error && (
          <div className="min-[1100px]:col-span-full">
            <ErrorText>{state.error}</ErrorText>
          </div>
        )}
      </form>
    </Panel>
  );
}
