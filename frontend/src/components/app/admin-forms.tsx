"use client";

import { useActionState, useId } from "react";
import { ErrorText, inputClass, smallButton } from "@/components/app/ui";
import { addOpportunity } from "@/lib/profile-actions";

const KINDS = ["hackathon", "competition", "internship", "scholarship", "programme", "workshop", "event"];

type State = { error?: string; done?: string; values?: Record<string, string> };

async function addAndKeep(_: State, form: FormData): Promise<State> {
  const result = await addOpportunity({}, form);
  const values = Object.fromEntries([...form].map(([name, value]) => [name, String(value)]));
  return result.error ? { ...result, values } : result;
}

export function OpportunityForm() {
  const id = useId();
  const [state, action, pending] = useActionState(addAndKeep, {});
  const field = (name: string, label: string, type = "text") => (
    <div className="flex flex-col gap-2">
      <label htmlFor={`${id}-${name}`} className="text-base font-semibold">
        {label}
      </label>
      <input id={`${id}-${name}`} name={name} type={type} defaultValue={state.values?.[name]} maxLength={500} className={inputClass} />
    </div>
  );
  return (
    <form action={action} className="flex flex-col gap-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="flex flex-col gap-2">
          <label htmlFor={`${id}-kind`} className="text-base font-semibold">
            Kind
          </label>
          <select id={`${id}-kind`} name="kind" defaultValue={state.values?.kind} className={`${inputClass} capitalize`}>
            {KINDS.map((kind) => (
              <option key={kind} value={kind}>
                {kind}
              </option>
            ))}
          </select>
        </div>
        {field("title", "Name")}
        {field("organiser", "Organiser")}
        {field("place", "Place")}
        {field("url", "Link")}
        {field("closes_on", "Closing date", "date")}
      </div>
      {field("summary", "One line about it, optional")}
      <ErrorText>{state.error}</ErrorText>
      <div className="flex items-center gap-4">
        <button disabled={pending} className={smallButton}>
          {pending ? "Adding" : "Add opportunity"}
        </button>
        <span role="status" className="text-base text-mute">
          {state.done}
        </span>
      </div>
    </form>
  );
}
