import Link from "next/link";
import { StatusIcon } from "@/components/icons";
import { Panel, PanelTitle } from "@/components/app/ui";
import type { Match } from "@/lib/api";

/** The skills a job asks for, split into what the student has proven and what is missing. */
export function MatchSkills({ match }: { match: Match }) {
  const groups = [
    { title: "Matched skills", skills: match.skills.filter((skill) => skill.proven), empty: "No skill this job asks for is proven yet." },
    { title: "Missing skills", skills: match.skills.filter((skill) => !skill.proven), empty: "Nothing is missing. You have proven every skill." },
  ];
  return (
    <Panel className="grid overflow-hidden lg:grid-cols-2">
      {groups.map(({ title, skills, empty }, index) => (
        <div key={title} className={index ? "border-line max-lg:border-t lg:border-l" : ""}>
          <div className="px-5 py-5 sm:px-8">
            <PanelTitle>
              {title} <span className="font-normal text-mute">{skills.length}</span>
            </PanelTitle>
          </div>
          {skills.map(({ skill, required, score, proven }) => (
            <div
              key={skill}
              className={`flex items-center justify-between gap-4 border-t border-line px-5 py-3 sm:px-8 ${proven ? "" : "bg-peach"}`}
            >
              <span>
                <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{skill}</span>
                <span className="block text-base text-mute">{required ? "Required" : "Preferred"}</span>
              </span>
              {!proven && (
                <Link
                  href={`/roadmaps?skill=${encodeURIComponent(skill)}`}
                  aria-label={`Roadmap for ${skill}`}
                  className="ml-auto inline-flex min-h-11 items-center text-base font-semibold underline underline-offset-4"
                >
                  Roadmap
                </Link>
              )}
              <span
                className={`inline-flex items-center gap-2 text-2xl leading-none font-semibold tracking-[-0.02em] ${proven ? "text-green" : "text-amber"}`}
              >
                <StatusIcon proven={proven} size={20} />
                {score}
              </span>
            </div>
          ))}
          {!skills.length && <p className="border-t border-line px-5 py-4 text-mute sm:px-8">{empty}</p>}
        </div>
      ))}
    </Panel>
  );
}

export function MatchSum({ match }: { match: Match }) {
  return (
    <div>
      <PanelTitle>How the {match.percent}% adds up</PanelTitle>
      <dl className="mt-3">
        {match.parts.map(({ name, reason, points, max }) => (
          <div
            key={name}
            className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 border-t border-line py-3 sm:grid-cols-[160px_minmax(0,1fr)_auto]"
          >
            <dt className="font-semibold">{name}</dt>
            <dd className="text-mute max-sm:order-last max-sm:col-span-2">{reason}</dd>
            <dd className="whitespace-nowrap">
              <b className="font-semibold">{points}</b> of {max}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
