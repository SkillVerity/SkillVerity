import Link from "next/link";
import { Brand } from "@/components/brand";
import { TickIcon } from "@/components/icons";
import { signOut } from "@/lib/auth-actions";
import { PROVEN_FROM, SOURCE_POINTS } from "@/lib/scoring";
import styles from "./auth.module.css";

const HEADER = {
  "sign-in": { question: "Have an account?", label: "Sign in", href: "/sign-in" },
  "sign-up": { question: "New to SkillVerity?", label: "Create account", href: "/sign-up" },
};

type Props = {
  /** Which other page the header offers, or "sign-out" once the person has a session. */
  offer: keyof typeof HEADER | "sign-out";
  aside: React.ReactNode;
  children: React.ReactNode;
};

export function AuthShell({ offer, aside, children }: Props) {
  const button = `${styles.button} ${styles.secondary} ${styles.smallButton}`;
  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <Link href="/" className={styles.brand} aria-label="SkillVerity AI, home">
          <Brand />
        </Link>
        {offer === "sign-out" ? (
          <form action={signOut}>
            <button className={button}>Sign out</button>
          </form>
        ) : (
          <div className={styles.ask}>
            <span className={styles.question}>{HEADER[offer].question}</span>
            <Link href={HEADER[offer].href} className={button}>
              {HEADER[offer].label}
            </Link>
          </div>
        )}
      </header>
      <main className={styles.main}>
        <div className={styles.panel}>
          <section className={styles.left}>{children}</section>
          <aside className={styles.right}>{aside}</aside>
        </div>
      </main>
      <footer className={styles.footer}>© 2026 SkillVerity AI</footer>
    </div>
  );
}

const SAMPLE = [
  { source: "GitHub", proof: "3 repositories", points: 24, max: SOURCE_POINTS.github, color: "#a5e3c6" },
  { source: "Quiz", proof: "83% on 12 December", points: 33, max: SOURCE_POINTS.quiz, color: "#8bd2b3" },
  { source: "LeetCode", proof: "94 problems solved", points: 11, max: SOURCE_POINTS.leetcode, color: "#6dbe9a" },
  { source: "CV", proof: "2 projects described", points: 10, max: SOURCE_POINTS.cv, color: "#3f8e6e" },
];

export function SampleScore() {
  return (
    <>
      <div className={styles.sideTitle}>
        <h2>Every score shows its proof</h2>
        <p className={styles.soft}>Sample student, Ayesha Khan</p>
      </div>
      <div className={styles.big}>
        <span className={styles.number}>78</span>
        <span className={styles.bigLabel}>
          <b>
            <TickIcon size={20} />
            Python, proven
          </b>
          <span className={styles.soft}>out of 100</span>
        </span>
      </div>
      <div className={styles.bar} aria-hidden="true">
        {SAMPLE.map((item) => (
          <i key={item.source} style={{ width: `${item.points}%`, background: item.color }} />
        ))}
        <span className={styles.barMark} />
      </div>
      <p className={styles.barLabel} aria-hidden="true">
        Proven from {PROVEN_FROM}
      </p>
      <dl className={styles.rows}>
        {SAMPLE.map((item) => (
          <div key={item.source}>
            <dt>
              {item.source}
              <span className={styles.soft}>{item.proof}</span>
            </dt>
            <dd>
              {item.points} <span className={styles.soft}>of {item.max}</span>
            </dd>
          </div>
        ))}
      </dl>
    </>
  );
}

export function StudentNext() {
  return (
    <>
      <div className={styles.sideTitle}>
        <p className={styles.soft}>After you sign up</p>
        <h2>Complete your profile</h2>
      </div>
      <dl className={styles.rows}>
        {[
          ["GitHub", "Sign in to GitHub to show the work is yours", SOURCE_POINTS.github],
          ["CV", "PDF or Word. Only you can open the file", SOURCE_POINTS.cv],
          ["Quiz", "30 minutes for each skill, when you are ready", SOURCE_POINTS.quiz],
          ["LeetCode", "You can add it later, before your evaluation", SOURCE_POINTS.leetcode],
        ].map(([name, text, points]) => (
          <div key={name}>
            <dt>
              {name}
              <span className={styles.soft}>{text}</span>
            </dt>
            <dd>
              <span className={styles.soft}>up to</span> {points}
            </dd>
          </div>
        ))}
      </dl>
      <p className={styles.end}>
        A skill is proven from {PROVEN_FROM} points. A CV gives {SOURCE_POINTS.cv} at most, so your work has to show it.
      </p>
    </>
  );
}

export function EmployerNext() {
  return (
    <>
      <div className={styles.sideTitle}>
        <p className={styles.soft}>After you sign up</p>
        <h2>We check your company</h2>
      </div>
      <dl className={styles.rows}>
        {[
          ["Work email", "You confirm it is yours"],
          ["Website", "We compare it with your work email"],
          ["Company registration", "Your SECP number, seen only by our checking team"],
        ].map(([name, text]) => (
          <div key={name}>
            <dt>
              {name}
              <span className={styles.soft}>{text}</span>
            </dt>
          </div>
        ))}
      </dl>
      <p className={styles.end}>A person makes the final check.</p>
    </>
  );
}
