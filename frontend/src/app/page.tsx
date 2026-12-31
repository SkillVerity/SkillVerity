import Link from "next/link";
import { Brand } from "@/components/brand";
import { CandidateTable } from "@/components/home/candidate-table";
import { HERO_CLAIMS, SAME_LINE, SKILLS, isProven, scoreOf } from "@/components/home/data";
import styles from "@/components/home/home.module.css";
import { JobExplorer } from "@/components/home/job-explorer";
import { SECTIONS } from "@/components/home/sections";
import { SiteHeader } from "@/components/home/site-header";
import { SkillExplorer } from "@/components/home/skill-explorer";
import { StartForm } from "@/components/home/start-form";
import { StatusIcon, TickIcon } from "@/components/icons";
import { PROVEN_FROM } from "@/lib/scoring";
import { env } from "@/lib/env";

const DUTIES = [
  { who: "AI finds", text: "Reads your work, explains gaps and runs practice interviews.", example: "3 Python repositories" },
  { who: "Rules score", text: "The same fixed rules set every score, match and ranking.", example: "Python score: 78" },
  { who: "People decide", text: "Only a person can shortlist, invite or hire. Each choice is recorded.", example: "Ayesha shortlisted" },
];

function Hero() {
  return (
    <section className={styles.hero}>
      <div className={styles.heroText}>
        <h1>Prove the skills on your CV</h1>
        <p>
          For students and graduates. SkillVerity checks your GitHub work, tests you with a short quiz, scores each skill, and shows
          employers the proof.
        </p>
        <div className={styles.heroActions}>
          <Link href="/sign-up" className={`${styles.button} ${styles.primary} ${styles.wide}`}>
            Create my skill profile
          </Link>
          <a href="#employers" className={`${styles.button} ${styles.secondary} ${styles.wide}`}>
            I want to hire
          </a>
        </div>
      </div>
      <div className={styles.heroProof}>
        <div className={styles.claims}>
          <div className={styles.claimsHead}>
            <div>Ayesha’s CV says</div>
            <div>
              <span>Her work shows</span>
              <span>Score</span>
            </div>
          </div>
          <ul>
            {HERO_CLAIMS.map(({ claim, skill, proof }, index) => {
              const proven = isProven(skill);
              const tone = proven ? styles.onDarkProven : styles.onDarkUnproven;
              return (
                <li key={skill} className={styles.claimRow}>
                  <div className={styles.claim}>
                    <span>
                      {index === 0 && <span className={styles.claimLabel}>Ayesha’s CV says</span>}“{claim}”
                    </span>
                  </div>
                  <div className={styles.proof}>
                    <span className={`${styles.joint} ${proven ? styles.jointProven : styles.jointUnproven}`}>
                      {proven ? (
                        <TickIcon size={20} />
                      ) : (
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                          <path d="M10.4 4h3.2v10h-3.2zM10.4 16.8h3.2V20h-3.2z" />
                        </svg>
                      )}
                    </span>
                    <div className={styles.proofText}>
                      <div className={styles.proofTitle}>
                        <span className={styles.name}>{skill}</span>
                        <span className={tone}>{proven ? "Proven" : "Needs proof"}</span>
                      </div>
                      <div className={styles.proofDetail}>{proof}</div>
                    </div>
                    <span className={`${styles.score} ${tone}`}>
                      {scoreOf(SKILLS.find((item) => item.name === skill)!)}
                    </span>
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
        <p className={styles.sampleNote}>Sample student. A skill counts as proven from {PROVEN_FROM} out of 100.</p>
      </div>
    </section>
  );
}

function SameLine() {
  return (
    <section className={styles.compare}>
      <div className={styles.compareText}>
        <h2>Over 25,000 IT graduates a year in Pakistan. Which CV do you trust?</h2>
        <p className={styles.lead}>Two people can write the same line and mean very different things.</p>
        <p className={`${styles.small} ${styles.muted}`}>
          Number of graduates:{" "}
          <a
            className={styles.link}
            href="https://www.pasha.org.pk/publications/the-great-divide-the-industry-academia-skill-gap-report-2022/"
          >
            P@SHA skill gap report, 2022
          </a>
        </p>
      </div>
      <div className={styles.compareProof}>
        <p className={styles.sameLine}>
          Three sample students wrote the same line:<span>“Strong in Python”</span>
        </p>
        <ul>
          {SAME_LINE.map(({ name, proof, score }) => {
            const proven = score >= PROVEN_FROM;
            return (
              <li key={name} className={styles.person}>
                <div className={styles.personTop}>
                  <span>
                    <span className={styles.name}>{name}</span>
                    <span className={`${styles.small} ${styles.muted}`}>{proof}</span>
                  </span>
                  <span className={`${styles.score} ${proven ? styles.proven : styles.unproven}`}>
                    <StatusIcon proven={proven} size={20} />
                    {score}
                  </span>
                </div>
                <div className={styles.bar} aria-hidden="true">
                  <div className={styles.barFill} data-proven={proven} style={{ width: `${score}%` }} />
                  <div className={styles.mark} />
                </div>
              </li>
            );
          })}
        </ul>
        <p className={styles.markLabel} aria-hidden="true">
          Proven from {PROVEN_FROM}
        </p>
      </div>
    </section>
  );
}

function Duties() {
  return (
    <section className={styles.section}>
      <h2 className={styles.late}>AI finds the skills. A person decides who gets hired.</h2>
      <ol className={styles.duties}>
        {DUTIES.map(({ who, text, example }, index) => (
          <li key={who} className={styles.duty}>
            <div className={styles.dutyText}>
              <h3>{who}</h3>
              <p>{text}</p>
            </div>
            <div className={styles.dutyExample}>
              {index > 0 && (
                <span className={styles.joint} aria-hidden="true">
                  <svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M2.5 9h12M10 4.5 14.5 9 10 13.5" />
                  </svg>
                </span>
              )}
              <p className={styles.statement}>{example}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}

export default function HomePage() {
  return (
    <div className={styles.page}>
      <div className={`${styles.mint} ${styles.first}`}>
        <SiteHeader />
        <Hero />
      </div>
      <main>
        <SameLine />
        <section id="scores" className={styles.stone}>
          <div className={styles.section}>
            <div className={styles.intro}>
              <h2>See where every point comes from</h2>
              <p className={styles.lead}>
                You check the skills we find before they are scored. Recent, deeper work earns more points.
              </p>
            </div>
            <SkillExplorer />
          </div>
        </section>
        <section id="jobs" className={styles.section}>
          <div className={styles.intro}>
            <h2>Know which jobs you fit, and what is missing</h2>
            <p className={styles.lead}>Choose a sample job to compare it with Ayesha’s proven skills.</p>
          </div>
          <JobExplorer />
        </section>
        <section id="employers" className={styles.dark}>
          <div className={styles.section}>
            <div className={styles.intro}>
              <h2>Hiring? Compare what people have done</h2>
              <p className={styles.lead}>
                See the proven skills for one job side by side. Hide names to judge the work first.
              </p>
            </div>
            <CandidateTable />
          </div>
        </section>
        <Duties />
        <section id="start" className={styles.mint}>
          <StartForm />
        </section>
      </main>
      <footer className={styles.dark}>
        <div className={styles.footer}>
          <div className={styles.footerTop}>
            <Link href="/" className={styles.brand} aria-label="SkillVerity AI, home">
              <Brand size={28} onDark />
            </Link>
            <nav className={styles.footerNav} aria-label="Footer">
              {SECTIONS.map((section) => (
                <a key={section.href} href={section.href}>
                  {section.label}
                </a>
              ))}
              {env.adzunaLive && <Link href="/jobs-abroad">Jobs abroad</Link>}
              <Link href="/sign-in">Sign in</Link>
            </nav>
          </div>
          <div className={styles.footerEnd}>
            <span>© 2026 SkillVerity AI</span>
            <span>All people, scores and jobs shown are samples.</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
