"use client";

import { useState } from "react";
import { StatusIcon } from "@/components/icons";
import { PROVEN_FROM, SOURCE_POINTS } from "@/lib/scoring";
import { SKILLS, scoreOf, type Source } from "./data";
import styles from "./home.module.css";

const SOURCES: { id: Source; name: string; color: string }[] = [
  { id: "github", name: "GitHub", color: "var(--green)" },
  { id: "quiz", name: "Quiz", color: "#2f7f61" },
  { id: "leetcode", name: "LeetCode", color: "#4fae8a" },
  { id: "cv", name: "CV", color: "#a9d9c4" },
];

export function SkillExplorer() {
  const [selected, setSelected] = useState(0);
  const skill = SKILLS[selected]!;
  const score = scoreOf(skill);
  const proven = score >= PROVEN_FROM;
  const tone = proven ? styles.proven : styles.unproven;

  return (
    <div className={styles.scores}>
      <div className={styles.tabs} role="group" aria-label="Choose one of Ayesha’s skills">
        {SKILLS.map((item, index) => {
          const itemProven = scoreOf(item) >= PROVEN_FROM;
          return (
            <button
              key={item.name}
              type="button"
              className={styles.tab}
              aria-pressed={index === selected}
              onClick={() => setSelected(index)}
            >
              <span>{item.name}</span>
              <span className={itemProven ? styles.proven : styles.unproven}>
                <StatusIcon proven={itemProven} />
                {scoreOf(item)}
              </span>
            </button>
          );
        })}
      </div>

      <div className={styles.card}>
        <div className={styles.scorePanel}>
          <div className={styles.scoreTop} aria-live="polite">
            <div>
              <h3>Ayesha’s {skill.name} score</h3>
              <div className={styles.bigScore}>
                <span className={`${styles.bigNumber} ${tone}`}>{score}</span>
                <span className={styles.bigLabel}>
                  <span className={`${styles.status} ${tone}`}>
                    <StatusIcon proven={proven} />
                    {proven ? "Proven" : "Needs proof"}
                  </span>
                  <span className={styles.muted}>out of 100</span>
                </span>
              </div>
            </div>
            <p className={styles.rule}>
              A CV gives {SOURCE_POINTS.cv} points at most, so a CV alone is never enough.
            </p>
          </div>
          <div className={styles.pointsBar} aria-hidden="true">
            <div className={styles.pointsTrack}>
              {SOURCES.map(({ id, color }) => (
                <div
                  key={id}
                  className={styles.segment}
                  style={{
                    width: `${skill.points[id]}%`,
                    borderRightWidth: skill.points[id] ? 2 : 0,
                    background: proven ? color : "var(--orange)",
                  }}
                />
              ))}
            </div>
            <div className={styles.mark} />
          </div>
          <p className={styles.markLabel} aria-hidden="true">
            Proven from {PROVEN_FROM}
          </p>
        </div>
        <div className={styles.sources}>
          {SOURCES.map(({ id, name, color }) => {
            const fill = !skill.points[id] ? "var(--track)" : proven ? color : "var(--orange)";
            return (
              <div key={id} className={styles.source}>
                <div className={styles.sourceName}>
                  <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
                    <path d="M1 17h6.4L17.4 1H11z" fill={fill} />
                  </svg>
                  {name}
                </div>
                <div className={styles.sourcePoints}>
                  {skill.points[id]}
                  <span> of {SOURCE_POINTS[id]} points</span>
                </div>
                <div className={`${styles.small} ${styles.muted}`}>{skill.proof[id]}</div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
