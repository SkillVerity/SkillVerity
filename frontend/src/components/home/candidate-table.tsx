"use client";

import Link from "next/link";
import { useState } from "react";
import { StatusIcon } from "@/components/icons";
import { PROVEN_FROM } from "@/lib/scoring";
import { CANDIDATES, CANDIDATE_SKILLS } from "./data";
import styles from "./home.module.css";

export function CandidateTable() {
  const [hidden, setHidden] = useState(false);
  const [showAll, setShowAll] = useState(false);
  const [shortlist, setShortlist] = useState<number[]>([]);
  const nameOf = (index: number) => (hidden ? `Candidate ${index + 1}` : CANDIDATES[index]!.name);
  const toggle = (index: number) =>
    setShortlist((list) => (list.includes(index) ? list.filter((item) => item !== index) : [...list, index]));

  return (
    <>
      <div className={styles.candidates}>
        <div className={styles.candidatesBar}>
          <div>
            <h3>Junior backend developer</h3>
            <div className={`${styles.small} ${styles.muted}`} aria-live="polite">
              {shortlist.length ? `Shortlisted by you: ${shortlist.map(nameOf).join(", ")}` : "Nobody shortlisted yet"}
            </div>
          </div>
          <button
            type="button"
            className={`${styles.button} ${styles.secondary} ${styles.tableButton}`}
            onClick={() => setHidden(!hidden)}
          >
            {hidden ? "Show names" : "Hide names"}
          </button>
        </div>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">Candidate</th>
              {CANDIDATE_SKILLS.map((skill) => (
                <th key={skill} scope="col">
                  {skill}
                </th>
              ))}
              <th scope="col">Average</th>
              <th scope="col">Your decision</th>
            </tr>
          </thead>
          <tbody>
            {CANDIDATES.map((candidate, index) => {
              const chosen = shortlist.includes(index);
              return (
                <tr key={candidate.name} className={index > 1 && !showAll ? styles.extraCandidate : undefined}>
                  <th scope="row">
                    <span className={styles.name}>{nameOf(index)}</span>
                    <span className={`${styles.small} ${styles.muted}`}>{candidate.proof}</span>
                  </th>
                  {candidate.scores.map((score, column) => {
                    const proven = score >= PROVEN_FROM;
                    return (
                      <td key={CANDIDATE_SKILLS[column]} data-label={CANDIDATE_SKILLS[column]}>
                        <span className={`${styles.status} ${proven ? styles.proven : styles.unproven}`}>
                          <StatusIcon proven={proven} />
                          {score}
                        </span>
                      </td>
                    );
                  })}
                  <td data-label="Average" className={styles.average}>
                    {candidate.average}
                  </td>
                  <td>
                    <button
                      type="button"
                      className={`${styles.button} ${styles.tableButton} ${chosen ? styles.shortlisted : styles.secondary}`}
                      aria-pressed={chosen}
                      aria-label={`${chosen ? "Remove from shortlist: " : "Shortlist "}${nameOf(index)}`}
                      onClick={() => toggle(index)}
                    >
                      {chosen ? "Shortlisted" : "Shortlist"}
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className={styles.employersFoot}>
        <button
          type="button"
          className={`${styles.button} ${styles.outlineDark} ${styles.wide}`}
          aria-expanded={showAll}
          onClick={() => setShowAll(!showAll)}
        >
          {showAll ? "Show fewer candidates" : `Show all ${CANDIDATES.length} candidates`}
        </button>
        <p>Sample candidates, by average score. A tick is proven. An exclamation mark needs proof.</p>
        <Link href="/sign-up?for=company" className={`${styles.button} ${styles.inverse} ${styles.wide}`}>
          Register my company
        </Link>
      </div>
    </>
  );
}
