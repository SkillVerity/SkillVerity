"use client";

import { useState } from "react";
import { StatusIcon } from "@/components/icons";
import { JOBS, isProven } from "./data";
import styles from "./home.module.css";

export function JobExplorer() {
  const [selected, setSelected] = useState(0);
  const job = JOBS[selected]!;

  return (
    <div className={styles.jobs}>
      <div className={styles.jobPicker}>
        <h3>Sample jobs</h3>
        <div className={styles.jobList} role="group" aria-label="Choose a job">
          {JOBS.map((item, index) => (
            <button
              key={item.title}
              type="button"
              className={styles.job}
              aria-pressed={index === selected}
              onClick={() => setSelected(index)}
            >
              <span className={styles.name}>{item.title}</span>
              <span>
                {item.asks.filter(isProven).length} of {item.asks.length} skills proven
              </span>
            </button>
          ))}
        </div>
      </div>

      <div className={styles.asks} aria-live="polite">
        <h3>{job.title} asks for</h3>
        {job.asks.map((name) => {
          const proven = isProven(name);
          return (
            <div key={name} className={`${styles.ask} ${proven ? "" : styles.askMissing}`}>
              <span>{name}</span>
              <span className={`${styles.status} ${proven ? styles.proven : styles.unproven}`}>
                <StatusIcon proven={proven} />
                {proven ? "Proven" : "Needs proof"}
              </span>
            </div>
          );
        })}
      </div>

      <div className={styles.gapPlan}>
        <div>
          <h3>Close the {job.gap} gap</h3>
          <p>Five steps, from learning to interview.</p>
        </div>
        <ol className={styles.steps}>
          {job.plan.map((step, index) => (
            <li key={step} className={styles.step}>
              <span className={styles.stepRail} aria-hidden="true">
                <span className={styles.stepNumber}>{index + 1}</span>
                <span className={styles.stepLine} />
              </span>
              <span className={styles.stepText}>{step}</span>
            </li>
          ))}
          <li className={`${styles.step} ${styles.lastStep}`}>
            <span className={styles.stepRail} aria-hidden="true">
              <span className={styles.stepNumber}>{job.plan.length + 1}</span>
            </span>
            <span className={styles.stepText}>
              Practise interview questions
              <span>By text or voice, with feedback</span>
            </span>
          </li>
        </ol>
      </div>

      <div className={styles.interview}>
        <div className={styles.question}>
          <p>Example question</p>
          <p className={styles.statement}>{job.question}</p>
        </div>
        <dl className={styles.answers}>
          <div>
            <dt>Ayesha’s answer</dt>
            <dd>“{job.answer}”</dd>
          </div>
          <div>
            <dt>How to improve it</dt>
            <dd>{job.improve}</dd>
          </div>
        </dl>
      </div>
    </div>
  );
}
