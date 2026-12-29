"use client";

import { useId, useState, useTransition } from "react";
import { choiceClass, ErrorText, inputClass, Panel, PanelTitle, primaryButton, secondaryButton } from "@/components/app/ui";
import { findAdSkills, postJob } from "@/lib/profile-actions";
import rules from "@/lib/scoring-rules.json";

type Choice = "required" | "preferred" | "out";
const CHOICES: { id: Choice; label: string }[] = [
  { id: "required", label: "Required" },
  { id: "preferred", label: "Preferred" },
  { id: "out", label: "Leave out" },
];

const { required, preferred, experience, education, location } = rules.match;

export function JobForm({ city }: { city: string }) {
  const id = useId();
  const [ad, setAd] = useState("");
  const [years, setYears] = useState("0");
  const [degree, setDegree] = useState(false);
  const [skills, setSkills] = useState<{ name: string; choice: Choice }[] | null>(null);
  const [error, setError] = useState<string>();
  const [pending, start] = useTransition();

  function find() {
    start(async () => {
      const found = await findAdSkills(ad);
      setError(found ? undefined : "Paste your job ad first.");
      if (!found) return;
      const before = new Map(skills?.map((skill) => [skill.name, skill.choice]));
      setSkills([
        ...found.required.map((name) => ({ name, choice: before.get(name) ?? ("required" as const) })),
        ...found.preferred.map((name) => ({ name, choice: before.get(name) ?? ("preferred" as const) })),
      ]);
      if (found.min_years !== null) setYears(String(found.min_years));
      if (found.needs_degree) setDegree(true);
    });
  }

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    for (const { name, choice } of skills ?? []) if (choice !== "out") form.append(choice, name);
    start(async () => setError((await postJob({}, form))?.error));
  }

  const label = "text-base font-semibold";
  return (
    <form onSubmit={submit} noValidate>
      <Panel className="grid overflow-hidden lg:grid-cols-2">
        <div className="flex flex-col gap-5 px-5 py-6 sm:px-8">
          <div className="grid gap-5 sm:grid-cols-2">
            <div className="flex flex-col gap-2">
              <label htmlFor={`${id}-title`} className={label}>
                Job title
              </label>
              <input id={`${id}-title`} name="title" maxLength={160} className={inputClass} />
            </div>
            <div className="flex flex-col gap-2">
              <label htmlFor={`${id}-city`} className={label}>
                City
              </label>
              <input id={`${id}-city`} name="city" defaultValue={city} maxLength={80} className={inputClass} />
            </div>
          </div>
          <label className="flex items-center gap-3 text-base">
            <input type="checkbox" name="remote" className="size-5 accent-forest" />
            People can work from home
          </label>
          <div className="flex flex-col gap-2">
            <label htmlFor={`${id}-ad`} className={label}>
              Job ad
            </label>
            <textarea
              id={`${id}-ad`}
              name="description"
              rows={12}
              maxLength={20000}
              value={ad}
              onChange={(event) => setAd(event.target.value)}
              className={`${inputClass} py-3`}
            />
          </div>
          <button type="button" onClick={find} disabled={pending} className={`${secondaryButton} self-start`}>
            {skills ? "Find skills again" : "Find skills"}
          </button>
          <div className="flex flex-col gap-2">
            <label htmlFor={`${id}-apply`} className={label}>
              Where to apply
            </label>
            <input id={`${id}-apply`} name="apply_url" maxLength={500} aria-describedby={`${id}-apply-hint`} className={inputClass} />
            <p id={`${id}-apply-hint`} className="text-base text-mute">
              A link, or an email address. Students will see it.
            </p>
          </div>
        </div>
        <div className="flex flex-col border-line max-lg:border-t lg:border-l">
          <div className="flex flex-wrap items-baseline justify-between gap-x-4 px-5 py-5 sm:px-8">
            <PanelTitle>Skills we found</PanelTitle>
            {skills && skills.length > 0 && <span className="text-base text-mute">Check each one</span>}
          </div>
          {!skills?.length && (
            <p className="border-t border-line px-5 py-5 text-mute sm:px-8">
              {skills ? "We found no skills we know. Name them in the ad, then look again." : "Paste your ad and choose Find skills."}
            </p>
          )}
          {skills?.map(({ name, choice }) => (
            <div key={name} className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-5 py-3 sm:px-8">
              <span className="font-semibold">{name}</span>
              <span role="group" aria-label={name} className="flex flex-wrap gap-2">
                {CHOICES.map((option) => (
                  <button
                    key={option.id}
                    type="button"
                    aria-pressed={choice === option.id}
                    onClick={() => setSkills(skills.map((skill) => (skill.name === name ? { name, choice: option.id } : skill)))}
                    className={`${choiceClass} min-h-11`}
                  >
                    {option.label}
                  </button>
                ))}
              </span>
            </div>
          ))}
          <div className="mt-auto flex flex-col gap-5 border-t border-line bg-stone px-5 py-6 sm:px-8">
            <div className="flex flex-wrap items-end gap-x-8 gap-y-4">
              <div className="flex flex-col gap-2">
                <label htmlFor={`${id}-years`} className={label}>
                  Years of experience
                </label>
                <input
                  id={`${id}-years`}
                  name="min_years"
                  type="number"
                  min={0}
                  max={20}
                  value={years}
                  onChange={(event) => setYears(event.target.value)}
                  className={`${inputClass} max-w-40`}
                />
              </div>
              <label className="flex min-h-13 items-center gap-3 text-base">
                <input
                  type="checkbox"
                  name="needs_degree"
                  checked={degree}
                  onChange={(event) => setDegree(event.target.checked)}
                  className="size-5 accent-forest"
                />
                A degree is needed
              </label>
            </div>
            <p className="text-base text-mute">
              A match counts required skills {required}, preferred skills {preferred}, experience {experience}, education {education} and
              location {location}. The same rule is used for everyone.
            </p>
            <ErrorText>{error}</ErrorText>
            <button disabled={pending} className={`${primaryButton} self-start max-sm:w-full`}>
              {pending ? "One moment" : "Publish job"}
            </button>
            <p className="text-base text-mute">Your job stays open for 30 days. You can close it at any time.</p>
          </div>
        </div>
      </Panel>
    </form>
  );
}
