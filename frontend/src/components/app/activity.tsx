import { Panel } from "@/components/app/ui";
import type { Evaluations } from "@/lib/api";

type Item = NonNullable<Evaluations["scored"]>["activity"][number];

const DAYS = 28;
const DAY = 86_400_000;
const label = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", timeZone: "UTC" });

/** Commits on each of the last four weeks before the evaluation. */
export function Activity({ items, until, username }: { items: Item[]; until: string; username: string | null }) {
  const last = new Date(new Date(until).toLocaleDateString("en-CA", { timeZone: "Asia/Karachi" })).getTime();
  const days = Array.from({ length: DAYS }, (_, index) => new Date(last - (DAYS - 1 - index) * DAY));
  const counts = new Map<string, number>();
  for (const { day, commits } of items) counts.set(day, (counts.get(day) ?? 0) + commits);
  const total = [...counts.values()].reduce((sum, count) => sum + count, 0);

  return (
    <Panel className="px-[clamp(20px,2.8vw,40px)] py-8">
      <h2 className="text-[clamp(28px,2.6vw,38px)] leading-[1.1] font-semibold tracking-[-0.03em]">Activity</h2>
      <p className="mt-2 text-mute">
        {label.format(days[0])} to {label.format(days[DAYS - 1])}, from your last check. New commits show here after your next check.
      </p>
      <div className="mt-7 grid items-center gap-x-6 gap-y-3 lg:grid-cols-[142px_minmax(0,1fr)]">
        <p>
          <b className="block text-base font-semibold">GitHub</b>
          <span className="text-base text-mute">
            {total} {total === 1 ? "commit" : "commits"}
          </span>
        </p>
        <div aria-hidden="true">
          <div className="grid grid-cols-14 gap-1 sm:grid-cols-28">
            {days.map((day) => {
              const count = counts.get(day.toISOString().slice(0, 10)) ?? 0;
              const tone = !count
                ? "bg-track"
                : count > 3
                  ? "bg-[#343a38] text-white"
                  : count > 1
                    ? "bg-[#6a706e] text-white"
                    : "bg-[#c8cccb]";
              return (
                <span
                  key={day.getTime()}
                  className={`flex h-11 items-center justify-center rounded text-base font-semibold ${tone}`}
                >
                  {count || ""}
                </span>
              );
            })}
          </div>
          <div className="mt-2 flex justify-between text-base text-mute">
            <span>{label.format(days[0])}</span>
            <span>{label.format(days[DAYS - 1])}</span>
          </div>
        </div>
      </div>
      {items.length ? (
        <ul className="mt-6 grid gap-x-16 lg:grid-cols-2">
          {items.slice(0, 6).map((item) => (
            <li key={item.day + item.repository} className="flex flex-wrap items-baseline gap-x-6 border-t border-line py-4">
              <span className="w-28 text-base text-mute">{label.format(new Date(item.day))}</span>
              <span className="min-w-0 flex-1 text-xl leading-snug font-semibold tracking-[-0.01em] [overflow-wrap:anywhere]">
                {item.commits} {item.commits === 1 ? "commit" : "commits"} to {item.repository}
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-6 border-t border-line pt-4 text-mute">{`We saw no commits by ${username ?? "you"} on your own projects in these four weeks. Private projects count only if you share them, and projects of other people never do.`}</p>
      )}
    </Panel>
  );
}
