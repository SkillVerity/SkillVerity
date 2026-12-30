import type { Metadata } from "next";
import Link from "next/link";
import { AppPage } from "@/components/app/app-page";
import { Panel, primaryButton } from "@/components/app/ui";
import { api, requireMe, type Opportunity } from "@/lib/api";
import { shortDate, sourceName } from "@/lib/sources";

export const metadata: Metadata = { title: "Opportunities" };

const DAY = 86_400_000;
const WEEKS = 12;
const PAD = "px-[clamp(20px,2.1vw,30px)]";

export default async function AdminOpportunitiesPage() {
  const me = await requireMe("admin");
  const items = await api<Opportunity[]>("/admin/opportunities");
  const start = new Date().getTime();
  const end = start + WEEKS * 7 * DAY;
  /** Where a day is on the time line, in percent from the left. */
  const place = (date: string) => Math.min(Math.max(((new Date(date).getTime() - start) / (end - start)) * 100, 0), 100);
  const marks = [0, 4, 8].map((week) => ({ week, date: new Date(start + week * 7 * DAY) }));

  return (
    <AppPage
      name={me.full_name}
      title="Opportunities"
      intro={`${items.length} open to students. You can change the ones an admin added. The others follow their source.`}
      area="admin"
      aside={
        <Link href="/admin/opportunities/new" className={primaryButton}>
          Add opportunity
        </Link>
      }
    >
      <Panel className="overflow-hidden">
        <div className={`${PAD} grid grid-cols-[minmax(0,1fr)_96px] gap-4 border-b border-line py-3 text-base text-mute md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)_190px]`}>
          <span>Opportunity</span>
          <span className="relative h-6 max-md:hidden" aria-hidden="true">
            {marks.map(({ week, date }) => (
              <span key={week} className="absolute" style={{ left: `${(week / WEEKS) * 100}%` }}>
                {week ? shortDate.format(date) : "Today"}
              </span>
            ))}
          </span>
          <span className="text-right">Closes</span>
        </div>
        <ul>
          {items.map((item) => {
            // Something that has not opened yet starts further to the right.
            const from = item.starts_at && item.starts_at !== item.closes_at ? place(item.starts_at) : 0;
            const to = item.closes_at ? place(item.closes_at) : 100;
            return (
              <li key={item.id} className={`${PAD} grid grid-cols-[minmax(0,1fr)_96px] items-center gap-4 border-line py-3 not-first:border-t md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)_190px]`}>
                <span className="min-w-0 [overflow-wrap:anywhere]">
                  <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{item.title}</span>
                  <span className="block text-base text-mute first-letter:uppercase">
                    {item.kind}, {item.place}. {item.source === "admin" ? "Added by an admin" : `From ${sourceName(item.source)}`}
                  </span>
                </span>
                <span className="relative h-5 max-md:hidden" aria-hidden="true">
                  <span className={`absolute inset-y-0 rounded ${item.closes_at ? "bg-[#a9c6b8]" : "bg-track"}`} style={{ left: `${from}%`, width: `${Math.max(to - from, 0.8)}%` }} />
                </span>
                <span className="flex flex-col items-end gap-1 text-right">
                  <span className="font-semibold">{item.closes_at ? shortDate.format(new Date(item.closes_at)) : "No date"}</span>
                  {item.source === "admin" && (
                    <Link href={`/admin/opportunities/${item.id}`} aria-label={`Edit ${item.title}`} className="text-base font-semibold underline underline-offset-4">
                      Edit
                    </Link>
                  )}
                </span>
              </li>
            );
          })}
        </ul>
        {!items.length && <p className={`${PAD} py-6 text-mute`}>Nothing is open right now.</p>}
      </Panel>
    </AppPage>
  );
}
