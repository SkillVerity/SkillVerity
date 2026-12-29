"use client";

import Link from "next/link";
import { useState } from "react";
import { NextStep } from "@/components/app/decision-forms";
import { ScoreBar, ScoreNumber } from "@/components/app/score-bar";
import { smallChoice, Panel, primaryButton, secondaryButton, smallButton } from "@/components/app/ui";
import type { Candidate, Stage } from "@/lib/api";
import { people, provenLine, STAGE_NAMES } from "@/lib/hiring";

const STAGES: Stage[] = ["new", "shortlisted", "invited", "hired", "not_selected"];
const MAX_COMPARE = 3;

export function CandidateList({ candidates, startStage }: { candidates: Candidate[]; startStage: Stage | null }) {
  const [stage, setStage] = useState(startStage);
  const [openId, setOpenId] = useState<string | null>(null);
  const [ticked, setTicked] = useState<string[]>([]);
  const shown = candidates.filter((person) => !stage || person.stage === stage);
  const open = shown.find((person) => person.id === openId) ?? shown[0];
  const tick = (id: string) =>
    setTicked((before) => (before.includes(id) ? before.filter((item) => item !== id) : [...before, id].slice(-MAX_COMPARE)));

  return (
    <Panel className="overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 px-[clamp(20px,2.1vw,30px)] py-3.5">
        <div role="group" aria-label="Stage" className="flex flex-wrap gap-2">
          <button type="button" aria-pressed={!stage} onClick={() => setStage(null)} className={`${smallChoice} px-4`}>
            All {candidates.length}
          </button>
          {STAGES.map((id) => {
            const count = candidates.filter((person) => person.stage === id).length;
            if (!count && stage !== id) return null;
            return (
              <button key={id} type="button" aria-pressed={stage === id} onClick={() => setStage(id)} className={`${smallChoice} px-4`}>
                {STAGE_NAMES[id]} {count}
              </button>
            );
          })}
        </div>
        <div className="flex items-center gap-4">
          <span className="text-base text-mute" role="status">
            {ticked.length ? `${people(ticked.length)} ticked` : "Tick 2 or 3 people to compare"}
          </span>
          {ticked.length > 1 && (
            <Link href={`/company/compare?ids=${ticked.join(",")}`} className={`${primaryButton} min-h-11 px-5 text-base`}>
              Compare
            </Link>
          )}
        </div>
      </div>
      <div className="grid border-t border-line lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <ul className="divide-y divide-line">
          {!shown.length && <li className="px-[clamp(20px,2.1vw,30px)] py-5 text-mute">Nobody is at this stage.</li>}
          {shown.map((person) => (
            <li key={person.id} className={`flex items-center gap-3 pr-5 pl-3.5 ${person === open ? "lg:bg-stone" : ""}`}>
              <label className="flex size-11 flex-none items-center justify-center">
                <input
                  type="checkbox"
                  checked={ticked.includes(person.id)}
                  onChange={() => tick(person.id)}
                  aria-label={`Compare ${person.name}`}
                  className="size-[22px] accent-ink"
                />
              </label>
              <button
                type="button"
                aria-pressed={person === open}
                onClick={() => setOpenId(person.id)}
                className="flex min-h-[78px] min-w-0 flex-1 items-center gap-4 py-3 text-left max-lg:hidden"
              >
                <Row person={person} />
              </button>
              <Link href={`/company/candidates/${person.id}`} className="flex min-h-[78px] min-w-0 flex-1 items-center gap-4 py-3 lg:hidden">
                <Row person={person} />
              </Link>
            </li>
          ))}
        </ul>
        {open && <Details person={open} />}
      </div>
    </Panel>
  );
}

function Row({ person }: { person: Candidate }) {
  return (
    <>
      <b className="w-18 flex-none text-2xl leading-tight font-semibold tracking-[-0.03em]">{person.match.percent}%</b>
      <span className="min-w-0 flex-1 [overflow-wrap:anywhere]">
        <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{person.name}</span>
        <span className="block text-base text-mute">{provenLine(person.match)}</span>
      </span>
      <span className={`text-base ${person.stage === "new" ? "" : "font-semibold"}`}>{STAGE_NAMES[person.stage]}</span>
    </>
  );
}

function Details({ person }: { person: Candidate }) {
  return (
    <div className="flex flex-col border-l border-line max-lg:hidden">
      <div className="flex-1 px-[30px] py-6">
        <div className="flex items-end justify-between gap-6">
          <div className="min-w-0">
            <h2 className="text-[38px] leading-tight font-semibold tracking-[-0.03em] [overflow-wrap:anywhere]">{person.name}</h2>
            <p className="mt-1 text-mute">
              {person.study}. {person.city}
            </p>
          </div>
          <p className="flex items-end gap-2 font-semibold">
            <span className="text-[56px] leading-[0.95] tracking-[-0.045em]">{person.match.percent}%</span>
            match
          </p>
        </div>
        <ul className="mt-6 flex flex-col gap-3">
          {person.match.skills.map(({ skill, required, score, proven }) => (
            <li key={skill} className="grid grid-cols-[minmax(0,3fr)_minmax(0,6fr)_72px] items-center gap-4">
              <span className="leading-tight font-medium">
                {skill}
                <span className="block text-base font-normal text-mute">{required ? "Required" : "Preferred"}</span>
              </span>
              <ScoreBar total={score} proven={proven} />
              <ScoreNumber total={score} proven={proven} />
            </li>
          ))}
        </ul>
        <p className="mt-4 text-base text-mute">The line on each bar marks 50, where a skill is proven.</p>
      </div>
      <div className="flex flex-wrap items-start gap-3 border-t border-line bg-stone px-[30px] py-6">
        <NextStep id={person.id} name={person.name} stage={person.stage} />
        <Link href={`/company/candidates/${person.id}`} className={person.stage === "not_selected" ? smallButton : secondaryButton}>
          See the proof
        </Link>
      </div>
    </div>
  );
}
