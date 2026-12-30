import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { ReviewForm, StartButton, WaitForResult } from "@/components/app/evaluation-forms";
import { proofLine } from "@/components/app/skill-row";
import { AppPage } from "@/components/app/app-page";
import { Notes, Panel, PanelTitle } from "@/components/app/ui";
import { api, requireMe, type Evaluations } from "@/lib/api";

export const metadata: Metadata = { title: "Check what we found" };

const HEADINGS = {
  collecting: { title: "We are reading your work", intro: "This can take a few minutes. You can leave this page and come back." },
  review: { title: "Check what we found", intro: "You decide which skills are yours. We score them after you save." },
  failed: { title: "We could not finish the check", intro: "Nothing was changed. Any scores you had are still there." },
};

export default async function CheckPage() {
  const me = await requireMe("student");
  const { pending } = await api<Evaluations>("/me/evaluation");
  if (!pending) redirect("/profile");

  return (
    <AppPage name={me.full_name} {...HEADINGS[pending.status]} area="student" back={{ label: "Profile", href: "/profile" }}>
      <div className="flex max-w-4xl flex-col gap-6">
        {pending.status === "collecting" && (
          <Panel className="px-5 py-6 sm:px-8">
            <WaitForResult />
            <p role="status">Reading your GitHub projects and your CV. The first time takes the longest, because later we read only what changed.</p>
          </Panel>
        )}
        {pending.status === "failed" && (
          <Panel className="flex flex-col items-start gap-4 px-5 py-6 sm:px-8">
            <PanelTitle>What happened</PanelTitle>
            <p>{pending.problem}</p>
            {me.student!.ready_for_evaluation && <StartButton>Try again</StartButton>}
          </Panel>
        )}
        {pending.status === "review" && (
          <>
            <Notes notes={pending.notes} />
            <Panel className="px-5 py-6 sm:px-8">
              {pending.skills.length ? (
                <ReviewForm
                  key={pending.id}
                  id={pending.id}
                  found={pending.skills.map(({ skill, evidence }) => ({ skill, proof: proofLine(evidence) }))}
                  alreadyRemoved={pending.removed_skills}
                />
              ) : (
                <div className="flex flex-col items-start gap-4">
                  <p>We found no skills we know. Add a public project on GitHub, or describe your work in your CV.</p>
                  <StartButton>Check again</StartButton>
                </div>
              )}
            </Panel>
          </>
        )}
      </div>
    </AppPage>
  );
}
