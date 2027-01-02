import type { Metadata } from "next";
import Link from "next/link";
import { RoadmapMaker } from "@/components/app/roadmap-maker";
import { WaitForResult } from "@/components/app/evaluation-forms";
import { PaidCourses, RoadmapMap } from "@/components/app/roadmap-map";
import { RoadmapPlan } from "@/components/app/roadmap-plan";
import { AppPage } from "@/components/app/app-page";
import { AiMark, Panel, PanelTitle, choiceLink } from "@/components/app/ui";
import { api, requireMeWith, type Roadmap, type Roadmaps } from "@/lib/api";
import { longDate } from "@/lib/sources";

export const metadata: Metadata = { title: "Roadmaps" };

const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? "" : "s"}`;

/** Counts from the level where the student starts. */
function progress({ levels, start }: Roadmap) {
  const topics = levels.filter((level) => !level.before_start).flatMap((level) => level.topics);
  const left = topics.filter((topic) => !topic.done);
  if (!left.length) return `All ${topics.length} parts done.`;
  const hours = left.reduce((sum, topic) => sum + topic.hours, 0);
  return `You start at the ${start} level. ${topics.length - left.length} of ${topics.length} parts done, about ${plural(hours, "hour")} left.`;
}

export default async function RoadmapsPage({ searchParams }: PageProps<"/roadmaps">) {
  const [me, { wanted, others, roadmaps, asked: made, ai, links_checked_at }] = await requireMeWith("student", api<Roadmaps>("/me/roadmaps"));
  const { skill: asked, asked: typed } = await searchParams;
  // What AI is making for this student. The newest one counts.
  const making = made.findLast((item) => item.asked === String(typed ?? "").toLowerCase());
  const waiting = making && !making.skill ? making : undefined;
  const name = making?.skill ?? asked;
  const open = waiting ? undefined : (roadmaps.find((item) => item.skill === name) ?? (name ? undefined : roadmaps.at(-1)));
  // A link from a job or from Home can name a skill that has no roadmap yet.
  const picked = open?.skill ?? waiting?.asked ?? [...wanted.map((item) => item.skill), ...others].find((item) => item === name);
  const job = open && !open.for_myself && wanted.find((item) => item.skill === open.skill)?.job;
  const groups = [
    { name: "For jobs", items: roadmaps.filter((item) => !item.for_myself) },
    { name: "For myself", items: roadmaps.filter((item) => item.for_myself) },
  ].filter((group) => group.items.length);

  return (
    <AppPage
      name={me.full_name}
      title="Roadmaps"
      intro="From basic to advanced, with topics, projects and free resources. Every roadmap is made from your own scores and projects."
      area="student"
    >
      <RoadmapMaker
        key={picked}
        wanted={wanted.map((item) => item.skill)}
        fromJobs={wanted.some((item) => item.job)}
        others={others}
        picked={picked}
        level={open && open.start !== open.suggested ? open.start : undefined}
        ai={ai}
      />
      {((waiting && !waiting.problem) || open?.links_coming || open?.advice?.making) && <WaitForResult />}
      {waiting && (
        <div id="roadmap" className="scroll-mt-4">
          <Panel className="mt-6 px-[clamp(20px,2.8vw,40px)] py-7">
            <div className="flex items-start justify-between gap-4">
              <PanelTitle>{waiting.problem ? "AI made no roadmap" : `AI is making your roadmap for “${waiting.asked}”`}</PanelTitle>
              <AiMark />
            </div>
            <p className="mt-2 text-pretty" role="status">
              {waiting.problem ?? "It opens here in a few seconds, with levels, topics, subtopics and projects."}
            </p>
          </Panel>
        </div>
      )}

      {!open && !waiting && !roadmaps.length && (
        <Panel className="mt-6 px-[clamp(20px,2.8vw,40px)] py-7">
          <PanelTitle>No roadmap yet</PanelTitle>
          <p className="mt-2 text-mute">Choose a skill above. You will see what to learn, in order, from basic to advanced, with free documentation, articles, videos and a project for each level.</p>
        </Panel>
      )}

      {roadmaps.length > 0 && (
        <section id={waiting ? undefined : "roadmap"} className="scroll-mt-4 pt-10" aria-label={open ? `${open.skill} roadmap` : "Your roadmaps"}>
          <div className="mb-5 flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
            <div>
              <h2 className="text-[clamp(28px,2.7vw,38px)] leading-[1.1] font-semibold tracking-[-0.03em]">
                {open ? `${open.skill} roadmap` : "Your roadmaps"} {open?.by_ai && <AiMark />}
              </h2>
              {open && (
                <p className="mt-2 text-mute" role="status">
                  {job && `Asked for by ${job}. `}
                  {progress(open)}
                </p>
              )}
              {open?.by_ai && (
                <p className="mt-1 text-mute">
                  {open.checked ? "AI made this roadmap, and a person checked it." : "AI made this roadmap. No person has checked it yet, so trust the official documentation when they differ."}
                </p>
              )}
            </div>
            <div className="flex flex-wrap gap-x-7 gap-y-3">
              {groups.map(({ name, items }) => (
                <nav key={name} aria-label={`Roadmaps ${name.toLowerCase()}`} className="flex flex-wrap items-center gap-2">
                  <span className="mr-1 text-base text-mute">{name}</span>
                  {items.map(({ skill }) => (
                    <Link
                      key={skill}
                      href={`/roadmaps?skill=${encodeURIComponent(skill)}`}
                      scroll={false}
                      aria-current={skill === open?.skill ? "page" : undefined}
                      className={choiceLink}
                    >
                      {skill}
                    </Link>
                  ))}
                </nav>
              ))}
            </div>
          </div>
          {open && (
            <>
              <RoadmapPlan roadmap={open} ai={Boolean(ai)} />
              <RoadmapMap key={open.skill + open.start} ai={Boolean(ai)} roadmap={open} checked={links_checked_at && longDate.format(new Date(links_checked_at))} />
              {open.paid.length > 0 && <PaidCourses skill={open.skill} links={open.paid} />}
              {/* Its terms allow only a link to the homepage, and nothing copied from it. */}
              <p className="mt-5 text-base text-mute">
                Want to see maps for whole jobs too? Look at{" "}
                <a href="https://roadmap.sh" target="_blank" rel="noopener" className="underline underline-offset-4">
                  roadmap.sh
                </a>
                .
              </p>
            </>
          )}
        </section>
      )}
    </AppPage>
  );
}
