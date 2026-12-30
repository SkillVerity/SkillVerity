import Link from "next/link";
import { StatusIcon } from "@/components/icons";
import type { SkillScore, Source } from "@/lib/api";
import { SOURCE_POINTS } from "@/lib/scoring";

const SOURCES: { id: Source; name: string; proven: string; unproven: string }[] = [
  { id: "github", name: "GitHub", proven: "bg-green", unproven: "bg-orange" },
  { id: "quiz", name: "Quiz", proven: "bg-[#2f7f61]", unproven: "bg-[#d9822b]" },
  { id: "leetcode", name: "LeetCode", proven: "bg-[#4fae8a]", unproven: "bg-orange" },
  { id: "cv", name: "CV", proven: "bg-[#a9d9c4]", unproven: "bg-[#efc698]" },
];

const date = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "Asia/Karachi" });

/** One short line that names the proof, such as "2 repositories, 1 CV line". */
export function proofLine(evidence: SkillScore["evidence"]) {
  const repositories = new Set(evidence.filter((item) => item.source === "github").map((item) => item.title)).size;
  const lines = evidence.filter((item) => item.source === "cv").length;
  const parts = [];
  if (repositories) parts.push(`${repositories} ${repositories === 1 ? "repository" : "repositories"}`);
  const quiz = evidence.find((item) => item.source === "quiz");
  if (quiz) parts.push(`quiz ${quiz.detail.split(" ")[0]}`);
  if (lines) parts.push(`${lines} CV ${lines === 1 ? "line" : "lines"}`);
  if (!repositories && !quiz) parts.push("no project found yet");
  return parts.join(", ");
}

/** A skill with its score. Opens to show where every point came from. */
export function SkillRow({ score, most = SOURCE_POINTS }: { score: SkillScore; most?: Partial<Record<Source, number>> }) {
  const tone = score.proven ? "text-green" : "text-amber";
  return (
    <details className="group border-t border-line">
      <summary className="grid cursor-pointer list-none grid-cols-[minmax(0,1fr)_auto] items-center gap-x-6 gap-y-2 px-[clamp(20px,2.8vw,40px)] py-3.5 hover:bg-[#fafafb] sm:grid-cols-[minmax(0,7fr)_minmax(0,8fr)_96px] [&::-webkit-details-marker]:hidden">
        <span className="min-w-0">
          <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{score.skill}</span>
          <span className="block text-base text-mute">{proofLine(score.evidence)}</span>
        </span>
        <span className="relative h-3 rounded bg-track max-sm:order-last max-sm:col-span-2" aria-hidden="true">
          <span className="flex h-full overflow-hidden rounded">
            {SOURCES.map(({ id, proven, unproven }) => (
              <span key={id} className={score.proven ? proven : unproven} style={{ width: `${score[id]}%` }} />
            ))}
          </span>
          <span className="absolute -top-1 left-1/2 -ml-px h-5 w-0.5 bg-ink" />
        </span>
        <span
          className={`inline-flex items-center justify-end gap-2 text-[32px] leading-none font-semibold tracking-[-0.035em] ${tone}`}
        >
          <StatusIcon proven={score.proven} size={20} />
          <span className="sr-only">{score.proven ? "Proven, " : "Needs proof, "}</span>
          {score.total}
        </span>
      </summary>
      <div className="grid gap-5 bg-stone px-[clamp(20px,2.8vw,40px)] py-5 text-base sm:grid-cols-2 xl:grid-cols-4">
        {SOURCES.map(({ id, name }) => {
          const items = score.evidence.filter((item) => item.source === id);
          return (
            <div key={id} className="min-w-0">
              <h3 className="font-semibold">
                {name} <span className="font-normal text-mute">{`${score[id]} of ${most[id] ?? 0} points`}</span>
              </h3>
              {id === "leetcode" && <p className="mt-1 text-mute">Not counted yet.</p>}
              {id === "quiz" && !items.length && (
                <Link href={`/quizzes?skill=${encodeURIComponent(score.skill)}`} className="mt-1 inline-block font-semibold underline underline-offset-4">
                  Take the quiz
                </Link>
              )}
              {(id === "github" || id === "cv") && !items.length && <p className="mt-1 text-mute">Nothing found for this skill.</p>}
              {id === "github" && score.private_points > 0 && (
                <p className="mt-1 text-mute">{score.private_points} of these points come from private projects. Companies see only this number.</p>
              )}
              <ul className="mt-2 flex flex-col gap-2">
                {items.map((item, index) => (
                  <li key={index} className="[overflow-wrap:anywhere]">
                    {item.title}
                    {item.private && <span className="text-mute"> (private)</span>}
                    <span className="block text-mute">
                      {item.detail}
                      {item.worked_at && `, updated ${date.format(new Date(item.worked_at))}`}
                      {`: ${item.points} points`}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </details>
  );
}
