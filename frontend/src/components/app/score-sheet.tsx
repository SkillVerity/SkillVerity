import { StatusIcon } from "@/components/icons";
import type { Sheet } from "@/lib/api";
import { PROVEN_FROM } from "@/lib/scoring";
import { longDate } from "@/lib/sources";

const some = (count: number, one: string, many: string) => (count ? `${count} ${count === 1 ? one : many}` : "");

function proof({ repositories, private_points, cv_lines }: Sheet["skills"][number]) {
  const parts = [
    some(repositories, "GitHub repository", "GitHub repositories"),
    private_points ? `${private_points} points from private projects` : "",
    some(cv_lines, "CV line", "CV lines"),
  ].filter(Boolean);
  return repositories || private_points ? parts.join(", ") : [...parts, "no project found yet"].join(", ");
}

/** The page a student shares: the scores, and the work behind them. */
export function ScoreSheet({ sheet }: { sheet: Sheet }) {
  const { name, goal, city, study, overall, skills, links, scored_at } = sheet;
  const about = [[goal, city].filter(Boolean).join(", "), study].filter(Boolean).join(". ");
  return (
    <article className="score-sheet rounded border border-line bg-white px-[clamp(20px,4vw,50px)] py-[clamp(28px,4vw,50px)]">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4 pb-6">
        <div className="min-w-0">
          <h2 className="text-[clamp(32px,3.2vw,44px)] leading-[1.06] font-semibold tracking-[-0.04em] [overflow-wrap:anywhere]">{name}</h2>
          {about && <p className="mt-2 text-mute">{about}</p>}
        </div>
        {overall !== null && (
          <p className="flex items-end gap-2.5 text-base leading-tight text-mute">
            <b className="text-[64px] leading-[0.8] font-semibold tracking-[-0.05em] text-ink">{overall}</b>
            <span>
              overall
              <br />
              out of 100
            </span>
          </p>
        )}
      </div>
      <ul>
        {skills.map((item) => (
          <li key={item.skill} className="flex items-center justify-between gap-6 border-t border-line py-3">
            <span>
              <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{item.skill}</span>
              <span className="block text-base text-mute first-letter:uppercase">{proof(item)}</span>
            </span>
            <span className={`inline-flex items-center gap-2 text-2xl font-semibold tracking-[-0.02em] ${item.proven ? "text-green" : "text-amber"}`}>
              <StatusIcon proven={item.proven} />
              <span className="sr-only">{item.proven ? "Proven, " : "Needs proof, "}</span>
              {item.total}
            </span>
          </li>
        ))}
        {!skills.length && <li className="border-t border-line py-4 text-mute">No skill is shown on this page.</li>}
      </ul>
      {links.length > 0 && (
        <div className="border-t border-line pt-4 pb-6">
          <h3 className="mb-1 text-xl font-semibold tracking-[-0.01em]">See the work</h3>
          <ul>
            {links.map((link) => (
              <li key={link} className="[overflow-wrap:anywhere]">
                <a href={link} target="_blank" rel="noopener noreferrer" className="inline-block py-1 hover:underline">
                  {link.replace("https://", "")}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
      <p className="flex flex-wrap justify-between gap-x-6 border-t border-line pt-4 text-base text-mute">
        <span>Scored by SkillVerity AI on {longDate.format(new Date(scored_at))}</span>
        <span>Proven from {PROVEN_FROM}</span>
      </p>
    </article>
  );
}
