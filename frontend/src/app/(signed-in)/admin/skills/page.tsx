import type { Metadata } from "next";
import { SkillNameForm } from "@/components/app/admin-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle } from "@/components/app/ui";
import { removeSkillName } from "@/lib/admin-actions";
import { api, requireMe, type AdminSkills } from "@/lib/api";

export const metadata: Metadata = { title: "Skills" };

const PAD = "px-[clamp(20px,2.1vw,30px)]";

export default async function SkillsPage() {
  const me = await requireMe("admin");
  const { skills, words } = await api<AdminSkills>("/admin/skills");
  const names = skills.map((item) => item.skill).sort((a, b) => a.localeCompare(b));

  return (
    <AppPage name={me.full_name} title="Skills" intro="One name for each skill, so Postgres and PostgreSQL count as the same thing." area="admin">
      <div className="flex flex-col gap-6">
        <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
          <section className={`${PAD} py-6`}>
            <PanelTitle>Add another name for a skill</PanelTitle>
            <p className="mt-1 mb-5 text-mute">Only add a word that means exactly the same skill. It then counts in CVs and job ads.</p>
            <SkillNameForm words={words.map((item) => item.word)} skills={names} />
          </section>
          <section className="border-line bg-stone max-lg:border-t lg:border-l">
            <div className={`${PAD} py-5`}>
              <PanelTitle>Asked for, but not scored yet</PanelTitle>
              <p className="mt-1 text-base text-mute">Technologies in open job ads. A new skill also needs a roadmap and questions, so it is added in the code.</p>
            </div>
            <ul className="grid grid-cols-2">
              {words.map(({ word, jobs }) => (
                <li key={word} className={`${PAD} flex justify-between gap-3 border-t border-line py-2.5`}>
                  <b className="font-semibold">{word}</b>
                  <span className="text-base text-mute">{jobs} {jobs === 1 ? "ad" : "ads"}</span>
                </li>
              ))}
            </ul>
            {!words.length && <p className={`${PAD} border-t border-line py-5 text-mute`}>Nothing right now.</p>}
          </section>
        </Panel>
        <Panel className="overflow-hidden">
          <div className={`${PAD} py-5`}>
            <PanelTitle>{skills.length} skills</PanelTitle>
          </div>
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-[620px] text-left">
              <thead className="border-y border-line text-base text-mute">
                <tr>
                  <th scope="col" className={`${PAD} py-3 font-normal`}>
                    Skill
                  </th>
                  <th scope="col" className="px-4 font-normal">
                    Also written as
                  </th>
                  <th scope="col" className={`${PAD} text-right font-normal`}>
                    Open job ads
                  </th>
                </tr>
              </thead>
              <tbody>
                {skills.map((item) => (
                  <tr key={item.skill} className="border-b border-line last:border-0">
                    <th scope="row" className={`${PAD} py-3.5 text-xl font-semibold tracking-[-0.01em]`}>
                      {item.skill}
                    </th>
                    <td className="px-4">
                      <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
                        <span>{item.names.filter((name) => name !== item.skill.toLowerCase()).join(", ")}</span>
                        {item.added.map((alias) => (
                          <form key={alias} action={removeSkillName} className="inline-flex items-center gap-2">
                            <input type="hidden" name="alias" value={alias} />
                            <b className="font-semibold">{alias}</b>
                            <button aria-label={`Remove ${alias}`} className="min-h-11 text-base underline underline-offset-4">
                              Remove
                            </button>
                          </form>
                        ))}
                      </div>
                    </td>
                    <td className={`${PAD} text-right font-semibold`}>{item.open_jobs}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
    </AppPage>
  );
}
