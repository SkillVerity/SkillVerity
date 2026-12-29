"use client";

import { useState } from "react";
import { smallChoice, Panel, PanelTitle, smallButton } from "@/components/app/ui";
import type { RecordedDecision } from "@/lib/api";
import { dayOf, DECISION_NAMES, timeOf } from "@/lib/hiring";

const SHOWN = 8;

export function DecisionRecord({ decisions }: { decisions: RecordedDecision[] }) {
  const [by, setBy] = useState<string | null>(null);
  const [all, setAll] = useState(false);
  const deciders = [...new Set(decisions.map((item) => item.by))];
  const chosen = decisions.filter((item) => !by || item.by === by);
  const shown = all ? chosen : chosen.slice(0, SHOWN);
  const hidden = decisions.filter((item) => item.names_hidden).length;
  const cell = "py-3 pr-4 align-top [overflow-wrap:anywhere] max-lg:block max-lg:py-0";

  return (
    <Panel className="px-[clamp(20px,2.1vw,30px)] py-6">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
        <div>
          <PanelTitle>Decision record</PanelTitle>
          <p className="mt-2 text-mute">
            Every decision is kept, and no one can edit it.
            {decisions.length > 0 && ` ${hidden} of ${decisions.length} decisions made with names hidden.`}
          </p>
        </div>
        {deciders.length > 1 && (
          <div role="group" aria-label="Decided by" className="flex flex-wrap gap-2">
            <button type="button" aria-pressed={!by} onClick={() => setBy(null)} className={`${smallChoice} px-4`}>
              Everyone
            </button>
            {deciders.map((name) => (
              <button key={name} type="button" aria-pressed={by === name} onClick={() => setBy(name)} className={`${smallChoice} px-4`}>
                {name}
              </button>
            ))}
          </div>
        )}
      </div>
      {!decisions.length && <p className="mt-5 border-t border-line pt-4 text-mute">No decision has been made yet.</p>}
      {shown.length > 0 && (
        <table className="mt-5 w-full table-fixed border-collapse text-base max-lg:block">
          <thead className="max-lg:hidden">
            <tr className="text-left">
              {["When", "Person", "Decision", "Decided by", "Names", "Reason"].map((name) => (
                <th key={name} scope="col" className={`pb-3 font-semibold ${name === "Reason" ? "w-[28%]" : name === "Names" ? "w-[10%]" : ""}`}>
                  {name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="max-lg:block">
            {shown.map((item, index) => (
              <tr key={index} className="border-t border-line max-lg:block max-lg:py-3">
                <td className={`${cell} max-lg:text-mute`}>
                  {dayOf(item.at)}, {timeOf(item.at)}
                </td>
                <td className={cell}>
                  <b className="font-semibold">{item.name}</b>
                  <span className="block text-mute">{item.job_title}</span>
                </td>
                <td className={cell}>{DECISION_NAMES[item.decision]}</td>
                <td className={cell}>
                  <span className="lg:hidden">By </span>
                  {item.by}
                </td>
                <td className={cell}>
                  <span className="lg:hidden">Names </span>
                  {item.names_hidden ? "Hidden" : "Shown"}
                </td>
                <td className={`${cell} text-mute`}>{item.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {chosen.length > SHOWN && (
        <button type="button" onClick={() => setAll(!all)} className={`${smallButton} mt-4`}>
          {all ? "Show fewer" : `Show ${chosen.length - SHOWN} earlier`}
        </button>
      )}
    </Panel>
  );
}
