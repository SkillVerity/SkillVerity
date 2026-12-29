"use client";

import { useActionState, useId, useRef, useState, useTransition } from "react";
import { ErrorText, inputClass, primaryButton, secondaryButton, smallButton } from "@/components/app/ui";
import { removeCv, saveAbout, saveLeetCode, uploadCv, type ActionState } from "@/lib/profile-actions";

const MAX_CV_BYTES = 5 * 1024 * 1024;

export function CvForm({ filename }: { filename: string | null }) {
  const input = useRef<HTMLInputElement>(null);
  const [state, setState] = useState<ActionState>({});
  const [pending, start] = useTransition();

  function choose(file: File | undefined) {
    if (!file) return;
    if (file.size > MAX_CV_BYTES) {
      setState({ error: "Your CV is over 5 MB. Choose a smaller file." });
      return;
    }
    const form = new FormData();
    form.set("file", file);
    setState({});
    start(async () => setState(await uploadCv({}, form)));
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <p className="min-w-0 [overflow-wrap:anywhere]">
          {filename ?? "PDF or Word, up to 5 MB. Only you can open the file."}
          {filename && <span className="block text-base text-mute">Only you can open the file.</span>}
        </p>
        <div className="flex gap-2">
          <input
            ref={input}
            type="file"
            aria-label="Choose your CV"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            className="sr-only"
            tabIndex={-1}
            onChange={(event) => {
              choose(event.target.files?.[0]);
              event.target.value = "";
            }}
          />
          <button
            type="button"
            disabled={pending}
            className={filename ? smallButton : primaryButton}
            onClick={() => input.current?.click()}
          >
            {pending ? "Saving" : filename ? "Replace" : "Choose a file"}
          </button>
          {filename && (
            <button
              type="button"
              disabled={pending}
              className={smallButton}
              onClick={() => start(async () => setState(await removeCv()))}
            >
              Remove
            </button>
          )}
        </div>
      </div>
      <ErrorText>{state.error}</ErrorText>
    </div>
  );
}

export function LeetCodeForm({ username }: { username: string | null }) {
  const id = useId();
  const [state, action, pending] = useActionState(saveLeetCode, {});
  return (
    <form action={action} className="flex flex-col gap-3">
      <label htmlFor={id} className="-mb-1 text-base font-semibold">
        LeetCode username
      </label>
      <div className="flex gap-4 max-sm:flex-col">
        <input
          key={username}
          id={id}
          name="leetcode_username"
          defaultValue={username ?? ""}
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          maxLength={200}
          aria-invalid={Boolean(state.error)}
          className={inputClass}
        />
        <button disabled={pending} className={`${secondaryButton} sm:min-w-32`}>
          {pending ? "Saving" : "Save"}
        </button>
      </div>
      {username && <p className="text-base text-mute">Not verified yet, because you typed it yourself.</p>}
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}

type AboutProps = { city: string | null; hasDegree: boolean | null; years: number | null };

export function AboutForm({ city, hasDegree, years }: AboutProps) {
  const id = useId();
  const [state, action, pending] = useActionState(saveAbout, {});
  return (
    <form action={action} className="flex flex-col gap-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="flex flex-col gap-2">
          <label htmlFor={`${id}-city`} className="text-base font-semibold">
            Your city
          </label>
          <input
            key={city}
            id={`${id}-city`}
            name="city"
            defaultValue={city ?? ""}
            autoComplete="address-level2"
            maxLength={80}
            className={inputClass}
          />
        </div>
        <div className="flex flex-col gap-2">
          <label htmlFor={`${id}-years`} className="text-base font-semibold">
            Years of work experience
          </label>
          <input
            key={years}
            id={`${id}-years`}
            name="years_experience"
            type="number"
            min={0}
            max={50}
            defaultValue={years ?? 0}
            className={inputClass}
          />
        </div>
      </div>
      <div className="flex flex-col gap-2">
        <label htmlFor={`${id}-degree`} className="text-base font-semibold">
          A computing degree, finished or in progress
        </label>
        <select
          key={String(hasDegree)}
          id={`${id}-degree`}
          name="has_degree"
          defaultValue={hasDegree === null ? "" : hasDegree ? "yes" : "no"}
          className={inputClass}
        >
          <option value="">Choose one</option>
          <option value="yes">Yes</option>
          <option value="no">No</option>
        </select>
      </div>
      <ErrorText>{state.error}</ErrorText>
      <div className="flex items-center gap-4">
        <button disabled={pending} className={smallButton}>
          {pending ? "Saving" : "Save details"}
        </button>
        <span role="status" className="text-base text-mute">
          {state.done}
        </span>
      </div>
    </form>
  );
}
