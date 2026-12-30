"use client";

import { useActionState, useEffect, useRef, useState, useTransition } from "react";
import { choiceClass, ErrorText, inputClass, Panel, PanelTitle, primaryButton, secondaryButton, smallButton } from "@/components/app/ui";
import { AlertIcon, TickIcon } from "@/components/icons";
import type { CodeResult, Quiz, QuizQuestion } from "@/lib/api";
import { finishQuiz, runAnswer, saveAnswers, startQuiz } from "@/lib/quiz-actions";

const PAD = "px-[clamp(20px,2.8vw,40px)]";
const MONO = "font-mono text-base leading-relaxed";
const SAVE_AFTER = 1500;

export function StartQuiz({ skill, again }: { skill: string; again: boolean }) {
  const [state, action, pending] = useActionState(startQuiz, {});
  return (
    <form action={action} className="flex flex-col items-end gap-1">
      <input type="hidden" name="skill" value={skill} />
      <button disabled={pending} aria-label={`Start the ${skill} quiz`} className={smallButton}>
        {pending ? "Starting" : again ? "Try again" : "Start quiz"}
      </button>
      <ErrorText>{state.error}</ErrorText>
    </form>
  );
}

/** For a quiz that was handed in while the AI service was busy. */
export function MarkQuiz({ id }: { id: string }) {
  const [pending, start] = useTransition();
  const [error, setError] = useState<string>();
  return (
    <div>
      <button type="button" disabled={pending} className={primaryButton} onClick={() => start(async () => setError((await finishQuiz(id)).error))}>
        {pending ? "Marking your answers" : "Mark my answers"}
      </button>
      <ErrorText>{error}</ErrorText>
    </div>
  );
}

const isAnswered = (answers: Record<string, string>, index: number) => Boolean(answers[index]?.trim());

export function QuizForm({ quiz }: { quiz: Quiz }) {
  const { id, questions } = quiz;
  const [answers, setAnswers] = useState(quiz.answers);
  const [shown, setShown] = useState(0);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState<string>();
  const [pending, start] = useTransition();
  const saved = useRef(quiz.answers);
  const question = questions[shown]!;
  const open = questions.filter((_, index) => !isAnswered(answers, index)).length;

  // Saves a moment after the last change, so nothing is lost when the connection breaks.
  useEffect(() => {
    if (answers === saved.current) return;
    const timer = setTimeout(async () => {
      saved.current = answers;
      setError((await saveAnswers(id, answers)).error);
    }, SAVE_AFTER);
    return () => clearTimeout(timer);
  }, [id, answers]);

  function answer(value: string) {
    setAsking(false);
    setAnswers((before) => ({ ...before, [shown]: value }));
  }

  function handIn() {
    start(async () => {
      saved.current = answers;
      setError((await finishQuiz(id, answers)).error);
    });
  }

  function show(index: number) {
    setShown(index);
    setAsking(false);
  }

  return (
    <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
      <Panel className={`${PAD} py-7`}>
        <p className="text-mute">
          Question {shown + 1} of {questions.length}
          {question.kind === "theory" && ", answer in your own words"}
          {question.kind === "code" && ", write code"}
        </p>
        <h2 className="mt-1 text-2xl leading-snug font-semibold tracking-[-0.02em] text-pretty">{question.text}</h2>
        <Answer key={shown} quizId={id} index={shown} question={question} value={answers[shown] ?? ""} onChange={answer} />
        <div className="mt-7 flex justify-between gap-3 border-t border-line pt-5">
          <button type="button" disabled={shown === 0} onClick={() => show(shown - 1)} className={secondaryButton}>
            Back
          </button>
          {shown < questions.length - 1 && (
            <button type="button" onClick={() => show(shown + 1)} className={primaryButton}>
              Next
            </button>
          )}
        </div>
      </Panel>
      <Panel className="top-6 px-6 py-6 max-lg:order-first lg:sticky">
        <TimeLeft seconds={quiz.seconds_left} onEnd={handIn} />
        <ol className="mt-5 grid grid-cols-6 gap-2 border-t border-line pt-5 lg:grid-cols-4">
          {questions.map((_, index) => (
            <li key={index}>
              <button
                type="button"
                onClick={() => show(index)}
                aria-current={index === shown ? "step" : undefined}
                aria-label={`Question ${index + 1}, ${isAnswered(answers, index) ? "answered" : "no answer yet"}`}
                className={`h-11 w-full rounded-[10px] font-semibold inset-ring inset-ring-line aria-[current=step]:inset-ring-2 aria-[current=step]:inset-ring-ink ${isAnswered(answers, index) ? "bg-track" : "bg-white hover:bg-stone"}`}
              >
                {index + 1}
              </button>
            </li>
          ))}
        </ol>
        <div className="mt-5 flex flex-col gap-3 border-t border-line pt-5">
          {asking && open > 0 && (
            <p role="status">
              {open === 1 ? "One question has" : `${open} questions have`} no answer. Hand in anyway?
            </p>
          )}
          <button type="button" disabled={pending} onClick={() => (asking || !open ? handIn() : setAsking(true))} className={primaryButton}>
            {pending ? "Marking your answers" : asking && open ? "Yes, hand in" : "Hand in"}
          </button>
          <ErrorText>{error}</ErrorText>
          <p className="text-base text-mute">Your answers save by themselves.</p>
        </div>
      </Panel>
    </div>
  );
}

