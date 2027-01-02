"use client";

import { useActionState, useId, useState, useTransition } from "react";
import { Switch } from "@/components/app/decision-forms";
import { choiceClass, ErrorText, inputClass, Panel, PanelTitle, primaryButton, smallButton } from "@/components/app/ui";
import type { ActionState } from "@/lib/action-tools";
import {
  addAdmin,
  addSkillName,
  pauseAccount,
  readSourceNow,
  removeAiRoadmap,
  removeOpportunity,
  saveOpportunity,
  saveRoadmap,
  saveRules,
  switchSource,
  writeQuestions,
} from "@/lib/admin-actions";
import type { Opportunity, Rules, Scoring } from "@/lib/api";
import { dayOf } from "@/lib/hiring";
import { longDate } from "@/lib/sources";

const label = "text-base font-semibold";

/** What a form says after it was sent. */
function Answer({ state }: { state: ActionState }) {
  return (
    <>
      <ErrorText>{state.error}</ErrorText>
      <p role="status" className="text-base text-mute empty:hidden">
        {state.done}
      </p>
    </>
  );
}

export function PauseForm({ personId, name, paused }: { personId: string; name: string; paused: boolean }) {
  const id = useId();
  const [state, action, pending] = useActionState(pauseAccount, {});
  return (
    <form action={action} aria-label={`Account of ${name}`} className="flex flex-col items-start gap-3">
      <input type="hidden" name="person_id" value={personId} />
      <input type="hidden" name="paused" value={paused ? "no" : "yes"} />
      {paused ? (
        <p>This account is paused. Opening it brings everything back.</p>
      ) : (
        <>
          <p>Pausing closes every page for this person and hides the profile from companies. Nothing is deleted.</p>
          <label htmlFor={id} className={label}>
            Reason
          </label>
          <input id={id} name="reason" maxLength={300} className={`${inputClass} -mt-1`} />
        </>
      )}
      <button disabled={pending} className={smallButton}>
        {paused ? "Open account again" : "Pause account"}
      </button>
      <Answer state={state} />
    </form>
  );
}

export function AddAdminForm() {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [state, action, pending] = useActionState(addAdmin, {});
  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} className={smallButton}>
        Add administrator
      </button>
    );
  }
  return (
    <form action={action} className="flex w-full flex-wrap items-end gap-3">
      <div className="flex min-w-60 flex-1 flex-col gap-2">
        <label htmlFor={id} className={label}>
          Email of their account
        </label>
        <input id={id} name="email" type="email" className={inputClass} />
      </div>
      <button disabled={pending} className={primaryButton}>
        Make administrator
      </button>
      <p className="w-full text-base text-mute">
        Administrators see every company and account, so add only people you trust. Their student or company area closes.
      </p>
      <Answer state={state} />
    </form>
  );
}

export function SourceControls({ source, name, paused }: { source: string; name: string; paused: boolean }) {
  const [pending, start] = useTransition();
  const [state, setState] = useState<ActionState>({});
  return (
    <div className="flex flex-none flex-col items-end">
      <div className="flex items-center gap-2">
        {!paused && (
          <button
            type="button"
            disabled={pending}
            aria-label={`Read ${name} now`}
            onClick={() => start(async () => setState(await readSourceNow(source)))}
            className="min-h-11 text-base font-semibold underline underline-offset-4"
          >
            Read now
          </button>
        )}
        <Switch on={!paused} label={`Use ${name}`} disabled={pending} onChange={(on) => start(async () => setState(await switchSource(source, !on)))} />
      </div>
      <div className="max-w-52 text-right">
        <Answer state={state} />
      </div>
    </div>
  );
}

export function WriteQuestions({ skill }: { skill: string }) {
  const [state, action, pending] = useActionState(writeQuestions, {});
  return (
    <form action={action} className="flex flex-col items-end text-right">
      <input type="hidden" name="skill" value={skill} />
      <button disabled={pending} aria-label={`Write new questions for ${skill}`} className={smallButton}>
        {pending ? "Writing" : "Write more"}
      </button>
      <Answer state={state} />
    </form>
  );
}

