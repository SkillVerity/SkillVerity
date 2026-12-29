"use client";

import { useActionState } from "react";
import { ErrorText, smallButton } from "@/components/app/ui";
import { inviteToApply } from "@/lib/hiring-actions";

export function InviteButton({ jobId, personId, name }: { jobId: string; personId: string; name: string }) {
  const [state, action, pending] = useActionState(inviteToApply, {});
  return (
    <form action={action}>
      <input type="hidden" name="job_id" value={jobId} />
      <input type="hidden" name="person_id" value={personId} />
      <button disabled={pending} aria-label={`Invite ${name} to apply`} className={smallButton}>
        {pending ? "Inviting" : "Invite to apply"}
      </button>
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}
