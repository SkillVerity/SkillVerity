import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { NextStep } from "@/components/app/decision-forms";
import { ScoreBar, ScoreNumber } from "@/components/app/score-bar";
import { AppPage } from "@/components/app/app-page";
import { Panel } from "@/components/app/ui";
import { api, requireCompany, type Candidate } from "@/lib/api";
import { STAGE_NAMES } from "@/lib/hiring";

export const metadata: Metadata = { title: "Compare" };

const CELL = "border-l border-line px-[clamp(16px,2.1vw,30px)] py-3.5 align-middle";
const HEAD = "px-[clamp(16px,2.1vw,30px)] py-3.5 text-left align-middle font-semibold";

export default async function ComparePage({ searchParams }: PageProps<"/company/compare">) {
  const me = await requireCompany();
  const ids = String((await searchParams).ids ?? "").split(",");
  const all = await api<Candidate[]>("/me/company/candidates");
  const first = all.find((person) => ids.includes(person.id));
  // Only people for the same job can be compared, because each job asks for other skills.
  const people = all.filter((person) => ids.includes(person.id) && person.job_id === first?.job_id).slice(0, 3);
  if (!first || people.length < 2) redirect("/company/candidates");
  const facts: [string, (person: Candidate) => string][] = [
    ["Stage", (person) => STAGE_NAMES[person.stage]],
    ["Study", (person) => person.study],
    ["Experience", (person) => person.experience],
    ["City", (person) => person.city],
  ];

  return (
    <AppPage
      name={me.full_name}
      title="Compare"
      intro={`${first.job_title}. Same skills, same rules, side by side.`}
      area="employer"
      back={{ label: "All candidates", href: `/company/candidates?job=${first.job_id}` }}
    >
      <Panel className="relative overflow-x-auto">
        <table className="w-full min-w-[720px] table-fixed border-collapse">
          <thead>
            <tr>
              <th scope="col" className={`${HEAD} align-bottom font-normal text-mute`}>
                Match
              </th>
              {people.map((person) => (
                <th key={person.id} scope="col" className={`${CELL} text-left`}>
                  <span className="block text-[52px] leading-none font-semibold tracking-[-0.045em]">{person.match.percent}%</span>
                  <span className="mt-3 block text-xl font-semibold tracking-[-0.01em] [overflow-wrap:anywhere]">{person.name}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {first.match.skills.map(({ skill, required }) => (
              <tr key={skill} className="border-t border-line">
                <th scope="row" className={HEAD}>
                  {skill}
                  <span className="block text-base font-normal text-mute">{required ? "Required" : "Preferred"}</span>
                </th>
                {people.map((person) => {
                  const mine = person.match.skills.find((item) => item.skill === skill)!;
                  return (
                    <td key={person.id} className={CELL}>
                      <span className="grid grid-cols-[minmax(0,1fr)_64px] items-center gap-4">
                        <ScoreBar total={mine.score} proven={mine.proven} />
                        <ScoreNumber total={mine.score} proven={mine.proven} />
                      </span>
                    </td>
                  );
                })}
              </tr>
            ))}
            {facts.map(([name, value]) => (
              <tr key={name} className="border-t border-line">
                <th scope="row" className={HEAD}>
                  {name}
                </th>
                {people.map((person) => (
                  <td key={person.id} className={CELL}>
                    {value(person)}
                  </td>
                ))}
              </tr>
            ))}
            <tr className="border-t border-line">
              <th scope="row" className={HEAD}>
                Decision
              </th>
              {people.map((person) => (
                <td key={person.id} className={CELL}>
                  <NextStep id={person.id} name={person.name} stage={person.stage} compact />
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </Panel>
      <p className="mt-4 text-base text-mute">The score comes from fixed rules. AI never sets it, and it never makes the decision.</p>
    </AppPage>
  );
}
