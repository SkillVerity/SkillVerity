"use client";

import { useActionState, useId, useState } from "react";
import { choiceClass, ErrorText, inputClass, Panel, primaryButton } from "@/components/app/ui";
import { openRoadmap } from "@/lib/learning-actions";

type Props = { wanted: string[]; fromJobs: boolean; others: string[]; picked?: string; hours: number };

const HEADING = "mb-2.5 text-xl leading-[1.3] font-semibold tracking-[-0.01em]";

/** Choose a skill and the hours a week, then open its roadmap. */
export function RoadmapMaker({ wanted, fromJobs, others, picked, hours }: Props) {
  const id = useId();
  const skills = [...wanted, ...others].sort((a, b) => a.localeCompare(b));
  const [state, action, pending] = useActionState(openRoadmap, {});
  const [mine, setMine] = useState(picked ? !wanted.includes(picked) : !wanted.length);
  const [skill, setSkill] = useState(picked ?? wanted[0] ?? "");
  const [pace, setPace] = useState(hours);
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
        className="grid gap-x-7 gap-y-5 min-[1100px]:grid-cols-[auto_minmax(0,1fr)_auto_auto] min-[1100px]:items-start"
      >
        <input type="hidden" name="skill" value={name} />
        <input type="hidden" name="for" value={mine ? "myself" : "job"} />
        <input type="hidden" name="hours" value={pace} />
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
