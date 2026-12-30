"use client";

import { useState } from "react";
import { choiceClass, Panel, smallButton } from "@/components/app/ui";
import type { Opportunity } from "@/lib/api";
import { shortDate, sourceName } from "@/lib/sources";

const KINDS = {
  hackathon: ["Hackathon", "Hackathons"],
  competition: ["Competition", "Competitions"],
  internship: ["Internship", "Internships"],
  scholarship: ["Scholarship", "Scholarships"],
  programme: ["Programme", "Programmes"],
  workshop: ["Workshop", "Workshops"],
  event: ["Event", "Events"],
} as const;

type Kind = keyof typeof KINDS;

export function OpportunityList({ items, now }: { items: Opportunity[]; now: string }) {
  const [kind, setKind] = useState<Kind | null>(null);
  const present = (Object.keys(KINDS) as Kind[]).filter((id) => items.some((item) => item.kind === id));
  const shown = items.filter((item) => !kind || item.kind === kind);

  return (
    <div className="flex flex-col gap-6">
      {present.length > 1 && (
        <div role="group" aria-label="Kind of opportunity" className="flex flex-wrap gap-2">
          <button type="button" aria-pressed={!kind} onClick={() => setKind(null)} className={`${choiceClass} px-4`}>
            All {items.length}
          </button>
          {present.map((id) => (
            <button key={id} type="button" aria-pressed={kind === id} onClick={() => setKind(id)} className={`${choiceClass} px-4`}>
              {KINDS[id][1]} {items.filter((item) => item.kind === id).length}
            </button>
          ))}
        </div>
      )}
      <Panel className="overflow-hidden">
        <ul className="divide-y divide-line">
          {shown.map((item) => (
            <li
              key={item.id}
              className="grid gap-x-6 gap-y-3 px-5 py-5 sm:px-8 md:grid-cols-[150px_minmax(0,1fr)_auto] md:items-center"
            >
              <p>
                {item.closes_at ? (
                  <>
                    <span className="block text-2xl leading-tight font-semibold tracking-[-0.02em]">
                      {shortDate.format(new Date(item.closes_at))}
                    </span>
                    <span className="text-base text-mute">{item.starts_at === item.closes_at ? "Starts" : "Closes"}</span>
                  </>
                ) : (
                  <span className="text-base text-mute">Date on its page</span>
                )}
              </p>
              <div className="min-w-0 [overflow-wrap:anywhere]">
                <h2 className="text-xl leading-snug font-semibold tracking-[-0.01em]">{item.title}</h2>
                <p className="text-base text-mute">
                  {KINDS[item.kind][0]} by {item.organiser}, {item.place}
                </p>
                {item.starts_at && item.starts_at !== item.closes_at && new Date(item.starts_at) > new Date(now) && (
                  <p className="mt-1 text-base font-semibold">Opens on {shortDate.format(new Date(item.starts_at))}</p>
                )}
                {item.summary && <p className="mt-1 text-base">{item.summary}</p>}
                {item.source !== "admin" && <p className="mt-1 text-base text-mute">Source: {sourceName(item.source)}</p>}
              </div>
              <a href={item.url} target="_blank" rel="noopener" aria-label={`Open ${item.title}`} className={`${smallButton} justify-self-start`}>
                Open its page
              </a>
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  );
}
