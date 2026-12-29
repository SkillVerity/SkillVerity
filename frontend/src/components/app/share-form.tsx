"use client";

import { useState, useTransition } from "react";
import { ScoreSheet } from "@/components/app/score-sheet";
import { Switch } from "@/components/app/decision-forms";
import { ErrorText, inputClass, Panel, PanelTitle, primaryButton, secondaryButton, smallChoice } from "@/components/app/ui";
import type { ShareChoice, Sheet } from "@/lib/api";
import { sharePage, stopSharing } from "@/lib/learning-actions";
import { longDate } from "@/lib/sources";

type Props = { sheet: Sheet; token: string | null; expiresAt: string | null; chosen: ShareChoice | null; siteUrl: string };

const DAYS: { value: ShareChoice["days"]; label: string }[] = [
  { value: 7, label: "7 days" },
  { value: 30, label: "30 days" },
  { value: null, label: "Until I stop it" },
];

const names = (skills: Sheet["skills"]) => {
  const [first, ...rest] = skills;
  if (!first) return "None right now";
  return rest.length ? `${first.skill} and ${rest.length} more` : `${first.skill}, ${first.total} out of 100`;
};

/** The same choice the API makes, so the page beside it shows what others will see. */
function only(sheet: Sheet, choice: ShareChoice): Sheet {
  return {
    ...sheet,
    city: choice.show_city ? sheet.city : null,
    skills: sheet.skills.filter((item) => (item.proven || choice.show_unproven) && (item.in_goal || choice.show_other_skills)),
    links: choice.show_links ? sheet.links : [],
  };
}

export function ShareForm({ sheet, token, expiresAt, chosen, siteUrl }: Props) {
  const [choice, setChoice] = useState<ShareChoice>(
    chosen ?? { show_city: true, show_unproven: true, show_other_skills: false, show_links: true, days: 30 },
  );
  const [message, setMessage] = useState<string>();
  const [error, setError] = useState<string>();
  const [pending, start] = useTransition();
  const link = token && `${siteUrl}/shared/${token}`;

  function change(part: Partial<ShareChoice>) {
    setChoice((before) => ({ ...before, ...part }));
    setMessage(undefined);
  }

  function copy() {
    start(async () => {
      const { share, error } = await sharePage(choice);
      setError(error);
      if (!share?.token) return;
      try {
        await navigator.clipboard.writeText(`${siteUrl}/shared/${share.token}`);
        setMessage("Link copied. Anyone who has it can open the page.");
      } catch {
        setMessage("Your link is ready. Copy it from the box above.");
      }
    });
  }

  function stop() {
    start(async () => {
      await stopSharing();
      setMessage("The link does not work any more.");
    });
  }

  const rows: { key: "show_city" | "show_unproven" | "show_other_skills" | "show_links"; label: string; hint: string }[] = [
    { key: "show_city", label: "City", hint: sheet.city ?? "Not given" },
    { key: "show_unproven", label: "Skills that need proof", hint: names(sheet.skills.filter((item) => !item.proven)) },
    { key: "show_other_skills", label: "Skills outside your goal", hint: names(sheet.skills.filter((item) => !item.in_goal)) },
    {
      key: "show_links",
      label: "Links to your work",
      hint: sheet.links.length === 1 ? "1 GitHub repository" : `${sheet.links.length} GitHub repositories`,
    },
  ];

  return (
    <div className="grid items-start gap-x-[clamp(24px,6vw,90px)] gap-y-6 lg:grid-cols-[minmax(0,446px)_minmax(0,760px)]">
      <Panel className="px-[clamp(20px,2.1vw,30px)] py-6 print:hidden">
        <PanelTitle>What to include</PanelTitle>
        <ul className="mt-2">
          {rows.map(({ key, label, hint }, index) => (
            <li key={key} className={`flex items-center justify-between gap-4 py-3 ${index ? "border-t border-line" : ""}`}>
              <span className="min-w-0">
                <span className="block font-semibold">{label}</span>
                <span className="block text-base text-mute">{hint}</span>
              </span>
              <Switch on={choice[key]} label={label} onChange={(on) => change({ [key]: on })} />
            </li>
          ))}
        </ul>
        <h3 className="mt-6 mb-2 text-xl font-semibold tracking-[-0.01em]">The link works for</h3>
        <div role="group" aria-label="The link works for" className="mb-6 flex flex-wrap gap-2">
          {DAYS.map(({ value, label }) => (
            <button key={label} type="button" aria-pressed={choice.days === value} onClick={() => change({ days: value })} className={`${smallChoice} px-4`}>
              {label}
            </button>
          ))}
        </div>
        {link && (
          <div className="mb-4">
            <input readOnly aria-label="Your link" value={link} onFocus={(event) => event.target.select()} className={`${inputClass} text-base`} />
            <p className="mt-2 text-base text-mute">
              {expiresAt ? `It works until ${longDate.format(new Date(expiresAt))}.` : "It works until you stop it."} Copy it again to save your
              changes.
            </p>
          </div>
        )}
        <div className="grid gap-3">
          <button type="button" disabled={pending} onClick={copy} className={primaryButton}>
            {link ? "Save and copy link" : "Copy link"}
          </button>
          <button type="button" onClick={() => window.print()} className={secondaryButton}>
            Save as PDF
          </button>
          {link && (
            <button type="button" disabled={pending} onClick={stop} className="min-h-11 font-semibold underline underline-offset-4">
              Stop sharing
            </button>
          )}
        </div>
        <p role="status" className="mt-3 text-base font-medium empty:hidden">
          {message}
        </p>
        {error && <ErrorText>{error}</ErrorText>}
        <p className="mt-3 text-base text-mute">Your CV file, email and phone number are never part of this page.</p>
      </Panel>
      <ScoreSheet sheet={only(sheet, choice)} />
    </div>
  );
}