/** The text of a roadmap that AI made. It has the same form as our own files. */
export function RoadmapEditor({ id, name, content }: { id: number; name: string; content: string }) {
  const field = useId();
  const [state, action, pending] = useActionState(saveRoadmap, {});
  return (
    <div className="mt-4 flex flex-col gap-4">
      {content && (
        <form action={action} className="flex flex-col gap-3">
          <input type="hidden" name="roadmap_id" value={id} />
          <label htmlFor={field} className={label}>
            The {name} roadmap
          </label>
          <p className="text-base text-mute">
            “## basic” starts a level, “# Title | hours” a topic, “- ” a subtopic and “! Title | hours” a project. “doc”, “read”, “do” and “watch” are links.
          </p>
          <textarea id={field} name="content" defaultValue={content} rows={18} maxLength={40000} spellCheck={false} className={`${inputClass} py-3 font-mono text-base leading-relaxed`} />
          <div>
            <button disabled={pending} className={primaryButton}>
              {pending ? "Saving" : "Save as checked"}
            </button>
          </div>
          <Answer state={state} />
        </form>
      )}
      <form action={removeAiRoadmap}>
        <input type="hidden" name="roadmap_id" value={id} />
        <button className={smallButton} aria-label={`Remove the ${name} roadmap`}>
          Remove for everyone
        </button>
      </form>
    </div>
  );
}

/** Says that a word means the same as a skill we know. */
export function SkillNameForm({ words, skills }: { words: string[]; skills: string[] }) {
  const id = useId();
  const [word, setWord] = useState("");
  const [state, action, pending] = useActionState(addSkillName, {});
  return (
    <form action={action} className="flex flex-col gap-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="flex flex-col gap-2">
          <label htmlFor={`${id}-word`} className={label}>
            Another name
          </label>
          <input id={`${id}-word`} name="alias" list={`${id}-words`} value={word} onChange={(event) => setWord(event.target.value)} maxLength={40} placeholder="For example, Postgres DB" className={inputClass} />
          <datalist id={`${id}-words`}>
            {words.map((item) => (
              <option key={item} value={item} />
            ))}
          </datalist>
        </div>
        <div className="flex flex-col gap-2">
          <label htmlFor={`${id}-skill`} className={label}>
            Means the same as
          </label>
          <select id={`${id}-skill`} name="skill" defaultValue="" className={inputClass}>
            <option value="" disabled>
              Choose a skill
            </option>
            {skills.map((skill) => (
              <option key={skill}>{skill}</option>
            ))}
          </select>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-4">
        <button disabled={pending} className={primaryButton}>
          Add this name
        </button>
        <Answer state={state} />
      </div>
    </form>
  );
}

const KINDS: Opportunity["kind"][] = ["hackathon", "competition", "internship", "scholarship", "programme", "workshop", "event"];

/** The form to add or change an opportunity, with what students will see beside it. */
export function OpportunityForm({ item }: { item?: Opportunity }) {
  const id = useId();
  const [state, action, pending] = useActionState(saveOpportunity, {});
  // Controlled boxes keep what was typed when a mistake is shown.
  const [values, setValues] = useState({
    kind: item?.kind ?? "hackathon",
    title: item?.title ?? "",
    organiser: item?.organiser ?? "",
    place: item?.place ?? "",
    url: item?.url ?? "",
    closes_on: item?.closes_at ? new Date(item.closes_at).toLocaleDateString("en-CA", { timeZone: "Asia/Karachi" }) : "",
    summary: item?.summary ?? "",
  });
  const set = (name: string, value: string) => setValues((before) => ({ ...before, [name]: value }));
  const field = (name: "title" | "organiser" | "place" | "url" | "closes_on" | "summary", text: string, type = "text") => (
    <div className="flex flex-col gap-2">
      <label htmlFor={`${id}-${name}`} className={label}>
        {text}
      </label>
      <input id={`${id}-${name}`} name={name} type={type} value={values[name]} onChange={(event) => set(name, event.target.value)} maxLength={500} className={inputClass} />
    </div>
  );

  return (
    <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
      <form id={id} action={action} className="flex flex-col gap-5 px-[clamp(20px,2.1vw,30px)] py-6">
        <input type="hidden" name="opportunity_id" value={item?.id ?? ""} />
        <input type="hidden" name="kind" value={values.kind} />
        <fieldset>
          <legend className={`${label} mb-2`}>Kind</legend>
          <div className="flex flex-wrap gap-2">
            {KINDS.map((kind) => (
              <button key={kind} type="button" aria-pressed={values.kind === kind} onClick={() => set("kind", kind)} className={`${choiceClass} px-4 capitalize`}>
                {kind}
              </button>
            ))}
          </div>
        </fieldset>
        {field("title", "Name")}
        <div className="grid gap-5 sm:grid-cols-2">
          {field("organiser", "Organiser")}
          {field("place", "Place")}
          {field("url", "Link")}
          {field("closes_on", "Closing date", "date")}
        </div>
        {field("summary", "One line about it, optional")}
        <ErrorText>{state.error}</ErrorText>
      </form>
      <section className="flex flex-col border-line bg-stone px-[clamp(20px,2.1vw,30px)] py-6 max-lg:border-t lg:border-l">
        <p className="text-mute">What students see</p>
        <p className="mt-5 text-mute">
          <span className="inline-block first-letter:uppercase">{values.kind}</span> by {values.organiser || "the organiser"}
        </p>
        <h2 className="text-[34px] leading-tight font-semibold tracking-[-0.035em] [overflow-wrap:anywhere]">{values.title || "Its name"}</h2>
        {values.summary && <p className="mt-2 [overflow-wrap:anywhere]">{values.summary}</p>}
        <dl className="mt-5 grid grid-cols-2 gap-4 border-y border-line py-4">
          <div>
            <dt className="text-base text-mute">Closes</dt>
            <dd className="font-semibold">{values.closes_on ? longDate.format(new Date(values.closes_on)) : "Not set"}</dd>
          </div>
          <div className="min-w-0">
            <dt className="text-base text-mute">Place</dt>
            <dd className="font-semibold [overflow-wrap:anywhere]">{values.place || "Not set"}</dd>
          </div>
        </dl>
        <div className="mt-auto flex flex-wrap items-center gap-3 pt-6">
          <button form={id} disabled={pending} className={primaryButton}>
            {item ? "Save changes" : "Add opportunity"}
          </button>
          {item && (
            <form action={removeOpportunity}>
              <input type="hidden" name="opportunity_id" value={item.id} />
              <button className="min-h-13 px-3 font-semibold text-red hover:underline">Take down</button>
            </form>
          )}
        </div>
      </section>
    </Panel>
  );
}

