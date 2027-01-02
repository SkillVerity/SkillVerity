import type { Metadata } from "next";
import { RoadmapEditor } from "@/components/app/admin-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, smallButton } from "@/components/app/ui";
import { removeFoundLink } from "@/lib/admin-actions";
import { api, requireMeWith, type AdminRoadmaps } from "@/lib/api";
import { longDate } from "@/lib/sources";

export const metadata: Metadata = { title: "AI roadmaps" };

const PAD = "px-[clamp(20px,2.1vw,30px)]";
const linkClass = "font-semibold underline underline-offset-4 [overflow-wrap:anywhere]";

type Row = AdminRoadmaps["roadmaps"][number];

const STATUS: Record<Row["status"], string> = { writing: "AI is writing", linking: "AI is looking for links", ready: "Not checked yet", failed: "Not made" };

export default async function AdminRoadmapsPage() {
  const [me, page] = await requireMeWith("admin", api<AdminRoadmaps>("/admin/roadmaps"));
  const { roadmaps, replaced, gone, explained, topics } = page;
  return (
    <AppPage
      name={me.full_name}
      title="AI roadmaps"
      intro="AI makes a roadmap when a student asks for a skill that has none. Students can use it at once. Here you can correct or remove it."
      area="admin"
    >
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <Panel className="overflow-hidden">
          <div className={`${PAD} py-5`}>
            <PanelTitle>Roadmaps that AI made</PanelTitle>
          </div>
          {roadmaps.length ? (
            roadmaps.map((row) => (
              <details key={row.id} className={`${PAD} border-t border-line py-4`}>
                <summary className="flex cursor-pointer flex-wrap items-baseline justify-between gap-x-4">
                  <b className="font-semibold [overflow-wrap:anywhere]">{row.name}</b>
                  <span className="text-base text-mute">
                    {row.accepted ? "Checked" : STATUS[row.status]}, {longDate.format(new Date(row.created_at))}
                  </span>
                </summary>
                {row.problem && <p className="mt-3 text-pretty">{row.problem}</p>}
                <RoadmapEditor id={row.id} name={row.name} content={row.content} />
              </details>
            ))
          ) : (
            <p className={`${PAD} border-t border-line py-5 text-mute`}>Nothing yet. They appear here when students ask for a new skill.</p>
          )}
        </Panel>
        <div className="flex flex-col gap-6">
          <Panel className={`${PAD} py-5`}>
            <PanelTitle>What AI adds</PanelTitle>
            <p className="mt-2 text-pretty">
              {page.ai
                ? `AI explained ${explained} of ${topics} topics. It writes the others a few at a time, and at once when a student asks.`
                : "AI is off until its key is in the .env file. The roadmaps still work."}
            </p>
            {!page.youtube && <p className="mt-2 text-pretty">There are no views and likes until a YouTube key is in the .env file.</p>}
          </Panel>
          <Panel className="overflow-hidden">
            <div className={`${PAD} py-5`}>
              <PanelTitle>Broken links</PanelTitle>
              <p className="mt-1 text-base text-mute">Students never see a page that is gone.</p>
            </div>
            <ul>
              {replaced.map((link) => (
                <li key={link.id} className={`${PAD} border-t border-line py-4`}>
                  <p>{link.topic}</p>
                  <p className="text-base text-mute line-through [overflow-wrap:anywhere]">{link.old}</p>
                  <a href={link.url} target="_blank" rel="noopener" className={linkClass}>
                    {link.title}
                  </a>
                  <form action={removeFoundLink} className="mt-3">
                    <input type="hidden" name="link_id" value={link.id} />
                    <button className={smallButton} aria-label={`Remove the new link ${link.title}`}>
                      Remove the new link
                    </button>
                  </form>
                </li>
              ))}
              {gone.map((url) => (
                <li key={url} className={`${PAD} border-t border-line py-4`}>
                  <p className="[overflow-wrap:anywhere]">{url}</p>
                  <p className="text-base text-mute">AI is still looking for another page.</p>
                </li>
              ))}
              {!replaced.length && !gone.length && <li className={`${PAD} border-t border-line py-4 text-mute`}>Every link works.</li>}
            </ul>
          </Panel>
        </div>
      </div>
    </AppPage>
  );
}