function TimeLeft({ seconds, onEnd }: { seconds: number; onEnd: () => void }) {
  const [left, setLeft] = useState(seconds);
  const end = useRef(onEnd);
  useEffect(() => {
    end.current = onEnd;
  });
  useEffect(() => {
    // Counts from the start of the page, because a browser slows down timers of a hidden tab.
    const stopAt = performance.now() + seconds * 1000;
    const timer = setInterval(() => {
      const now = Math.max(0, Math.round((stopAt - performance.now()) / 1000));
      setLeft(now);
      if (now === 0) {
        clearInterval(timer);
        end.current();
      }
    }, 500);
    return () => clearInterval(timer);
  }, [seconds]);

  const minutes = Math.floor(left / 60);
  return (
    <div role="timer">
      <p className="text-mute">Time left</p>
      <p className={`text-[44px] leading-tight font-semibold tracking-[-0.04em] tabular-nums ${left < 120 ? "text-red" : ""}`}>
        {minutes}:{String(left % 60).padStart(2, "0")}
      </p>
    </div>
  );
}

type AnswerProps = { quizId: string; index: number; question: QuizQuestion; value: string; onChange: (value: string) => void };

function Answer({ quizId, index, question, value, onChange }: AnswerProps) {
  if (question.kind === "choice") {
    return (
      <>
        {question.code && <pre className={`${MONO} mt-4 overflow-x-auto rounded-[10px] bg-stone px-4 py-3`}>{question.code}</pre>}
        <div role="group" aria-label="Answers" className="mt-5 grid gap-2.5">
          {question.options.map((option) => (
            <button
              key={option}
              type="button"
              aria-pressed={value === option}
              onClick={() => onChange(option)}
              className={`${choiceClass} py-3 text-left text-lg! font-medium! [overflow-wrap:anywhere] aria-pressed:bg-stone`}
            >
              {option}
            </button>
          ))}
        </div>
      </>
    );
  }
  if (question.kind === "theory") {
    return (
      <textarea
        aria-label="Your answer"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        maxLength={4000}
        rows={9}
        className={`${inputClass} mt-5 py-3`}
      />
    );
  }
  return <CodeAnswer quizId={quizId} index={index} question={question} value={value} onChange={onChange} />;
}

function CodeAnswer({ quizId, index, question, value, onChange }: AnswerProps) {
  const [result, setResult] = useState<CodeResult>();
  const [error, setError] = useState<string>();
  const [running, start] = useTransition();
  const code = value || question.start;
  const canRun = question.language !== "";

  /** Tab makes room, as in a code editor. After Escape, Tab moves on, so nobody gets stuck. */
  const escaped = useRef(false);
  function onKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Tab" && !event.shiftKey && !escaped.current) {
      event.preventDefault();
      const { selectionStart, selectionEnd } = event.currentTarget;
      event.currentTarget.setRangeText("    ", selectionStart, selectionEnd, "end");
      onChange(event.currentTarget.value);
    }
    escaped.current = event.key === "Escape";
  }

  function run() {
    start(async () => {
      const { value: found, error: problem } = await runAnswer(quizId, index, code);
      setResult(found);
      setError(problem);
    });
  }

  return (
    <div className="mt-4 flex flex-col gap-4">
      {question.examples.length > 0 && (
        <ul className={`${MONO} rounded-[10px] bg-stone px-4 py-3 [overflow-wrap:anywhere]`}>
          {question.examples.map((example) => (
            <li key={example.given}>
              {example.given} → {example.result}
            </li>
          ))}
        </ul>
      )}
      {question.setup && (
        <details open className="rounded-[10px] bg-stone px-4 py-3">
          <summary className="cursor-pointer font-semibold">The example data</summary>
          <pre className={`${MONO} mt-2 whitespace-pre-wrap`}>{question.setup}</pre>
        </details>
      )}
      <textarea
        aria-label="Your code"
        aria-describedby={`code-help-${index}`}
        value={code}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={onKeyDown}
        maxLength={8000}
        rows={14}
        spellCheck={false}
        autoCapitalize="off"
        autoCorrect="off"
        className={`${inputClass} ${MONO} py-3`}
      />
      <p id={`code-help-${index}`} className="text-base text-mute">
        {canRun
          ? "Try it on the examples as often as you like. Hidden tests run after you hand in the quiz."
          : "This is checked after you hand in the quiz. You can use any names that are clear."}
        {question.language === "python" && " Everything common in Python works, but not yield and del."}
        {question.language === "sql" && " It runs on a small test database, so use standard SQL."}
      </p>
      {canRun && (
        <div>
          <button type="button" disabled={running || !code.trim()} onClick={run} className={smallButton}>
            {running ? "Running" : "Run my code"}
          </button>
          <ErrorText>{error}</ErrorText>
        </div>
      )}
      <div role="status">{result && <RunResult result={result} />}</div>
    </div>
  );
}

function RunResult({ result }: { result: CodeResult }) {
  return (
    <ul className="border-b border-line">
      {result.checks.map((check, index) => (
        <li key={index} className="border-t border-line py-3 [overflow-wrap:anywhere]">
          <span className={`flex items-center gap-2 font-semibold ${check.passed ? "text-green" : "text-amber"}`}>
            {check.passed ? <TickIcon /> : <AlertIcon />}
            {check.given}
          </span>
          {!check.passed && (
            <span className={`${MONO} mt-1 block text-mute`}>
              Expected {check.expected}
              <br />
              Got {check.got}
            </span>
          )}
        </li>
      ))}
      {result.printed && (
        <li className="border-t border-line py-3">
          <PanelTitle>Printed</PanelTitle>
          <pre className={`${MONO} mt-1 whitespace-pre-wrap`}>{result.printed}</pre>
        </li>
      )}
    </ul>
  );
}
