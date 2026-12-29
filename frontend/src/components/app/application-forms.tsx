"use client";

import { useActionState, useState } from "react";
import { ErrorText, primaryButton, secondaryButton, smallButton } from "@/components/app/ui";
import { answerInterview, applyForJob, withdraw } from "@/lib/hiring-actions";

export function ApplyForm({ jobId, company }: { jobId: string; company: string }) {
  const [state, action, pending] = useActionState(applyForJob, {});
  return (
    <form action={action} className="flex flex-col items-start gap-3">
      <input type="hidden" name="job_id" value={jobId} />
      <button disabled={pending} className={primaryButton}>
        {pending ? "Applying" : "Apply with my scores"}
      </button>
      <ErrorText>{state.error}</ErrorText>
      <p className="text-base text-mute">
        {company} will see your details, scores and the proof behind them. It sees your email and phone only after inviting you, and it cannot open your CV
        file.
      </p>
    </form>
  );
}

export function AnswerForm({ interviewId, accepted }: { interviewId: string; accepted: boolean }) {
  const [state, action, pending] = useActionState(answerInterview, {});
  return (
    <form action={action}>
      <input type="hidden" name="interview_id" value={interviewId} />
      <div className="flex flex-wrap gap-3">
        {!accepted && (
          <button name="answer" value="accepted" disabled={pending} className={primaryButton}>
            Accept this time
          </button>
        )}
        <button name="answer" value="another_time" disabled={pending} className={secondaryButton}>
          Ask for another time
        </button>
        <button name="answer" value="declined" disabled={pending} className={secondaryButton}>
          Decline
        </button>
      </div>
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}

export function WithdrawForm({ applicationId, title }: { applicationId: string; title: string }) {
  const [sure, setSure] = useState(false);
  const [state, action, pending] = useActionState(withdraw, {});
  if (!sure) {
    return (
      <button type="button" onClick={() => setSure(true)} aria-label={`Withdraw from ${title}`} className="min-h-11 justify-self-start text-base font-semibold underline underline-offset-4">
        Withdraw
      </button>
    );
  }
  return (
    <form action={action} className="flex flex-wrap items-center gap-2">
      <input type="hidden" name="application_id" value={applicationId} />
      <span className="mr-2">Withdraw your application?</span>
      <button disabled={pending} className={smallButton}>
        Yes, withdraw
      </button>
      <button type="button" onClick={() => setSure(false)} className={smallButton}>
        No
      </button>
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}
