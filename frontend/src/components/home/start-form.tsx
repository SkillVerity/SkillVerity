"use client";

import Link from "next/link";
import { useState } from "react";
import { beginSignUp } from "@/lib/auth-actions";
import styles from "./home.module.css";

const MODES = {
  student: {
    tab: "Student",
    title: "Start with work you have already done",
    text: "Your code and solved problems are the proof. You can add your CV next, and the file stays private.",
    steps: ["Create your account", "Connect your work", "See your scores"],
    nameLabel: "Your name",
    emailLabel: "Email",
    button: "Create my skill profile",
    hint: "Next, you choose a password. You decide who can see your profile.",
  },
  employer: {
    tab: "Employer",
    title: "Meet graduates who can show their work",
    text: "We check every company before it can post a job or see candidates.",
    steps: ["Register your company", "Post a job and its skills", "Compare candidates by proof"],
    nameLabel: "Your name",
    emailLabel: "Work email",
    button: "Register my company",
    hint: "Every hiring decision stays with you.",
  },
} as const;

type Mode = keyof typeof MODES;

export function StartForm() {
  const [mode, setMode] = useState<Mode>("student");
  const copy = MODES[mode];

  return (
    <div className={styles.start}>
      <div className={styles.startText}>
        <h2>{copy.title}</h2>
        <p className={styles.lead}>{copy.text}</p>
        <ol className={styles.startSteps}>
          {copy.steps.map((step, index) => (
            <li key={step} className={styles.step}>
              <span className={styles.stepRail} aria-hidden="true">
                <span className={styles.stepNumber}>{index + 1}</span>
                <span className={styles.stepLine} />
              </span>
              <span className={styles.stepText}>{step}</span>
            </li>
          ))}
        </ol>
      </div>
      <form action={beginSignUp} className={styles.startForm}>
        <div className={styles.modes} role="group" aria-label="Who are you?">
          {(Object.keys(MODES) as Mode[]).map((id) => (
            <button
              key={id}
              type="button"
              className={styles.mode}
              aria-pressed={id === mode}
              onClick={() => setMode(id)}
            >
              {MODES[id].tab}
            </button>
          ))}
        </div>
        <input type="hidden" name="role" value={mode} />
        <label className={styles.field}>
          {copy.nameLabel}
          <input name="full_name" type="text" autoComplete="name" maxLength={120} required />
        </label>
        <label className={styles.field}>
          {copy.emailLabel}
          <input name="email" type="email" autoComplete="email" maxLength={254} required />
        </label>
        <button type="submit" className={`${styles.button} ${styles.primary}`}>
          {copy.button}
        </button>
        <p className={styles.formHint}>{copy.hint}</p>
        <div className={styles.formFoot}>
          Already have a profile?
          <Link href="/sign-in" className={styles.link}>
            Sign in
          </Link>
        </div>
      </form>
    </div>
  );
}
