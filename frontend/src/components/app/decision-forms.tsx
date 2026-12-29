"use client";

import Link from "next/link";
import { useActionState, useId, useTransition } from "react";
import { ErrorText, inputClass, primaryButton, secondaryButton, smallButton } from "@/components/app/ui";
import type { Stage } from "@/lib/api";
import { decide, setHideNames } from "@/lib/hiring-actions";

/** One decision without a reason, for lists. The full form is on the candidate's own page. */
export function QuickDecision({ id, name, decision, label, strong = false }: { id: string; name: string; decision: Stage; label: string; strong?: boolean }) {
  const [state, action, pending] = useActionState(decide, {});
  return (
    <form action={action}>
      <input type="hidden" name="application_id" value={id} />
      <button name="decision" value={decision} disabled={pending} aria-label={`${label}: ${name}`} className={strong ? primaryButton : smallButton}>
        {pending ? "Saving" : label}
      </button>
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}

/** The main next step for a candidate, given where they are now. */
export function NextStep({ id, name, stage, compact = false }: { id: string; name: string; stage: Stage; compact?: boolean }) {
  const strong = !compact;
  if (stage === "new") return <QuickDecision id={id} name={name} decision="shortlisted" label="Shortlist" strong={strong} />;
  if (stage === "shortlisted") {
    return (
      <Link href={`/company/interviews?person=${id}`} aria-label={`Invite to interview: ${name}`} className={compact ? smallButton : primaryButton}>
        Invite to interview
      </Link>
    );
  }
  if (stage === "invited") return <QuickDecision id={id} name={name} decision="hired" label="Mark as hired" strong={strong} />;
  if (stage === "not_selected") return <QuickDecision id={id} name={name} decision="shortlisted" label="Shortlist after all" />;
  return null;
}

export function DecisionPanel({ id, stage, askReason }: { id: string; stage: Stage; askReason: boolean }) {
  const field = useId();
  const [state, action, pending] = useActionState(decide, {});
  if (stage === "hired") return null;
  return (
    <form action={action} className="flex flex-col gap-3">
      <input type="hidden" name="application_id" value={id} />
      <label htmlFor={field} className="text-base font-semibold">
        Reason for the record
      </label>
      <textarea id={field} name="reason" rows={3} maxLength={500} placeholder="What did the proof show?" className={`${inputClass} py-3`} />
      <ErrorText>{state.error}</ErrorText>
      <div className="flex flex-wrap gap-3 pt-2">
        {(stage === "new" || stage === "not_selected") && (
          <button name="decision" value="shortlisted" disabled={pending} className={primaryButton}>
            {stage === "new" ? "Shortlist" : "Shortlist after all"}
          </button>
        )}
        {stage === "shortlisted" && (
          <Link href={`/company/interviews?person=${id}`} className={primaryButton}>
            Invite to interview
          </Link>
        )}
        {stage === "invited" && (
          <button name="decision" value="hired" disabled={pending} className={primaryButton}>
            Mark as hired
          </button>
        )}
        {stage !== "not_selected" && (
          <button name="decision" value="not_selected" disabled={pending} className={secondaryButton}>
            Not this time
          </button>
        )}
      </div>
      <p className="text-base text-mute">
        Your name and the time are saved with the decision.{askReason && stage !== "not_selected" && " Not this time needs a reason."}
      </p>
    </form>
  );
}

export function Switch({ on, label, onChange, disabled }: { on: boolean; label: string; onChange: (on: boolean) => void; disabled?: boolean }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={on}
      aria-label={label}
      disabled={disabled}
      onClick={() => onChange(!on)}
      className="flex h-11 w-16 flex-none items-center justify-end rounded-[10px] disabled:opacity-60"
    >
      <span className={`flex h-8 w-14 items-center rounded-full p-1 transition-colors motion-reduce:transition-none ${on ? "justify-end bg-[#343a38]" : "bg-edge"}`}>
        <span className="size-6 rounded-full bg-white" />
      </span>
    </button>
  );
}

export function HideNamesSwitch({ jobId, hidden }: { jobId: string; hidden: boolean }) {
  const [pending, start] = useTransition();
  return (
    <div className="flex items-center gap-1">
      <span>Hide names</span>
      <Switch on={hidden} label="Hide names" disabled={pending} onChange={(hide) => start(() => setHideNames(jobId, hide))} />
    </div>
  );
}
