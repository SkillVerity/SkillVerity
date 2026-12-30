import type { Metadata } from "next";
import Link from "next/link";
import { AppPage } from "@/components/app/app-page";
import { LogList } from "@/components/app/log-list";
import { Panel, PanelTitle } from "@/components/app/ui";
import { api, requireMe, type AdminHome } from "@/lib/api";
import { dayOf, timeOf } from "@/lib/hiring";
import { sourceName } from "@/lib/sources";

export const metadata: Metadata = { title: "Admin" };

const PAD = "px-[clamp(20px,2.1vw,30px)]";
const MORE = "text-base font-semibold underline underline-offset-4";

export default async function AdminHomePage() {
  const me = await requireMe("admin");
  const home = await api<AdminHome>("/admin/home");
  const waiting = [
    {
      count: home.companies_waiting,
      title: "Companies to check",
      detail: home.oldest_since ? `${home.oldest_company} has waited since ${dayOf(home.oldest_since).toLowerCase()}` : "Nobody is waiting",
      href: "/admin/companies?show=pending",
    },
    { count: home.repeats, title: "Job ads that may be repeats", detail: "Decide if two ads are the same job", href: "/admin/sources#repeats" },
    {
      count: home.problems.length,
      title: "Sources with a problem",
      detail: home.problems.length ? home.problems.map((item) => sourceName(item.source)).join(", ") : "Every source works",
      href: "/admin/sources",
    },
  ];
  const total = waiting.reduce((sum, item) => sum + item.count, 0);

  return (
    <AppPage
      name={me.full_name}
      title={`Hello, ${me.full_name.split(" ")[0]}`}
      intro={total ? `${total} ${total === 1 ? "thing needs" : "things need"} your decision.` : "Nothing needs your decision right now."}
      area="admin"
    >
      <div className="flex flex-col gap-6">
        <div className="grid overflow-hidden rounded-2xl border border-line bg-white lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
          <section>
            <div className={`${PAD} py-5`}>
              <PanelTitle>Waiting for you</PanelTitle>
            </div>
            {waiting.map(({ count, title, detail, href }) => (
              <Link key={title} href={href} className={`${PAD} flex items-center gap-6 border-t border-line py-4 -outline-offset-4 hover:bg-[#fafafb]`}>
                <b className="w-12 flex-none text-[32px] leading-none font-semibold tracking-[-0.03em]">{count}</b>
                <span className="min-w-0 flex-1">
                  <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{title}</span>
                  <span className="block text-base text-mute">{detail}</span>
                </span>
                <span aria-hidden="true">→</span>
              </Link>
            ))}
          </section>
          <Students total={home.students} weeks={home.weeks} />
        </div>
        <Panel className="grid overflow-hidden lg:grid-cols-2">
          <Steps home={home} />
          <section className="border-line max-lg:border-t lg:border-l">
            <div className={`${PAD} flex items-baseline justify-between gap-4 py-5`}>
              <PanelTitle>Automatic work</PanelTitle>
              <Link href="/admin/sources" className={MORE}>
                All sources
              </Link>
            </div>
            <ul>
              {home.sources
                .filter((item) => item.finished_at)
                .sort((a, b) => b.finished_at!.localeCompare(a.finished_at!))
                .slice(0, 6)
                .map((item) => (
                  <li key={item.source} className={`${PAD} flex items-center gap-5 border-t border-line py-3`}>
                    <span className="w-24 flex-none text-base text-mute">
                      {dayOf(item.finished_at!)} {timeOf(item.finished_at!)}
                    </span>
                    <span className="min-w-0">
                      <span className="block font-semibold first-letter:uppercase">{sourceName(item.source)}</span>
                      <span className={`block text-base ${item.problem ? "text-red" : "text-mute"}`}>{item.problem ?? `${item.found} found`}</span>
                    </span>
                  </li>
                ))}
            </ul>
            {!home.sources.some((item) => item.finished_at) && <p className={`${PAD} border-t border-line py-5 text-mute`}>No source was read yet.</p>}
          </section>
        </Panel>
        <Panel className="overflow-hidden">
          <div className={`${PAD} flex items-baseline justify-between gap-4 py-5`}>
            <PanelTitle>Latest activity</PanelTitle>
            <Link href="/admin/activity" className={MORE}>
              All activity
            </Link>
          </div>
          <LogList rows={home.activity} />
        </Panel>
      </div>
    </AppPage>
  );
}

function Students({ total, weeks }: { total: number; weeks: number[] }) {
  const highest = Math.max(...weeks, 1);
  const thisWeek = weeks[weeks.length - 1]!;
  const lastWeek = weeks[weeks.length - 2]!;
  return (
    <section className={`${PAD} flex flex-col bg-forest py-6 text-white`}>
      <p className="flex items-end gap-4">
        <b className="text-[88px] leading-[0.8] font-semibold tracking-[-0.05em]">{total}</b>
        <span className="leading-snug">
          <span className="block font-semibold">{total === 1 ? "student" : "students"}</span>
          {thisWeek} this week, {lastWeek} last week
        </span>
      </p>
      <h2 className="mt-7 font-semibold">New students in the last 12 weeks</h2>
      <ul className="mt-auto flex h-52 items-end gap-1.5 pt-6">
        {weeks.map((count, index) => {
          const last = index === weeks.length - 1;
          const ago = weeks.length - 1 - index;
          return (
            <li key={index} className="flex h-full flex-1 flex-col justify-end text-center text-base">
              <span className="sr-only">{ago === 0 ? "This week" : `${ago} weeks ago`}: </span>
              {count > 0 && <span className={last ? "font-semibold" : ""}>{count}</span>}
              <span className={`mt-1 block rounded-t ${last ? "bg-[#d9ece1]" : "bg-[#6b9583]"}`} style={{ height: `${Math.max((count / highest) * 80, 1)}%` }} />
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/** How far students get, from the first step to the last. */
function Steps({ home }: { home: AdminHome }) {
  const steps = [
    { name: "Signed up", count: home.students },
    { name: "Connected GitHub", count: home.connected },
    { name: "Proved a skill", count: home.proved },
    { name: "Applied for a job here", count: home.applied },
    { name: "Shortlisted", count: home.shortlisted },
  ];
  return (
    <section>
      <div className={`${PAD} flex items-baseline justify-between gap-4 py-5`}>
        <PanelTitle>From sign-up to shortlist</PanelTitle>
        <span className="text-base text-mute">Students</span>
      </div>
      <ul>
        {steps.map(({ name, count }) => (
          <li key={name} className={`${PAD} grid min-h-17 grid-cols-[minmax(0,5fr)_minmax(0,7fr)_48px] items-center gap-4 border-t border-line`}>
            {name}
            <span className="block h-5 rounded-r bg-forest" style={{ width: `${home.students ? (count / home.students) * 100 : 0}%` }} aria-hidden="true" />
            <b className="text-right font-semibold">{count}</b>
          </li>
        ))}
      </ul>
    </section>
  );
}
