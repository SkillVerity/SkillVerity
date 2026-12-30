"use client";

import { useEffect, useRef, useState, useSyncExternalStore, useTransition } from "react";
import { ErrorText, inputClass, primaryButton, secondaryButton, smallButton, smallChoice } from "@/components/app/ui";
import type { Practice, PracticeAnswer } from "@/lib/api";
import { answerQuestion, markCovered } from "@/lib/learning-actions";

/** The part of the browser's speech recognition that is used here. TypeScript does not know it yet. */
type Listener = {
  lang: string;
  continuous: boolean;
  onresult: (event: { resultIndex: number; results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }> }) => void;
  onerror: (event: { error: string }) => void;
  onend: () => void;
  start: () => void;
  stop: () => void;
  abort: () => void;
};
type SpeechWindow = { SpeechRecognition?: new () => Listener; webkitSpeechRecognition?: new () => Listener };

const recognition = () => {
  const { SpeechRecognition, webkitSpeechRecognition } = window as unknown as SpeechWindow;
  return SpeechRecognition ?? webkitSpeechRecognition;
};
const never = () => () => {};

const FEW = 5;

type Props = { skills: Practice["skills"]; start: string; aiService: string | null };

export function PracticeBoard({ skills, start, aiService }: Props) {
  const [skill, setSkill] = useState(start);
  const [number, setNumber] = useState(0);
  // The answer whose follow-up question is being answered now.
  const [followUp, setFollowUp] = useState<PracticeAnswer | null>(null);
  const [text, setText] = useState("");
  const [voice, setVoice] = useState(false);
  const [result, setResult] = useState<PracticeAnswer | null>(null);
  const [error, setError] = useState<string>();
  const [all, setAll] = useState(false);
  const [pending, startWork] = useTransition();
  const canListen = useSyncExternalStore(never, () => Boolean(recognition()), () => false);
  const feedback = useRef<HTMLDivElement>(null);

  const current = skills.find((item) => item.skill === skill)!;
  const questions = current.questions;
  const question = followUp ? followUp.follow_up : questions[number]!;
  // Show only a few skills at first, but always the chosen one.
  let shown = skills;
  if (!all) {
    shown = skills.slice(0, FEW);
    if (!shown.includes(current)) shown.push(current);
  }

  function ask(next: { skill?: string; number?: number; followUp?: PracticeAnswer }) {
    setSkill(next.skill ?? skill);
    setNumber(next.number ?? 0);
    setFollowUp(next.followUp ?? null);
    setText("");
    setResult(null);
    setError(undefined);
  }

  function send() {
    startWork(async () => {
      const answered = await answerQuestion({ skill, question: number, follow_up_of: followUp?.id ?? null, answer: text, by_voice: voice });
      setError(answered.error);
      if (!answered.answer) return;
      setResult(answered.answer);
      // On a phone the feedback is under the answer.
      if (window.matchMedia("(max-width: 1023px)").matches) feedback.current?.scrollIntoView({ block: "start" });
    });
  }

  return (
    <section aria-label="Practice" className="grid overflow-clip rounded-2xl border border-line bg-white lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
      <div className="px-[clamp(20px,2.1vw,30px)] py-6">
        <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
          <div role="group" aria-label="Skill to practise" className="flex flex-[1_1_280px] flex-wrap gap-2">
            {shown.map((item) => (
              <button key={item.skill} type="button" aria-pressed={item.skill === skill} onClick={() => ask({ skill: item.skill })} className={`${smallChoice} px-4`}>
                {item.skill}
              </button>
            ))}
            {skills.length > FEW && (
              <button type="button" aria-expanded={all} onClick={() => setAll(!all)} className="min-h-11 px-2 text-base font-semibold underline underline-offset-4">
                {all ? "Show fewer" : "All skills"}
              </button>
            )}
          </div>
          {canListen && (
            <div role="group" aria-label="How you answer" className="flex gap-2">
              {[false, true].map((value) => (
                <button key={String(value)} type="button" aria-pressed={voice === value} onClick={() => setVoice(value)} className={`${smallChoice} px-4`}>
                  {value ? "Voice" : "Text"}
                </button>
              ))}
            </div>
          )}
        </div>
        <p className="mt-6 text-mute">{followUp ? `${skill}, follow-up question` : `Question ${number + 1} of ${questions.length}`}</p>
        <h2 className="mt-1.5 mb-5 text-[clamp(24px,2.1vw,30px)] leading-tight font-semibold tracking-[-0.028em] text-balance">{question}</h2>
        {voice && <Recorder key={question} onText={(said) => setText((before) => `${before}${before && !before.endsWith(" ") ? " " : ""}${said}`)} />}
        <textarea
          aria-label="Your answer"
          placeholder={voice ? "Your words appear here. You can correct them." : "Write your answer here"}
          value={text}
          onChange={(event) => setText(event.target.value)}
          maxLength={4000}
          rows={8}
          className={`${inputClass} block py-3`}
        />
        <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3">
          <button type="button" disabled={pending || Boolean(result)} onClick={send} className={primaryButton}>
            {pending ? "Reading your answer" : aiService ? "Get feedback" : "Compare my answer"}
          </button>
          <span className="flex-1 basis-64 text-base text-pretty text-mute">
            {aiService && `Your answer goes to ${aiService}, an AI service outside SkillVerity. `}Practice never changes your skill scores.
          </span>
        </div>
        <div className="mt-3 empty:hidden">{error && <ErrorText>{error}</ErrorText>}</div>
      </div>
      <div ref={feedback} aria-live="polite" className="flex flex-col border-line bg-stone px-[clamp(20px,2.1vw,30px)] py-6 max-lg:border-t lg:border-l">
        {result ? (
          <Feedback
            key={result.id}
            result={result}
            next={questions[(number + 1) % questions.length]!}
            onNext={() => ask(result.follow_up ? { followUp: result } : { number: (number + 1) % questions.length })}
          />
        ) : (
          <>
            <h3 className="text-2xl leading-tight font-semibold tracking-[-0.02em]">Your feedback appears here</h3>
            <p className="mt-2.5 text-pretty">
              {aiService
                ? "We compare your answer with the points a good answer covers, then ask about one you missed."
                : "You see the points a good answer covers, and mark the ones you explained."}
            </p>
          </>
        )}
      </div>
    </section>
  );
}

