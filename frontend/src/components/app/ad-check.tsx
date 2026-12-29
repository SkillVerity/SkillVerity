"use client";

import { useActionState, useId } from "react";
import { MatchSkills, MatchSum } from "@/components/app/match";
import { ErrorText, inputClass, Panel, primaryButton } from "@/components/app/ui";
import { checkAd } from "@/lib/profile-actions";
import type { Match } from "@/lib/api";

type State = { error?: string; match?: Match; ad?: string };

async function checkAndKeep(_: State, form: FormData): Promise<State> {
  return { ...(await checkAd({}, form)), ad: String(form.get("ad") ?? "") };
}

export function AdCheck() {
  const id = useId();
  const [state, action, pending] = useActionState(checkAndKeep, {});
  return (
    <div className="flex flex-col gap-6">
      <Panel className="px-5 py-6 sm:px-8">
        <form action={action} className="flex flex-col items-start gap-4">
          <label htmlFor={id} className="text-base font-semibold">
            Job ad
          </label>
          <textarea id={id} name="ad" rows={10} maxLength={20000} defaultValue={state.ad} className={`${inputClass} -mt-2 py-3`} />
          <ErrorText>{state.error}</ErrorText>
          <button disabled={pending} className={primaryButton}>
            {pending ? "Checking" : "Check this ad"}
          </button>
        </form>
      </Panel>
      {state.match && (
        <div className="flex flex-col gap-6" role="status">
          <MatchSkills match={state.match} />
          <Panel className="px-5 py-6 sm:px-8">
            <MatchSum match={state.match} />
          </Panel>
        </div>
      )}
    </div>
  );
}
