"use client";

import { useRouter } from "next/navigation";
import { useActionState, useEffect, useState } from "react";
import { ErrorText, primaryButton, smallButton } from "@/components/app/ui";
import { confirmSkills, startEvaluation } from "@/lib/profile-actions";

export function StartButton({ children, quiet = false }: { children: string; quiet?: boolean }) {
  const [state, action, pending] = useActionState(startEvaluation, {});
  return (
    <form action={action} className="flex flex-col items-start gap-3">
      <button disabled={pending} className={quiet ? smallButton : primaryButton}>
        {pending ? "Starting" : children}
      </button>
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}

/** Looks for the result every few seconds while the work is being read. */
export function WaitForResult() {
  const router = useRouter();
  useEffect(() => {
    const timer = setInterval(() => router.refresh(), 4000);
    return () => clearInterval(timer);
  }, [router]);
  return null;
}

type Found = { skill: string; proof: string };

export function ReviewForm({ id, found, alreadyRemoved }: { id: string; found: Found[]; alreadyRemoved: string[] }) {
  const [removed, setRemoved] = useState(new Set(alreadyRemoved));
  const [state, action, pending] = useActionState(confirmSkills, {});

  function toggle(skill: string) {
    const next = new Set(removed);
    if (!next.delete(skill)) next.add(skill);
    setRemoved(next);
  }

  return (
    <form action={action} className="flex flex-col gap-5">
      <input type="hidden" name="evaluation_id" value={id} />
      {[...removed].map((skill) => (
        <input key={skill} type="hidden" name="removed" value={skill} />
      ))}
      <ul className="border-b border-line">
        {found.map(({ skill, proof }) => {
          const off = removed.has(skill);
          return (
            <li key={skill} className="flex items-center justify-between gap-4 border-t border-line py-3">
              <span className="min-w-0">
                <span className={off ? "text-mute line-through" : "font-semibold"}>{skill}</span>
                <span className="block text-base text-mute [overflow-wrap:anywhere]">{proof}</span>
              </span>
              <button
                type="button"
                className={`${smallButton} min-w-26 flex-none`}
                aria-label={`${off ? "Keep" : "Remove"} ${skill}`}
                onClick={() => toggle(skill)}
              >
                {off ? "Keep" : "Remove"}
              </button>
            </li>
          );
        })}
      </ul>
      <ErrorText>{state.error}</ErrorText>
      <button disabled={pending} className={`${primaryButton} self-start max-sm:w-full`}>
        {pending ? "Scoring" : "Score my skills"}
      </button>
    </form>
  );
}
