"use client";

import { useActionState, useId, useState } from "react";
import { choiceClass, ErrorText, inputClass, Panel, primaryButton } from "@/components/app/ui";
import type { RoadLevel } from "@/lib/api";
import { openRoadmap } from "@/lib/learning-actions";

type Props = { wanted: string[]; fromJobs: boolean; others: string[]; picked?: string; hours: number; level?: RoadLevel };

const HEADING = "mb-2.5 text-xl leading-[1.3] font-semibold tracking-[-0.01em]";

const STARTS: { value: RoadLevel | ""; name: string }[] = [
  { value: "", name: "The level of my score" },
  { value: "basic", name: "Basic" },
  { value: "medium", name: "Medium" },
  { value: "advanced", name: "Advanced" },
];

/** Choose a skill and the hours a week, then open its roadmap. */
export function RoadmapMaker({ wanted, fromJobs, others, picked, hours, level }: Props) {
  const id = useId();
  const skills = [...wanted, ...others].sort((a, b) => a.localeCompare(b));
  const [state, action, pending] = useActionState(openRoadmap, {});
  const [mine, setMine] = useState(picked ? !wanted.includes(picked) : !wanted.length);
  const [skill, setSkill] = useState(picked ?? wanted[0] ?? "");
  const [pace, setPace] = useState(hours);
  const [start, setStart] = useState<RoadLevel | "">(level ?? "");
  // Accept "docker" for "Docker".
  const name = skills.find((item) => item.toLowerCase() === skill.trim().toLowerCase()) ?? skill;

  function choose(forMyself: boolean) {
    setMine(forMyself);
    setSkill(forMyself ? "" : (wanted[0] ?? ""));
  }

  return (
    <Panel className="px-[clamp(20px,2.8vw,40px)] py-6">
      <form
        action={action}
        className="grid gap-x-7 gap-y-5 min-[1100px]:grid-cols-[auto_minmax(0,1fr)_auto] min-[1100px]:items-start"
      >
        <input type="hidden" name="skill" value={name} />
        <input type="hidden" name="for" value={mine ? "myself" : "job"} />
        <input type="hidden" name="hours" value={pace} />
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
        <fieldset>
          <legend className={HEADING}>Hours a week</legend>
          <div className="grid grid-cols-3 gap-2">
            {[3, 6, 10].map((value) => (
              <button key={value} type="button" aria-pressed={pace === value} onClick={() => setPace(value)} className={`${choiceClass} min-w-17`}>
                {value}
              </button>
            ))}
          </div>
        </fieldset>
        <fieldset className="min-[1100px]:col-span-2">
          <legend className={HEADING}>Start at</legend>
          <div className="flex flex-wrap gap-2">
            {STARTS.map(({ value, name: label }) => (
              <button key={label} type="button" aria-pressed={start === value} onClick={() => setStart(value)} className={`${choiceClass} px-4`}>
                {label}
              </button>
            ))}
          </div>
        </fieldset>
        <button disabled={pending} className={`${primaryButton} min-[1100px]:mt-9`}>
          {pending ? "Opening" : "Open roadmap"}
        </button>
        {state.error && (
          <div className="min-[1100px]:col-span-full">
            <ErrorText>{state.error}</ErrorText>
          </div>
        )}
      </form>
    </Panel>
  );
}