const MATCH_PARTS: [keyof Rules, string][] = [
  ["required", "Required skills"],
  ["preferred", "Preferred skills"],
  ["experience", "Experience"],
  ["education", "Education"],
  ["location", "Location"],
];
const OLDER_WORK: [keyof Rules, string][] = [
  ["after_month", "Older than 1 month"],
  ["after_half_year", "Older than 6 months"],
  ["after_year", "Older than 1 year"],
];

/** Made-up jobs, to show what a change of the rules does. Each number is the share that is met. */
const EXAMPLES = [
  { name: "All required skills proven, another city", required: 1, preferred: 1, experience: 1, education: 1, location: 0.4 },
  { name: "Half of the required skills proven", required: 0.5, preferred: 1, experience: 1, education: 1, location: 1 },
  { name: "Too little experience, no preferred skill", required: 1, preferred: 0, experience: 0.4, education: 1, location: 1 },
];

/** Change a rule, see what it does, and save it as a new version. */
export function ScoringForm({ current, source_points, proven_from, versions }: Scoring) {
  const id = useId();
  const [rules, setRules] = useState(current);
  const [note, setNote] = useState("");
  const [state, setState] = useState<ActionState>({});
  const [pending, start] = useTransition();

  let total = 0;
  for (const [part] of MATCH_PARTS) total += rules[part];
  const changed = Object.keys(rules).some((key) => rules[key as keyof Rules] !== current[key as keyof Rules]);

  function step(name: keyof Rules, by: number) {
    setState({});
    setRules((before) => ({ ...before, [name]: Math.min(100, Math.max(0, before[name] + by)) }));
  }

  const stepper = ([name, text]: [keyof Rules, string], unit = "") => (
    <li key={name} className="flex items-center justify-between gap-4 border-t border-line px-[clamp(20px,2.1vw,30px)] py-2.5">
      {text}
      <span className="flex items-center gap-2">
        <button type="button" aria-label={`Lower ${text}`} onClick={() => step(name, -5)} className={`${smallButton} w-11 px-0!`}>
          −
        </button>
        <b className="w-16 text-center text-2xl font-semibold" aria-live="polite">
          {rules[name]}
          {unit}
        </b>
        <button type="button" aria-label={`Raise ${text}`} onClick={() => step(name, 5)} className={`${smallButton} w-11 px-0!`}>
          +
        </button>
      </span>
    </li>
  );
  const heading = "flex items-baseline justify-between gap-4 px-[clamp(20px,2.1vw,30px)] pt-6 pb-4";
  const fixed = [
    ["GitHub", "Code in public repositories", source_points.github],
    ["Quiz", "30 minutes for each skill", source_points.quiz],
    ["LeetCode", "Problems solved. Not counted yet", source_points.leetcode],
    ["CV", "What the student wrote, without proof", source_points.cv],
    ["A skill is proven from", "A CV alone can never reach this", proven_from],
  ] as const;

  return (
    <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
      <div>
        <div className={heading}>
          <PanelTitle>Job match</PanelTitle>
          <span className="text-base text-mute">Percent each part gives</span>
        </div>
        <ul>{MATCH_PARTS.map((part) => stepper(part))}</ul>
        <p className={`flex justify-between border-y border-line bg-stone px-[clamp(20px,2.1vw,30px)] py-3 font-semibold ${total === 100 ? "" : "text-red"}`}>
          Total <span>{total === 100 ? total : `${total}, must be 100`}</span>
        </p>
        <div className={heading}>
          <PanelTitle>Older work counts less</PanelTitle>
          <span className="text-base text-mute">Share of its points</span>
        </div>
        <ul>{OLDER_WORK.map((part) => stepper(part, "%"))}</ul>
        <div className={`${heading} border-t border-line`}>
          <PanelTitle>Skill score</PanelTitle>
          <span className="text-base text-mute">Fixed</span>
        </div>
        <ul>
          {fixed.map(([name, about, value]) => (
            <li key={name} className="flex items-center justify-between gap-4 border-t border-line px-[clamp(20px,2.1vw,30px)] py-3">
              <span>
                <span className="block">{name}</span>
                <span className="block text-base text-mute">{about}</span>
              </span>
              <b className="text-2xl font-semibold">{value}</b>
            </li>
          ))}
        </ul>
        <p className="border-t border-line bg-stone px-[clamp(20px,2.1vw,30px)] py-4 text-base text-mute">
          These five numbers are part of many texts on the website, so they can only be changed in the code.
        </p>
      </div>
      <div className="border-line bg-stone max-lg:border-t lg:border-l">
        <div className="px-[clamp(20px,2.1vw,30px)] py-6">
          <h2 className="text-[34px] leading-tight font-semibold tracking-[-0.035em]">What would change</h2>
          <p className="mt-1 text-mute">Change a number to see its effect on made-up examples.</p>
          <h3 className="mt-6 text-xl font-semibold">Job matches</h3>
          <ul className="mt-2">
            {EXAMPLES.map(({ name, ...met }) => (
              <li key={name} className="flex justify-between gap-6 py-2">
                {name}
                <b className="font-semibold">{matchPercent(rules, met)}%</b>
              </li>
            ))}
          </ul>
          <h3 className="mt-6 text-xl font-semibold">A project worth {source_points.github} points when it is new</h3>
          <ul className="mt-2">
            {OLDER_WORK.map(([name, text]) => (
              <li key={name} className="flex justify-between gap-6 py-2">
                {text}
                <b className="font-semibold">{Math.round((source_points.github * rules[name]) / 100)} points</b>
              </li>
            ))}
          </ul>
          <div className="mt-6 flex flex-col gap-3 border-t border-line pt-5">
            {changed ? (
              <>
                <label htmlFor={id} className={label}>
                  What did you change, and why?
                </label>
                <input id={id} value={note} onChange={(event) => setNote(event.target.value)} maxLength={200} className={inputClass} />
                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    disabled={pending || total !== 100}
                    className={primaryButton}
                    onClick={() =>
                      start(async () => {
                        const result = await saveRules(rules, note);
                        setState(result);
                        if (!result.error) setNote("");
                      })
                    }
                  >
                    Save new rules
                  </button>
                  <button type="button" onClick={() => setRules(current)} className={smallButton}>
                    Undo
                  </button>
                </div>
              </>
            ) : (
              <p>{versions[0] ? `Version ${versions[0].id} is in use since ${dayOf(versions[0].at).toLowerCase()}.` : "The first rules are in use."}</p>
            )}
            <Answer state={state} />
            <p className="text-base text-mute">Scores that students already have stay the same until their next check.</p>
          </div>
        </div>
        {versions.length > 0 && (
          <div className="border-t border-line">
            <h2 className="px-[clamp(20px,2.1vw,30px)] py-5 text-2xl font-semibold tracking-[-0.02em]">Versions</h2>
            <ul>
              {versions.map((version, index) => (
                <li key={version.id} className="flex items-center gap-5 border-t border-line px-[clamp(20px,2.1vw,30px)] py-3">
                  <b className="w-8 text-xl font-semibold">{version.id}</b>
                  <span className="min-w-0 flex-1 [overflow-wrap:anywhere]">
                    <span className="block font-semibold">{version.note}</span>
                    <span className="block text-base text-mute">
                      {dayOf(version.at)}, {version.by}
                    </span>
                  </span>
                  {index === 0 ? (
                    <span className="text-base font-semibold">In use</span>
                  ) : (
                    <button type="button" aria-label={`Load version ${version.id}`} onClick={() => setRules(version.rules)} className={smallButton}>
                      Load
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </Panel>
  );
}

type Met = Record<"required" | "preferred" | "experience" | "education" | "location", number>;

/** The same sum as in backend/app/matching.py: each part is rounded, then all are added. */
function matchPercent(rules: Rules, met: Met) {
  let percent = 0;
  for (const [part] of MATCH_PARTS) percent += Math.round(rules[part] * met[part as keyof Met]);
  return percent;
}