type FeedbackProps = { result: PracticeAnswer; next: string; onNext: () => void };

function Feedback({ result, next, onNext }: FeedbackProps) {
  const { id, covered, missed, by_ai, follow_up } = result;
  // Kept from the first look, so the list does not jump when a point is marked.
  const [points] = useState([...covered, ...missed]);
  const [mine, setMine] = useState(covered);
  const [error, setError] = useState<string>();
  const [pending, startWork] = useTransition();

  function mark(point: string) {
    const before = mine;
    const after = before.includes(point) ? before.filter((item) => item !== point) : [...before, point];
    // Shown at once, and taken back when it could not be saved.
    setMine(after);
    startWork(async () => {
      const answered = await markCovered(id, after);
      setError(answered.error);
      if (answered.error) setMine(before);
    });
  }

  return (
    <>
      <p className="mb-1 flex items-end gap-3.5">
        <b className="text-[72px] leading-[0.8] font-semibold tracking-[-0.05em]">{mine.length}</b>
        <span className="leading-tight font-semibold">of {points.length} points covered</span>
      </p>
      {by_ai ? (
        <>
          <Points title="You covered" points={covered} />
          <Points title="Add next time" points={missed} />
        </>
      ) : (
        <fieldset aria-busy={pending} className="mt-6">
          <legend className="mb-1.5 text-xl leading-[1.3] font-semibold tracking-[-0.01em]">Mark what you explained</legend>
          {points.map((point) => (
            <label key={point} className="flex min-h-11 cursor-pointer items-center gap-3 py-1">
              <input type="checkbox" disabled={pending} checked={mine.includes(point)} onChange={() => mark(point)} className="size-5 flex-none accent-forest" />
              {point}
            </label>
          ))}
          {error && <ErrorText>{error}</ErrorText>}
        </fieldset>
      )}
      <div className="mt-auto pt-6">
        <div className="border-t border-line pt-5">
          <p className="text-mute">{follow_up ? "Follow-up on what you missed" : "Next question"}</p>
          <p className="mt-1 mb-4 text-xl leading-[1.3] font-semibold tracking-[-0.01em] text-pretty">{follow_up || next}</p>
          <button type="button" onClick={onNext} className={secondaryButton}>
            {follow_up ? "Answer the follow-up" : "Answer this question"}
          </button>
        </div>
      </div>
    </>
  );
}

function Points({ title, points }: { title: string; points: string[] }) {
  if (!points.length) return null;
  return (
    <div className="mt-6">
      <h3 className="mb-1.5 text-xl leading-[1.3] font-semibold tracking-[-0.01em]">{title}</h3>
      <ul>
        {points.map((point) => (
          <li key={point} className="py-[3px]">
            {point}
          </li>
        ))}
      </ul>
    </div>
  );
}

const PROBLEMS: Record<string, string> = {
  "not-allowed": "Your browser blocked the microphone. Allow it for this page, or type your answer.",
  "audio-capture": "We found no microphone. Type your answer instead.",
  network: "Your browser could not reach its speech service. Type your answer instead.",
};

function Recorder({ onText }: { onText: (said: string) => void }) {
  const [listening, setListening] = useState(false);
  const [problem, setProblem] = useState<string>();
  const listener = useRef<Listener | null>(null);
  useEffect(() => () => listener.current?.abort(), []);

  function begin() {
    const Recognition = recognition();
    if (!Recognition) return;
    const next = new Recognition();
    next.lang = "en-US";
    next.continuous = true;
    next.onresult = (event) => {
      for (let index = event.resultIndex; index < event.results.length; index++) {
        const heard = event.results[index]!;
        if (heard.isFinal) onText(heard[0]!.transcript.trim());
      }
    };
    next.onerror = ({ error }) => setProblem(PROBLEMS[error]);
    next.onend = () => setListening(false);
    listener.current = next;
    setProblem(undefined);
    setListening(true);
    next.start();
  }

  return (
    <div className="mb-3.5 flex flex-wrap items-center gap-x-4 gap-y-3">
      <button type="button" aria-pressed={listening} onClick={() => (listening ? listener.current?.stop() : begin())} className={smallButton}>
        {listening ? "Stop" : "Start speaking"}
      </button>
      <span role="status" className="flex-1 basis-60 text-base text-mute">
        {problem ?? (listening ? "Listening. Speak in English." : "Your browser turns speech into text, and may use its maker’s online service for it.")}
      </span>
    </div>
  );
}
