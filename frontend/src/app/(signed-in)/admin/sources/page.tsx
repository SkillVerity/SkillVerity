import type { Metadata } from "next";
import { SourceControls } from "@/components/app/admin-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, primaryButton, secondaryButton } from "@/components/app/ui";
import { decideRepeat } from "@/lib/admin-actions";
import { api, requireMeWith, type JobSource, type Repeat } from "@/lib/api";
import { dayOf, timeOf } from "@/lib/hiring";
import { longDate, sourceName } from "@/lib/sources";

export const metadata: Metadata = { title: "Job sources" };

const PAD = "px-[clamp(20px,2.1vw,30px)]";
/** These two are checks of our own, not lists that can be turned off. */
const ALWAYS_ON = ["links", "github-trends"];

function sourceStatus({ ready, finished_at, shown, problem, paused }: JobSource) {
  if (paused) return `Turned off. ${shown} still open`;
  if (!ready) return "Waiting for its key in the .env file";
  if (!finished_at) return "Not read yet";
  return `${problem ?? `${shown} open now`}. Read ${dayOf(finished_at).toLowerCase()} at ${timeOf(finished_at)}`.replace("..", ".");
}

export default async function SourcesPage() {
  const [me, [sources, days, repeats]] = await requireMeWith(
    "admin",
    Promise.all([
      api<JobSource[]>("/admin/sources"),
      api<Record<string, number>>("/admin/jobs-by-day"),
      api<Repeat[]>("/admin/repeats"),
    ]),
  );
  const lists = sources.filter((item) => !ALWAYS_ON.includes(item.source));
  const checks = sources.filter((item) => ALWAYS_ON.includes(item.source));

  return (
    <AppPage name={me.full_name} title="Job sources" intro="Where jobs and opportunities come from. The API reads each source by itself." area="admin">
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <div className="flex min-w-0 flex-col gap-6">
          <JobsByDay days={days} />
          <Panel className="overflow-hidden">
            <div id="repeats" className={`${PAD} flex scroll-mt-4 items-baseline justify-between gap-4 py-5`}>
              <PanelTitle>Same job, or two jobs?</PanelTitle>
              <span className="text-base text-mute">{repeats.length} to check</span>
            </div>
            {repeats[0] ? <RepeatCheck repeat={repeats[0]} /> : <p className={`${PAD} border-t border-line py-5 text-mute`}>No two open ads look alike right now.</p>}
          </Panel>
        </div>
        <Panel className="overflow-hidden">
          <div className={`${PAD} py-5`}>
            <PanelTitle>Sources</PanelTitle>
            <p className="mt-1 text-base text-mute">Turning one off stops new entries. What is open now stays until it ends.</p>
          </div>
          <ul>
            {lists.map((item) => (
              <li key={item.source} className={`${PAD} flex items-center justify-between gap-4 border-t border-line py-3`}>
                <span className="min-w-0 [overflow-wrap:anywhere]">
                  <span className="block text-xl leading-snug font-semibold tracking-[-0.01em] first-letter:uppercase">{sourceName(item.source)}</span>
                  <span className={`block text-base ${item.problem ? "text-red" : "text-mute"}`}>{sourceStatus(item)}</span>
                </span>
                {item.ready && <SourceControls source={item.source} name={sourceName(item.source)} paused={item.paused} />}
              </li>
            ))}
            {checks.map((item) => (
              <li key={item.source} className={`${PAD} border-t border-line py-3 [overflow-wrap:anywhere]`}>
                <span className="block font-semibold">{sourceName(item.source)}</span>
                <span className={`block text-base ${item.problem ? "text-red" : "text-mute"}`}>
                  {item.problem ?? (item.finished_at ? `${item.found} checked. Read ${dayOf(item.finished_at).toLowerCase()}` : "Not read yet")}
                </span>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </AppPage>
  );
}

function JobsByDay({ days }: { days: Record<string, number> }) {
  const entries = Object.entries(days);
  const highest = Math.max(...Object.values(days), 1);
  const total = Object.values(days).reduce((sum, count) => sum + count, 0);
  const first = entries[0]![0];
  return (
    <section className={`${PAD} rounded-2xl bg-forest py-6 text-white`}>
      <h2 className="text-[clamp(26px,2.4vw,34px)] leading-tight font-semibold tracking-[-0.03em]">Open jobs by the day they were posted</h2>
      <p className="mt-1">{total ? `${total} in the last 30 days, and ${highest} on the busiest day.` : "None in the last 30 days."}</p>
      <ul className="mt-8 flex h-64 items-end gap-1">
        {entries.map(([day, count]) => (
          <li key={day} title={`${longDate.format(new Date(day))}: ${count}`} className="flex h-full flex-1 flex-col justify-end">
            <span className="sr-only">
              {longDate.format(new Date(day))}: {count}
            </span>
            <span className="block rounded-t bg-[#d9ece1]" style={{ height: `${Math.max((count / highest) * 100, 0.5)}%` }} />
          </li>
        ))}
      </ul>
      <p className="mt-2 flex justify-between text-base">
        <span>{longDate.format(new Date(first))}</span>
        <span>Today</span>
      </p>
    </section>
  );
}

function RepeatCheck({ repeat: { first, second } }: { repeat: Repeat }) {
  const rows = [
    ["Source", sourceName(first.source), sourceName(second.source)],
    ["Job", first.title, second.title],
    ["Company", first.company_name, second.company_name],
    ["Place", first.place, second.place],
    ["Skills", first.required_skills.join(", "), second.required_skills.join(", ")],
    ["Posted", dayOf(first.posted_at), dayOf(second.posted_at)],
  ] as const;
  return (
    <>
      <div className="relative overflow-x-auto border-t border-line">
        <table className="w-full min-w-[480px] text-left">
          <tbody>
            {rows.map(([name, one, two]) => {
              const tone = one === two || name === "Source" ? "" : "bg-peach";
              return (
                <tr key={name} className="border-b border-line">
                  <th scope="row" className={`${PAD} w-32 py-3.5 font-normal text-mute`}>
                    {name}
                  </th>
                  <td className={`border-l border-line px-4 py-3.5 ${tone}`}>{one}</td>
                  <td className={`border-l border-line px-4 py-3.5 ${tone}`}>{two}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <form action={decideRepeat} className={`${PAD} py-6`}>
        <input type="hidden" name="first" value={first.id} />
        <input type="hidden" name="second" value={second.id} />
        <p className="mb-4">The shaded lines are different. If it is the same job, students see it once.</p>
        <div className="flex flex-wrap gap-3">
          <button name="same" value="yes" className={primaryButton}>
            Same job, keep one
          </button>
          <button name="same" value="no" className={secondaryButton}>
            Two different jobs
          </button>
        </div>
      </form>
    </>
  );
}
