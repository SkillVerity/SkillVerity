"use client";

import Link from "next/link";
import { useId, useState, useTransition } from "react";
import { Setting } from "@/components/app/settings-forms";
import { choiceClass, ErrorText, inputClass, Panel, primaryButton, secondaryButton, smallButton } from "@/components/app/ui";
import type { CvDraft, WorkEntry } from "@/lib/api";
import { readCvWithAi, saveCvDetails, type Details } from "@/lib/profile-actions";
import { GOALS } from "@/lib/scoring";

const EMPTY_WORK: WorkEntry = { title: "", company: "", period: "", summary: "" };
const MAX_WORK = 8;

type Props = {
  start: Details;
  skills: string[];
  /** The service that would receive the CV text, or null when AI is not set up or there is no CV. */
  aiService: string | null;
  filled: boolean;
};

export function DetailsForm({ start, skills, aiService, filled }: Props) {
  const id = useId();
  const [details, setDetails] = useState(start);
  const [error, setError] = useState<string>();
  const [aiState, setAiState] = useState<{ done?: boolean; error?: string }>({});
  const [reading, startReading] = useTransition();
  const [saving, startSaving] = useTransition();

  /** Changes some of the boxes and leaves the others as they are. */
  function set(change: Partial<Details>) {
    setDetails((before) => ({ ...before, ...change }));
  }

  function setWork(index: number, change: Partial<WorkEntry>) {
    const experience = [...details.experience];
    experience[index] = { ...experience[index]!, ...change };
    set({ experience });
  }

  function fill(draft: CvDraft) {
    // An empty answer never wipes something that is already there.
    set({
      full_name: draft.full_name || details.full_name,
      contact_email: draft.contact_email || details.contact_email,
      phone: draft.phone || details.phone,
      city: draft.city || details.city,
      goal: draft.goal ?? details.goal,
      has_degree: draft.has_degree ?? details.has_degree,
      education: draft.education || details.education,
      years_experience: draft.years_experience === null ? details.years_experience : String(draft.years_experience),
      about: draft.about || details.about,
      experience: draft.experience.length ? draft.experience : details.experience,
    });
  }

  const field = (key: "full_name" | "contact_email" | "phone" | "city" | "education" | "years_experience", label: string, props: React.ComponentProps<"input"> = {}) => (
    <div className="flex min-w-0 flex-col gap-2">
      <label htmlFor={`${id}-${key}`} className="text-base font-semibold">
        {label}
      </label>
      <input {...props} id={`${id}-${key}`} value={details[key]} onChange={(event) => set({ [key]: event.target.value })} className={inputClass} />
    </div>
  );

  return (
    <form
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        startSaving(async () => setError((await saveCvDetails(details))?.error));
      }}
    >
      <Panel className="px-[clamp(20px,2.8vw,40px)]">
        {aiService && (
          <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4 border-b border-line py-6">
            <div className="flex-[1_1_360px]">
              <p className="font-semibold">{aiState.done ? "AI filled in the form. Please check every line." : "Let AI fill in the rest"}</p>
              <p className="text-base text-mute">
                This sends the text of your CV to {aiService}, an AI service outside SkillVerity. It cannot change your scores.
              </p>
              <ErrorText>{aiState.error}</ErrorText>
            </div>
            <button
              type="button"
              disabled={reading}
              className={secondaryButton}
              onClick={() =>
                startReading(async () => {
                  const result = await readCvWithAi();
                  if (result.draft) fill(result.draft);
                  setAiState({ done: Boolean(result.draft), error: result.error });
                })
              }
            >
              {reading ? "Reading your CV" : aiState.done ? "Read it again" : `Send my CV to ${aiService}`}
            </button>
          </div>
        )}
        <Setting title="About you" hint={filled ? "Read from your CV. Change anything that is wrong." : "Employers see this when you apply."}>
          <div className="grid gap-4 sm:grid-cols-2">
            {field("full_name", "Name", { autoComplete: "name", maxLength: 120 })}
            {field("city", "City", { autoComplete: "address-level2", maxLength: 80 })}
            {field("contact_email", "Contact email", { type: "email", autoComplete: "email", maxLength: 254 })}
            {field("phone", "Phone", { type: "tel", autoComplete: "tel", maxLength: 25 })}
          </div>
          <p className="mt-2 text-base text-mute">A company sees your contact details only after it invites you to an interview.</p>
          <label htmlFor={`${id}-about`} className="mt-5 mb-2 block text-base font-semibold">
            About
          </label>
          <textarea
            id={`${id}-about`}
            rows={4}
            maxLength={600}
            value={details.about}
            onChange={(event) => set({ about: event.target.value })}
            className={`${inputClass} py-3`}
          />
        </Setting>
        <Setting title="Your goal" hint="Your overall score is the average of the skills it needs.">
          <div role="group" aria-label="Your goal" className="grid gap-2 sm:grid-cols-3">
            {GOALS.map((goal) => (
              <button key={goal} type="button" aria-pressed={details.goal === goal} onClick={() => set({ goal })} className={choiceClass}>
                {goal}
              </button>
            ))}
          </div>
          {skills.length > 0 && (
            <>
              <p className="mt-5 text-base font-semibold">Skills named in your CV</p>
              <p className="mt-1">{skills.join(", ")}</p>
              <p className="mt-1 text-base text-mute">You check these again before they are scored.</p>
            </>
          )}
        </Setting>
        <Setting title="Education" hint="Finished, or still in progress.">
          <div className="grid gap-4 sm:grid-cols-2">
            {field("education", "Degree, university and year", { maxLength: 200 })}
            <div className="flex flex-col gap-2">
              <label htmlFor={`${id}-degree`} className="text-base font-semibold">
                Is it a computing degree?
              </label>
              <select
                id={`${id}-degree`}
                value={details.has_degree === null ? "" : details.has_degree ? "yes" : "no"}
                onChange={(event) => set({ has_degree: event.target.value === "" ? null : event.target.value === "yes" })}
                className={inputClass}
              >
                <option value="">Choose one</option>
                <option value="yes">Yes</option>
                <option value="no">No</option>
              </select>
            </div>
          </div>
        </Setting>
        <Setting title="Experience" hint="Paid work and internships. Leave it empty if you have none yet.">
          <div className="max-w-60">{field("years_experience", "Years of work experience", { type: "number", min: 0, max: 50 })}</div>
          {details.experience.map((work, index) => (
            <fieldset key={index} className="mt-5 border-t border-line pt-4">
              <legend className="sr-only">Job {index + 1}</legend>
              <div className="grid gap-4 sm:grid-cols-3">
                {(["title", "company", "period"] as const).map((key) => (
                  <div key={key} className="flex min-w-0 flex-col gap-2">
                    <label htmlFor={`${id}-${key}-${index}`} className="text-base font-semibold">
                      {{ title: "Job title", company: "Company", period: "When" }[key]}
                    </label>
                    <input
                      id={`${id}-${key}-${index}`}
                      value={work[key]}
                      maxLength={key === "period" ? 60 : 120}
                      onChange={(event) => setWork(index, { [key]: event.target.value })}
                      className={inputClass}
                    />
                  </div>
                ))}
              </div>
              <label htmlFor={`${id}-summary-${index}`} className="mt-4 mb-2 block text-base font-semibold">
                What you did
              </label>
              <input
                id={`${id}-summary-${index}`}
                value={work.summary}
                maxLength={300}
                onChange={(event) => setWork(index, { summary: event.target.value })}
                className={inputClass}
              />
              <button
                type="button"
                aria-label={`Remove job ${index + 1}`}
                onClick={() => set({ experience: details.experience.filter((_, at) => at !== index) })}
                className="mt-1 min-h-11 text-base font-semibold underline underline-offset-4"
              >
                Remove this job
              </button>
            </fieldset>
          ))}
          {details.experience.length < MAX_WORK && (
            <button type="button" onClick={() => set({ experience: [...details.experience, EMPTY_WORK] })} className={`${smallButton} mt-4`}>
              Add a job
            </button>
          )}
        </Setting>
        <div className="flex flex-wrap items-center justify-end gap-x-6 gap-y-3 border-t border-line py-5">
          <ErrorText>{error}</ErrorText>
          <Link href="/home" className="font-semibold underline underline-offset-4">
            Not now
          </Link>
          <button disabled={saving} className={primaryButton}>
            {saving ? "Saving" : "Save and continue"}
          </button>
        </div>
      </Panel>
    </form>
  );
}
