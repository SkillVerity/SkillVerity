import type { Metadata } from "next";
import Link from "next/link";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, primaryButton, secondaryButton, smallButton } from "@/components/app/ui";
import { api, requireMe, type Update } from "@/lib/api";
import { dayOf } from "@/lib/hiring";
import { markUpdatesRead } from "@/lib/learning-actions";

export const metadata: Metadata = { title: "Updates" };

const TOLD: Record<string, { title: (company: string) => string; next: string; action: string }> = {
  invited: { title: (company) => `${company} invited you to an interview`, next: "Answer when you can.", action: "Answer" },
  shortlisted: { title: (company) => `${company} shortlisted you`, next: "You have nothing to do yet.", action: "See application" },
  hired: { title: (company) => `${company} hired you`, next: "Well done.", action: "See application" },
  not_selected: { title: (company) => `${company} did not select you`, next: "Your scores can still fit other jobs.", action: "See application" },
};

type Words = { title: string; detail: string; action: string; href: string };

/** The sentence for a check of the student's work. */
function scoreWords({ changes, first }: Update): Words {
  const link = { action: "See the points", href: "/profile" };
  const top = changes[0]; // The API sends the biggest change first.
  if (first) {
    const skills = changes.length === 1 ? "skill" : "skills";
    return {
      title: `Your first scores: ${changes.length} ${skills}`,
      detail: top ? `${top.skill} is the highest, with ${top.now}.` : "We found no skills yet.",
      ...link,
    };
  }
  if (!top) return { title: "Your scores stayed the same", detail: "We checked your work again.", ...link };

  const others = changes.length - 1;
  let detail = `It was ${top.before}.`;
  if (others === 1) detail += " 1 other skill changed too.";
  if (others > 1) detail += ` ${others} other skills changed too.`;
  const direction = top.now > top.before ? "up" : "down";
  return { title: `${top.skill} went ${direction} to ${top.now}`, detail, ...link };
}

/** What an update says, and where its button goes. */
function words(update: Update): Words {
  if (update.kind === "scores") return scoreWords(update);
  const { company, job_title, place } = update;
  const job = place ? `${job_title}, ${place}` : job_title;
  if (update.kind === "invite") {
    return {
      title: `${company} asks you to apply`,
      detail: `${job}. They found you by your scores.`,
      action: "See the job",
      href: `/jobs/${update.job_id}`,
    };
  }
  const told = TOLD[update.decision!]!;
  return { title: told.title(company), detail: `${job}. ${told.next}`, action: told.action, href: "/jobs/applications" };
}

const WEEK = 7 * 86_400_000;

function groupName(update: Update, now: number) {
  const day = dayOf(update.at);
  if (day === "Today" || day === "Yesterday") return day;
  const age = now - new Date(update.at).getTime();
  return age < WEEK ? "Last 7 days" : "Earlier";
}

/** Puts the updates under "Today", "Yesterday" and so on. They stay in the same order. */
function groupsOf(updates: Update[]) {
  const groups: { name: string; items: Update[] }[] = [];
  const now = new Date().getTime();
  for (const update of updates) {
    const name = groupName(update, now);
    let group = groups.find((item) => item.name === name);
    if (!group) {
      group = { name, items: [] };
      groups.push(group);
    }
    group.items.push(update);
  }
  return groups;
}

export default async function UpdatesPage({ searchParams }: PageProps<"/updates">) {
  const me = await requireMe("student");
  const all = await api<Update[]>("/me/updates");
  const asked = (await searchParams).show;
  const show = asked === "applications" || asked === "scores" ? asked : "all";
  const updates = all.filter((update) => show === "all" || (update.kind === "scores") === (show === "scores"));
  const fresh = me.student!.new_updates;

  return (
    <AppPage
      name={me.full_name}
      title="Updates"
      intro={fresh ? `${fresh} new ${fresh === 1 ? "update" : "updates"}.` : "You have seen everything."}
      area="student"
      aside={
        fresh > 0 && (
          <form action={markUpdatesRead}>
            <button className={secondaryButton}>Mark all as read</button>
          </form>
        )
      }
      tabs={[
        { label: "All", href: "/updates", current: show === "all" },
        { label: "Applications", href: "/updates?show=applications", current: show === "applications" },
        { label: "Scores", href: "/updates?show=scores", current: show === "scores" },
      ]}
    >
      {updates.length ? (
        groupsOf(updates).map(({ name, items }) => (
          <section key={name} className="grid gap-x-8 gap-y-4 border-line py-7 first:pt-1 not-first:border-t lg:grid-cols-[215px_minmax(0,1fr)]">
            <PanelTitle>{name}</PanelTitle>
            <Panel className="overflow-hidden">
              <ul>
                {items.map((update) => {
                  const { title, detail, action, href } = words(update);
                  const urgent = update.new && update.decision === "invited";
                  return (
                    <li
                      key={`${update.kind}${update.at}`}
                      className="flex flex-wrap items-center gap-x-5 gap-y-3 border-line px-[clamp(20px,2.1vw,30px)] py-4 not-first:border-t"
                    >
                      <span className={`size-2.5 flex-none rounded-full ${update.new ? "bg-orange" : "max-sm:hidden"}`}>
                        {update.new && <span className="sr-only">New</span>}
                      </span>
                      <span className="min-w-0 flex-[1_1_240px] [overflow-wrap:anywhere]">
                        <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{title}</span>
                        <span className="block text-base text-mute">{detail}</span>
                      </span>
                      <Link href={href} className={urgent ? `${primaryButton} min-h-11! px-4! text-base` : smallButton}>
                        {action}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </Panel>
          </section>
        ))
      ) : (
        <Panel className="px-[clamp(20px,2.8vw,40px)] py-7">
          <PanelTitle>Nothing here yet</PanelTitle>
          <p className="mt-2 text-mute">When a company decides about an application, or your scores change, you see it here.</p>
        </Panel>
      )}
    </AppPage>
  );
}
