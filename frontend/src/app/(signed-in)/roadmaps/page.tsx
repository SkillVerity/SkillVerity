import type { Metadata } from "next";
import Link from "next/link";
import { RoadmapMaker } from "@/components/app/roadmap-maker";
import { RoadmapMap } from "@/components/app/roadmap-map";
import { RoadmapPlan } from "@/components/app/roadmap-plan";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, choiceLink } from "@/components/app/ui";
import { api, requireMeWith, type Roadmap, type Roadmaps } from "@/lib/api";
import { longDate } from "@/lib/sources";

export const metadata: Metadata = { title: "Roadmaps" };

const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? "" : "s"}`;

/** Counts from the level where the student starts. */
function progress({ levels, hours_a_week, start }: Roadmap) {
  const topics = levels.filter((level) => !level.before_start).flatMap((level) => level.topics);
  const left = topics.filter((topic) => !topic.done);
  if (!left.length) return `All ${topics.length} parts done.`;
  const hours = left.reduce((sum, topic) => sum + topic.hours, 0);
  const weeks = Math.ceil(hours / hours_a_week);
  return `You start at the ${start} level. ${topics.length - left.length} of ${topics.length} parts done, ${plural(hours, "hour")} left. About ${plural(weeks, "week")} at ${hours_a_week} hours a week.`;
}

export default async function RoadmapsPage({ searchParams }: PageProps<"/roadmaps">) {
  const [me, { wanted, others, roadmaps, links_checked_at }] = await requireMeWith("student", api<Roadmaps>("/me/roadmaps"));
  const asked = (await searchParams).skill;
  const open = roadmaps.find((item) => item.skill === asked) ?? (asked ? undefined : roadmaps.at(-1));
  // A link from a job or from Home can name a skill that has no roadmap yet.
  const picked = open?.skill ?? [...wanted.map((item) => item.skill), ...others].find((name) => name === asked);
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
        hours={open?.hours_a_week ?? 6}
        level={open && open.start !== open.suggested ? open.start : undefined}
      />

      {!open && !roadmaps.length && (
        <Panel className="mt-6 px-[clamp(20px,2.8vw,40px)] py-7">
          <PanelTitle>No roadmap yet</PanelTitle>
          <p className="mt-2 text-mute">Choose a skill above. You will see what to learn, in order, from basic to advanced, with free documentation, articles, videos and a project for each level.</p>
        </Panel>
      )}

      {roadmaps.length > 0 && (
        <section id="roadmap" className="scroll-mt-4 pt-10" aria-label={open ? `${open.skill} roadmap` : "Your roadmaps"}>
          <div className="mb-5 flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
            <div>
              <h2 className="text-[clamp(28px,2.7vw,38px)] leading-[1.1] font-semibold tracking-[-0.03em]">
                {open ? `${open.skill} roadmap` : "Your roadmaps"}
              </h2>
              {open && (
                <p className="mt-2 text-mute" role="status">
                  {job && `Asked for by ${job}. `}
                  {progress(open)}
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
              <RoadmapPlan roadmap={open} />
              <RoadmapMap key={open.skill + open.start} roadmap={open} checked={links_checked_at && longDate.format(new Date(links_checked_at))} />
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
