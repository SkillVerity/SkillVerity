import type { Metadata } from "next";
import Link from "next/link";
import { InterviewForm } from "@/components/app/interview-form";
import { AppPage } from "@/components/app/app-page";
import { Panel, smallButton } from "@/components/app/ui";
import { api, requireCompany, type Candidate, type Interview } from "@/lib/api";
import { momentOf } from "@/lib/hiring";
import { cancelInterview } from "@/lib/hiring-actions";

export const metadata: Metadata = { title: "Interviews" };

const DAY = 86_400_000;
const HOURS = ["09", "10", "11", "12", "13", "14", "15", "16", "17"];
const weekday = new Intl.DateTimeFormat("en-GB", { weekday: "long", timeZone: "UTC" });
const shortWeekday = new Intl.DateTimeFormat("en-GB", { weekday: "short", timeZone: "UTC" });
const dayMonth = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
const iso = (date: Date) => date.toISOString().slice(0, 10);

/** Now in Pakistan, as "2026-12-30T11:20:00" and so on. */
const pakistanNow = () => new Date(Date.now() + 5 * 3_600_000).toISOString();

/** The Monday of the week that holds the given day. */
function mondayOf(day: string) {
  const date = new Date(`${day}T00:00:00Z`);
  return new Date(date.getTime() - ((date.getUTCDay() + 6) % 7) * DAY);
}

export default async function InterviewsPage({ searchParams }: PageProps<"/company/interviews">) {
  const me = await requireCompany();
  const params = await searchParams;
  const now = pakistanNow();
  const asked = String(params.week ?? "");
  const valid = /^\d{4}-\d{2}-\d{2}$/.test(asked) && !Number.isNaN(Date.parse(asked));
  // On a weekend the working week that comes next is more useful.
  const monday = mondayOf(valid ? asked : iso(new Date(new Date(now).getTime() + 2 * DAY)));
  const days = Array.from({ length: 5 }, (_, index) => new Date(monday.getTime() + index * DAY));

  const [interviews, candidates] = await Promise.all([
    api<Interview[]>(`/me/company/interviews?week=${iso(monday)}`),
    api<Candidate[]>("/me/company/candidates"),
  ]);
  const planned = new Map(interviews.map((item) => [new Date(Date.parse(item.starts_at) + 5 * 3_600_000).toISOString().slice(0, 13), item]));
  const past = days.flatMap((day) => HOURS.map((hour) => `${iso(day)}T${hour}`)).filter((slot) => slot <= now.slice(0, 13));
  // Someone who asked for another time stays invited, so they can be chosen again.
  const free = candidates.filter((person) => person.stage === "shortlisted" || (person.stage === "invited" && person.id === params.person));
  const week = (step: number) => `/company/interviews?week=${iso(new Date(monday.getTime() + step * 7 * DAY))}`;
  const count = interviews.length;

  return (
    <AppPage
      name={me.full_name}
      title="Interviews"
      intro={`${count || "No"} ${count === 1 ? "interview" : "interviews"} in this week. Pick a free time to invite someone.`}
      area="employer"
      aside={
        <nav aria-label="Week" className="flex gap-2">
          <Link href={week(-1)} className={smallButton}>
            Earlier
          </Link>
          <Link href={week(1)} className={smallButton}>
            Later
          </Link>
        </nav>
      }
    >
      <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div className="min-w-0">
          <div className="relative overflow-x-auto max-md:hidden">
            <table className="w-full min-w-[640px] table-fixed border-collapse">
              <thead>
                <tr>
                  <th className="w-[72px]">
                    <span className="sr-only">Time</span>
                  </th>
                  {days.map((day) => (
                    <th key={iso(day)} scope="col" className="border-l border-line px-3 py-4 text-left font-normal">
                      <span className="block text-base">{weekday.format(day)}</span>
                      <span className="block text-xl leading-tight font-semibold tracking-[-0.01em]">{dayMonth.format(day)}</span>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {HOURS.map((hour) => (
                  <tr key={hour} className="border-t border-line">
                    <th scope="row" className="px-3 pt-2 text-left align-top text-base font-normal text-mute">
                      {hour}:00
                    </th>
                    {days.map((day) => {
                      const slot = `${iso(day)}T${hour}`;
                      const item = planned.get(slot);
                      const tone = item ? (item.status === "accepted" ? "bg-[#343a38] text-white" : "bg-peach") : past.includes(slot) ? "bg-stone" : "";
                      return (
                        <td key={slot} className={`h-[76px] border-l border-line p-0 text-base ${tone}`}>
                          {item && (
                            <Link href={`/company/candidates/${item.application_id}`} className="flex h-full flex-col justify-center px-3 leading-tight -outline-offset-4">
                              <b className="truncate font-semibold">{item.name}</b>
                              {item.place === "online" ? "Online" : "Our office"}
                            </Link>
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="flex flex-wrap gap-x-5 gap-y-1 border-line px-[clamp(20px,2.1vw,30px)] py-4 text-base text-mute md:border-t">
            <li className="inline-flex items-center gap-2">
              <span className="size-3.5 rounded-[3px] bg-[#343a38]" aria-hidden="true" />
              Accepted
            </li>
            <li className="inline-flex items-center gap-2">
              <span className="size-3.5 rounded-[3px] bg-peach" aria-hidden="true" />
              Waiting for a reply
            </li>
          </ul>
          {interviews.map((item) => (
            <div key={item.id} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-t border-line px-[clamp(20px,2.1vw,30px)] py-4">
              <span className="min-w-0 [overflow-wrap:anywhere]">
                <span className="block font-semibold">{momentOf(item.starts_at)}</span>
                <span className="block text-base text-mute">
                  {item.name}, {item.job_title}. {item.status === "accepted" ? "Accepted" : "Waiting for a reply"}
                </span>
              </span>
              <form action={cancelInterview}>
                <input type="hidden" name="interview_id" value={item.id} />
                <button className={smallButton} aria-label={`Cancel the interview with ${item.name}`}>
                  Cancel interview
                </button>
              </form>
            </div>
          ))}
        </div>
        <div className="border-line bg-stone px-[clamp(20px,2.1vw,30px)] py-6 max-lg:border-t lg:border-l">
          <InterviewForm
            key={iso(monday)}
            people={free.map((person) => ({ id: person.id, name: person.name, hint: `${person.match.percent}% match, ${person.job_title}` }))}
            startPerson={free.find((person) => person.id === params.person)?.id ?? null}
            days={days
              .filter((day) => HOURS.some((hour) => !past.includes(`${iso(day)}T${hour}`)))
              .map((day) => ({ iso: iso(day), label: `${shortWeekday.format(day)} ${dayMonth.format(day)}` }))}
            hours={HOURS}
            taken={[...past, ...planned.keys()]}
          />
        </div>
      </Panel>
    </AppPage>
  );
}
