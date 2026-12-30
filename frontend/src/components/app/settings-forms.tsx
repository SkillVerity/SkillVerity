"use client";

import { useActionState, useId, useState } from "react";
import { choiceClass, ErrorText, inputClass, PanelTitle, primaryButton, smallButton } from "@/components/app/ui";
import type { ActionState } from "@/lib/action-tools";
import type { Student } from "@/lib/api";
import { deleteAccount, saveDetails } from "@/lib/profile-actions";
import { GOALS } from "@/lib/scoring";

/** One row of Settings: what it is about on the left, its controls on the right. */
export function Setting({ title, hint, children }: { title: string; hint: string; children: React.ReactNode }) {
  return (
    <div className="setting grid gap-x-16 gap-y-5 border-line py-9 lg:grid-cols-[minmax(0,4fr)_minmax(0,8fr)] [.setting+&]:border-t">
      <div>
        <PanelTitle>{title}</PanelTitle>
        <p className="mt-1 text-base text-mute">{hint}</p>
      </div>
      <div className="min-w-0">{children}</div>
    </div>
  );
}

const label = "text-base font-semibold";

export function DetailsForm({ name, student }: { name: string; student: Student }) {
  const id = useId();
  const [state, action, pending] = useActionState(saveDetails, {});
  const [goal, setGoal] = useState(student.goal);
  const [visible, setVisible] = useState(student.visible_to_companies);
  // Controlled fields keep what was typed when a mistake is shown.
  const [values, setValues] = useState({
    full_name: name,
    city: student.city ?? "",
    years_experience: String(student.years_experience ?? 0),
    has_degree: student.has_degree === null ? "" : student.has_degree ? "yes" : "no",
  });
  const field = (key: keyof typeof values) => ({
    id: `${id}-${key}`,
    name: key,
    value: values[key],
    onChange: (event: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
      setValues((before) => ({ ...before, [key]: event.target.value })),
    className: inputClass,
  });

  return (
    <form action={action}>
      <Setting title="Profile" hint="Employers see your name, city and goal.">
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="flex flex-col gap-2">
            <label htmlFor={`${id}-full_name`} className={label}>
              Name
            </label>
            <input {...field("full_name")} autoComplete="name" maxLength={120} />
          </div>
          <div className="flex flex-col gap-2">
            <label htmlFor={`${id}-city`} className={label}>
              City
            </label>
            <input {...field("city")} autoComplete="address-level2" maxLength={80} />
          </div>
        </div>
        <p className={`${label} mt-5 mb-2`}>Your goal</p>
        <input type="hidden" name="goal" value={goal ?? ""} />
        <div role="group" aria-label="Your goal" className="grid gap-2 sm:grid-cols-3">
          {GOALS.map((option) => (
            <button key={option} type="button" aria-pressed={goal === option} onClick={() => setGoal(option)} className={choiceClass}>
              {option}
            </button>
          ))}
        </div>
        <p className="mt-2 text-base text-mute">Your overall score is the average of the skills this goal needs.</p>
      </Setting>
      <Setting title="For job matching" hint="Jobs compare these with what they ask for.">
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="flex flex-col gap-2">
            <label htmlFor={`${id}-years_experience`} className={label}>
              Years of work experience
            </label>
            <input {...field("years_experience")} type="number" min={0} max={50} />
          </div>
          <div className="flex flex-col gap-2">
            <label htmlFor={`${id}-has_degree`} className={label}>
              A computing degree, finished or in progress
            </label>
            <select {...field("has_degree")}>
              <option value="">Choose one</option>
              <option value="yes">Yes</option>
              <option value="no">No</option>
            </select>
          </div>
        </div>
      </Setting>
      <Setting title="Who can see your scores" hint="Change this at any time.">
        <input type="hidden" name="visible" value={visible ? "yes" : "no"} />
        <div role="group" aria-label="Who can see your scores" className="grid grid-cols-2 gap-2">
          <button type="button" aria-pressed={visible} onClick={() => setVisible(true)} className={choiceClass}>
            Verified companies
          </button>
          <button type="button" aria-pressed={!visible} onClick={() => setVisible(false)} className={choiceClass}>
            Only me
          </button>
        </div>
        <p className="mt-3 text-base text-mute">
          {visible ? "Companies we have checked can see your scores and proof." : "No company can find you until you change this."}
        </p>
      </Setting>
      <div className="flex flex-wrap items-center justify-end gap-x-6 gap-y-3 border-t border-line py-5">
        <ErrorText>{state.error}</ErrorText>
        <span role="status" className="text-base text-mute">
          {state.done}
        </span>
        <button disabled={pending} className={primaryButton}>
          {pending ? "Saving" : "Save changes"}
        </button>
      </div>
    </form>
  );
}

export function DeleteAccount({ what = "your account, CV and scores" }: { what?: string }) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [state, action, pending] = useActionState<ActionState, FormData>(deleteAccount, {});
  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} className="min-h-13 rounded-[10px] px-4 font-semibold text-red hover:bg-stone">
        Delete account
      </button>
    );
  }
  return (
    <form action={action} className="mt-2 flex w-full flex-col gap-3 rounded-2xl bg-stone p-5">
      <label htmlFor={id}>
        This deletes {what} for good. Type <b className="font-semibold">delete</b> to go on.
      </label>
      <input id={id} name="confirm" autoComplete="off" autoCapitalize="none" className={`${inputClass} max-w-xs`} />
      <ErrorText>{state.error}</ErrorText>
      <div className="flex flex-wrap gap-2">
        <button disabled={pending} className={`${smallButton} text-red`}>
          {pending ? "Deleting" : "Delete my account"}
        </button>
        <button type="button" onClick={() => setOpen(false)} className={smallButton}>
          Keep it
        </button>
      </div>
    </form>
  );
}
