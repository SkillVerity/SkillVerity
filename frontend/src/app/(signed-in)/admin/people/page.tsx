import type { Metadata } from "next";
import Link from "next/link";
import { AddAdminForm, PauseForm } from "@/components/app/admin-forms";
import { AppPage } from "@/components/app/app-page";
import { choiceLink, inputClass, Panel, PanelTitle, smallButton } from "@/components/app/ui";
import { api, requireMe, type PersonRow, type Role } from "@/lib/api";
import { dayOf } from "@/lib/hiring";

export const metadata: Metadata = { title: "People" };

const ROLES: { id: Role | ""; name: string }[] = [
  { id: "", name: "All" },
  { id: "student", name: "Students" },
  { id: "employer", name: "Recruiters" },
  { id: "admin", name: "Admins" },
];
const ROLE_NAMES: Record<Role, string> = { student: "Student", employer: "Recruiter", admin: "Admin" };
const PAGE_SIZE = 20;
const PAD = "px-[clamp(20px,2.1vw,30px)]";

type People = { people: PersonRow[]; total: number; counts: Partial<Record<Role, number>> };

function connected(person: PersonRow) {
  const names = [];
  if (person.github) names.push("GitHub");
  if (person.leetcode) names.push("LeetCode");
  if (person.cv) names.push("CV");
  return names.join(", ") || "Nothing yet";
}

export default async function PeoplePage({ searchParams }: PageProps<"/admin/people">) {
  const me = await requireMe("admin");
  const params = await searchParams;
  const role = ROLES.find((item) => item.id === params.role)?.id ?? "";
  const q = typeof params.q === "string" ? params.q.slice(0, 80) : "";
  const page = Math.min(Math.max(Math.trunc(Number(params.page)) || 1, 1), 10_000);

  const query = new URLSearchParams({ q, page: String(page) });
  if (role) query.set("role", role);
  const { people, total, counts } = await api<People>(`/admin/people?${query}`);
  const chosen = people.find((person) => person.id === params.id) ?? people[0];
  const everyone = (counts.student ?? 0) + (counts.employer ?? 0) + (counts.admin ?? 0);

  /** The address of this page with one thing changed. */
  const link = (change: Record<string, string>) => `/admin/people?${new URLSearchParams({ role, q, page: String(page), ...change })}`;

  return (
    <AppPage
      name={me.full_name}
      title="People"
      intro={`${everyone} ${everyone === 1 ? "account" : "accounts"}. You can pause an account, but you cannot open a CV or change a score.`}
      area="admin"
      aside={
        <nav aria-label="Role" className="flex flex-wrap gap-2">
          {ROLES.map(({ id, name }) => (
            <Link key={name} href={link({ role: id, page: "1" })} aria-current={id === role ? "page" : undefined} className={choiceLink}>
              {name} {id ? (counts[id] ?? 0) : everyone}
            </Link>
          ))}
        </nav>
      }
    >
      <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,3fr)_minmax(0,1fr)]">
        <div className="min-w-0">
          <div className={`${PAD} flex flex-wrap items-center justify-between gap-3 py-5`}>
            <form className="flex min-w-60 flex-1 gap-2" role="search">
              <input type="hidden" name="role" value={role} />
              <input name="q" defaultValue={q} aria-label="Search by name or email" placeholder="Search by name or email" className={`${inputClass} max-w-md`} />
              <button className={`${smallButton} min-h-13`}>Search</button>
            </form>
            <AddAdminForm />
          </div>
          {/* `relative` keeps hidden labels inside, so the page itself never scrolls sideways. */}
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-[680px] text-left">
              <thead className="border-y border-line text-base text-mute">
                <tr>
                  {["Name", "Role", "Connected", "Joined", "Account"].map((name) => (
                    <th key={name} scope="col" className="px-4 py-3 font-normal first:pl-[clamp(20px,2.1vw,30px)]">
                      {name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {people.map((person) => (
                  <tr key={person.id} className={`border-b border-line ${person === chosen ? "bg-stone" : ""}`}>
                    <td className="py-3 pr-4 pl-[clamp(20px,2.1vw,30px)]">
                      <Link href={link({ id: person.id })} scroll={false} className="block hover:underline">
                        <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{person.name}</span>
                        <span className="block text-base text-mute">{person.email}</span>
                      </Link>
                    </td>
                    <td className="px-4">{ROLE_NAMES[person.role]}</td>
                    <td className="px-4 text-base text-mute">{person.role === "student" ? connected(person) : ""}</td>
                    <td className="px-4 text-base text-mute">{dayOf(person.joined_at)}</td>
                    <td className={`px-4 ${person.paused ? "font-semibold text-amber" : ""}`}>{person.paused ? "Paused" : "Active"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!people.length && <p className={`${PAD} py-6 text-mute`}>Nobody matches this search.</p>}
          <div className={`${PAD} flex items-center justify-between gap-4 py-4 text-base`}>
            <span>{people.length ? `${(page - 1) * PAGE_SIZE + 1} to ${(page - 1) * PAGE_SIZE + people.length} of ${total}` : ""}</span>
            <span className="flex gap-2">
              {page > 1 && (
                <Link href={link({ page: String(page - 1) })} className={smallButton}>
                  Previous
                </Link>
              )}
              {page * PAGE_SIZE < total && (
                <Link href={link({ page: String(page + 1) })} className={smallButton}>
                  Next
                </Link>
              )}
            </span>
          </div>
        </div>
        {chosen && <Details key={chosen.id + chosen.paused} person={chosen} mine={chosen.email === me.email} />}
      </Panel>
    </AppPage>
  );
}

function Details({ person, mine }: { person: PersonRow; mine: boolean }) {
  const facts = [
    ["Account", person.paused ? "Paused" : "Active"],
    ["Joined", dayOf(person.joined_at)],
  ];
  if (person.role === "student") {
    facts.push(
      ["GitHub", person.github ? "Connected" : "Not yet"],
      ["LeetCode", person.leetcode ? "Username given" : "Not yet"],
      ["CV", person.cv ? "Uploaded, private" : "Not yet"],
      ["Applied for a job", person.applied ? "Yes" : "Not yet"],
    );
  }
  return (
    <section aria-live="polite" className="flex flex-col border-line bg-stone max-lg:border-t lg:border-l">
      <div className={`${PAD} py-6 [overflow-wrap:anywhere]`}>
        <p className="text-mute">{ROLE_NAMES[person.role]}</p>
        <PanelTitle>{person.name}</PanelTitle>
        <p className="mt-1 text-mute">{person.email}</p>
      </div>
      <dl>
        {facts.map(([name, value]) => (
          <div key={name} className={`${PAD} flex justify-between gap-4 border-t border-line py-3`}>
            <dt className="text-mute">{name}</dt>
            <dd className="text-right font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
      <div className={`${PAD} mt-auto border-t border-line py-6`}>
        {mine ? <p className="text-mute">This is your own account.</p> : <PauseForm personId={person.id} name={person.name} paused={person.paused} />}
      </div>
    </section>
  );
}
