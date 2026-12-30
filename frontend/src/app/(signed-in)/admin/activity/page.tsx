import type { Metadata } from "next";
import Link from "next/link";
import { AppPage } from "@/components/app/app-page";
import { LogList } from "@/components/app/log-list";
import { choiceLink, Panel, smallButton } from "@/components/app/ui";
import { api, requireMe, type LogRow } from "@/lib/api";
import { dayOf } from "@/lib/hiring";

export const metadata: Metadata = { title: "Activity" };

const GROUPS = [
  { id: "", name: "All" },
  { id: "admins", name: "Admins" },
  { id: "companies", name: "Companies" },
  { id: "students", name: "Students" },
];
const ON_A_PAGE = 50;

/** Puts the entries under the day they happened on. They stay in the same order. */
function byDay(rows: LogRow[]) {
  const days: { name: string; rows: LogRow[] }[] = [];
  for (const row of rows) {
    const name = dayOf(row.at);
    const last = days[days.length - 1];
    if (last?.name === name) last.rows.push(row);
    else days.push({ name, rows: [row] });
  }
  return days;
}

export default async function ActivityPage({ searchParams }: PageProps<"/admin/activity">) {
  const me = await requireMe("admin");
  const params = await searchParams;
  const group = GROUPS.find((item) => item.id === params.group)?.id ?? "";
  const query = new URLSearchParams({ group });
  if (/^\d{1,15}$/.test(String(params.before))) query.set("before", String(params.before));
  const rows = await api<LogRow[]>(`/admin/activity?${query}`);

  return (
    <AppPage
      name={me.full_name}
      title="Activity"
      intro="Who did what, and why. Entries cannot be changed here. Students are not named, because what they do is private."
      area="admin"
      aside={
        <nav aria-label="Whose activity" className="flex flex-wrap gap-2">
          {GROUPS.map(({ id, name }) => (
            <Link key={name} href={`/admin/activity?group=${id}`} aria-current={id === group ? "page" : undefined} className={choiceLink}>
              {name}
            </Link>
          ))}
        </nav>
      }
    >
      <Panel className="overflow-hidden">
        {byDay(rows).map(({ name, rows: entries }) => (
          <section key={name} className="border-line not-first:border-t">
            <h2 className="px-[clamp(20px,2.1vw,30px)] pt-6 pb-3 text-xl font-semibold tracking-[-0.01em]">{name}</h2>
            <LogList rows={entries} />
          </section>
        ))}
        {!rows.length && <p className="px-[clamp(20px,2.1vw,30px)] py-6 text-mute">Nothing happened here yet.</p>}
      </Panel>
      {rows.length === ON_A_PAGE && (
        <Link href={`/admin/activity?group=${group}&before=${rows[rows.length - 1]!.id}`} className={`${smallButton} mt-5`}>
          Older activity
        </Link>
      )}
    </AppPage>
  );
}
