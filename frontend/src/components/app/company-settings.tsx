"use client";

import { useActionState, useId, useState } from "react";
import { Switch } from "@/components/app/decision-forms";
import { Setting } from "@/components/app/settings-forms";
import { ErrorText, inputClass, primaryButton, secondaryButton } from "@/components/app/ui";
import type { Company } from "@/lib/api";
import { addToTeam, joinTeam, saveCompany } from "@/lib/hiring-actions";

const SWITCHES = [
  { name: "hide_names", title: "Hide names on new jobs", hint: "Names, project names and CV lines stay hidden until you invite the person" },
  { name: "ask_reason", title: "Ask for a reason", hint: "When someone is not selected, the team must write why" },
] as const;

export function CompanySettings({ company, canEdit }: { company: Company; canEdit: boolean }) {
  const id = useId();
  const [state, action, pending] = useActionState(saveCompany, {});
  const [about, setAbout] = useState(company.about);
  const [on, setOn] = useState({ hide_names: company.hide_names, ask_reason: company.ask_reason });
  return (
    <form action={action}>
      <Setting title="Company details" hint="Students see these on every job you post.">
        <dl className="mb-5 grid gap-4 sm:grid-cols-2">
          <div>
            <dt className="text-base font-semibold">Company name</dt>
            <dd className="[overflow-wrap:anywhere]">{company.name}</dd>
          </div>
          <div>
            <dt className="text-base font-semibold">Website</dt>
            <dd className="[overflow-wrap:anywhere]">{company.website}</dd>
          </div>
        </dl>
        <label htmlFor={id} className="mb-2 block text-base font-semibold">
          About the company
        </label>
        <textarea
          id={id}
          name="about"
          rows={3}
          maxLength={1000}
          value={about}
          readOnly={!canEdit}
          onChange={(event) => setAbout(event.target.value)}
          className={`${inputClass} py-3`}
        />
      </Setting>
      <Setting title="Fair hiring" hint="These apply to every job.">
        <ul className="divide-y divide-line">
          {SWITCHES.map(({ name, title, hint }) => (
            <li key={name} className="flex items-center justify-between gap-6 py-3 first:pt-0 last:pb-0">
              <span>
                <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{title}</span>
                <span className="block text-base text-mute">{hint}</span>
              </span>
              {on[name] && <input type="hidden" name={name} value="on" />}
              <Switch on={on[name]} label={title} disabled={!canEdit} onChange={(value) => setOn((before) => ({ ...before, [name]: value }))} />
            </li>
          ))}
        </ul>
      </Setting>
      {canEdit && (
        <div className="flex flex-wrap items-center justify-end gap-x-6 gap-y-3 border-t border-line py-5">
          <ErrorText>{state.error}</ErrorText>
          <span role="status" className="text-base text-mute">
            {state.done}
          </span>
          <button disabled={pending} className={primaryButton}>
            {pending ? "Saving" : "Save changes"}
          </button>
        </div>
      )}
    </form>
  );
}

export function TeamForm() {
  const id = useId();
  const [state, action, pending] = useActionState(addToTeam, {});
  return (
    <form action={action} className="mt-4">
      <label htmlFor={id} className="mb-2 block text-base font-semibold">
        Work email
      </label>
      <div className="flex gap-3 max-sm:flex-col">
        <input id={id} name="email" type="email" autoComplete="off" maxLength={254} className={inputClass} />
        <button disabled={pending} className={`${secondaryButton} flex-none`}>
          {pending ? "Adding" : "Add to team"}
        </button>
      </div>
      <ErrorText>{state.error}</ErrorText>
      <p className="mt-2 text-base text-mute">Ask them to create an employer account with this email. They can then join your team.</p>
    </form>
  );
}

export function JoinButton() {
  const [state, action, pending] = useActionState(joinTeam, {});
  return (
    <form action={action}>
      <button disabled={pending} className={primaryButton}>
        {pending ? "Joining" : "Join the team"}
      </button>
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}
