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

function words(update: Update) {
  const { kind, company, job_title, place, changes, first } = update;
  const job = [job_title, place].filter(Boolean).join(", ");
  if (kind === "invite") {
    return { title: `${company} asks you to apply`, detail: `${job}. They found you by your scores.`, action: "See the job", href: `/jobs/${update.job_id}` };
  }
  if (kind === "decision") {
    const { title, next, action } = TOLD[update.decision!]!;
    return { title: title(company), detail: `${job}. ${next}`, action, href: "/jobs/applications" };
  }
  const top = changes[0];
  const more = changes.length - 1;
  const others = more > 0 ? ` ${more} other ${more === 1 ? "skill" : "skills"} changed too.` : "";
  return {
    title: first
      ? `Your first scores: ${changes.length} ${changes.length === 1 ? "skill" : "skills"}`
      : top
        ? `${top.skill} went ${top.now > top.before ? "up" : "down"} to ${top.now}`
        : "Your scores stayed the same",
    detail: first ? `${top ? `${top.skill} is the highest, with ${top.now}.` : "We found no skills yet."}` : top ? `It was ${top.before}.${others}` : "We checked your work again.",
    action: "See the points",
    href: "/profile",
  };
}

const WEEK = 7 * 86_400_000;

function groupsOf(updates: Update[]) {
  const groups = new Map<string, Update[]>();
  const now = new Date().getTime();
  for (const update of updates) {
    const day = dayOf(update.at);
    const name = day === "Today" || day === "Yesterday" ? day : now - new Date(update.at).getTime() < WEEK ? "Last 7 days" : "Earlier";
    groups.set(name, [...(groups.get(name) ?? []), update]);
  }
  return [...groups];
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
        groupsOf(updates).map(([name, items]) => (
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
