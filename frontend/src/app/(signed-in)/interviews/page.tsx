import type { Metadata } from "next";
import { PracticeBoard } from "@/components/app/practice-board";
import { AppPage } from "@/components/app/app-page";
import { Panel } from "@/components/app/ui";
import { api, requireMe, type Practice, type PracticeAnswer } from "@/lib/api";
import { dayAndMonth } from "@/lib/sources";

export const metadata: Metadata = { title: "Interviews" };

function nextTime({ by_voice, missed }: PracticeAnswer) {
  const how = by_voice ? "Voice" : "Text";
  return missed[0] ? `${how}. Add next time: ${missed[0]}.` : `${how}. You covered every point.`;
}

export default async function InterviewsPage({ searchParams }: PageProps<"/interviews">) {
  const me = await requireMe("student");
  const { skills, past, ai, ai_service } = await api<Practice>("/me/practice");
  const asked = (await searchParams).skill;
  const start = skills.find((item) => item.skill === asked) ?? skills[0]!;
  return (
    <AppPage
      name={me.full_name}
      title="Interviews"
      intro="Answer a question, see what you covered, then get a follow-up on what you missed."
      area="student"
    >
      <PracticeBoard key={start.skill} skills={skills} start={start.skill} aiService={ai ? ai_service : null} />
      <Panel className="mt-6 px-[clamp(20px,2.8vw,40px)] py-8">
        <h2 className="mb-5 text-[clamp(28px,2.7vw,38px)] leading-[1.1] font-semibold tracking-[-0.03em]">Past practice</h2>
        {past.length ? (
          <ul className="grid gap-x-16 lg:grid-cols-2">
            {past.map((item) => (
              <li key={item.id} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-6 border-t border-line py-4 sm:grid-cols-[104px_minmax(0,1fr)_auto]">
                <span className="text-base text-mute max-sm:col-span-2">{dayAndMonth.format(new Date(item.created_at))}</span>
                <span className="min-w-0">
                  <span className="block text-xl leading-[1.3] font-semibold tracking-[-0.01em]">{item.skill}</span>
                  <span className="mt-0.5 block text-base text-mute">{nextTime(item)}</span>
                </span>
                <span className="font-semibold">{`${item.covered.length} of ${item.covered.length + item.missed.length} points`}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="border-t border-line pt-4 text-mute">Your answers appear here after your first question.</p>
        )}
      </Panel>
    </AppPage>
  );
}
