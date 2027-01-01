import Link from "next/link";
import { Panel, PanelTitle } from "@/components/app/ui";
import { AlertIcon, TickIcon } from "@/components/icons";
import type { Roadmap } from "@/lib/api";

/** Why the roadmap looks like this for this student, and what to know before it starts. */
export function RoadmapPlan({ roadmap }: { roadmap: Roadmap }) {
  const { why, needs } = roadmap;
  return (
    <Panel className="mb-6 grid gap-x-10 gap-y-6 px-[clamp(20px,2.8vw,40px)] py-6 lg:grid-cols-2">
      <div>
        <PanelTitle>Why it starts there</PanelTitle>
        {why.map((reason) => (
          <p key={reason} className="mt-2 text-pretty">
            {reason}
          </p>
        ))}
      </div>
      <div>
        <PanelTitle>Before you start</PanelTitle>
        {needs.length ? (
          <ul className="mt-2">
            {needs.map(({ skill, level, score, ready }) => (
              <li key={skill} className="flex items-center gap-3 py-1.5">
                <span className={ready ? "text-green" : "text-amber"}>{ready ? <TickIcon /> : <AlertIcon />}</span>
                <span>
                  <b className="font-semibold">{skill}</b>, {level} level.{" "}
                  {ready ? `You are ready, with a score of ${score}.` : `Your score is ${score}.`}{" "}
                  {!ready && (
                    <Link href={`/roadmaps?skill=${encodeURIComponent(skill)}`} className="font-semibold underline underline-offset-4">
                      Learn {skill} first
                    </Link>
                  )}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-2">You need nothing else. Start with the first topic.</p>
        )}
      </div>
    </Panel>
  );
}
