import type { Metadata } from "next";
import { WriteQuestions } from "@/components/app/admin-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, primaryButton, secondaryButton } from "@/components/app/ui";
import { TickIcon } from "@/components/icons";
import { decideQuestion } from "@/lib/admin-actions";
import { api, requireMeWith, type AdminQuestions } from "@/lib/api";

export const metadata: Metadata = { title: "Quiz questions" };

const PAD = "px-[clamp(20px,2.1vw,30px)]";

export default async function QuestionsPage() {
  const [me, { skills, waiting, ai }] = await requireMeWith("admin", api<AdminQuestions>("/admin/questions"));
  const next = waiting[0];
  return (
    <AppPage
      name={me.full_name}
      title="Quiz questions"
      intro="AI writes new multiple choice questions. Students get one only after you accept it."
      area="admin"
    >
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <Panel className="overflow-hidden">
          <div className={`${PAD} flex items-baseline justify-between gap-4 py-5`}>
            <PanelTitle>Is this question right?</PanelTitle>
            <span className="text-base text-mute">{waiting.length} to check</span>
          </div>
          {next ? (
            <div key={next.id} className={`${PAD} border-t border-line py-6`}>
              <p className="text-mute">{next.skill}</p>
              <h2 className="text-2xl leading-snug font-semibold tracking-[-0.02em] text-pretty [overflow-wrap:anywhere]">{next.text}</h2>
              {next.code && <pre className="mt-4 overflow-x-auto rounded-[10px] bg-stone px-4 py-3 font-mono text-base leading-relaxed">{next.code}</pre>}
              <ul className="mt-5 border-b border-line [overflow-wrap:anywhere]">
                <li className="flex items-center justify-between gap-4 border-t border-line py-3 font-semibold">
                  {next.right}
                  <span className="inline-flex flex-none items-center gap-2 text-base text-green">
                    <TickIcon />
                    Right answer
                  </span>
                </li>
                {next.wrong.map((answer) => (
                  <li key={answer} className="border-t border-line py-3">
                    {answer}
                  </li>
                ))}
              </ul>
              <p className="my-5 text-base text-mute">
                Accept it only when the right answer is right, and none of the others could be right too. When you are not sure, throw it away.
              </p>
              <form action={decideQuestion} className="flex flex-wrap gap-3">
                <input type="hidden" name="question_id" value={next.id} />
                <button name="accept" value="yes" className={primaryButton}>
                  Accept
                </button>
                <button name="accept" value="no" className={secondaryButton}>
                  Throw away
                </button>
              </form>
            </div>
          ) : (
            <p className={`${PAD} border-t border-line py-5 text-mute`}>Nothing to check. Let AI write new questions for a skill.</p>
          )}
        </Panel>
        <Panel className="overflow-hidden">
          <div className={`${PAD} py-5`}>
            <PanelTitle>Questions for each skill</PanelTitle>
            <p className="mt-1 text-base text-mute">
              {ai
                ? "Each quiz picks 8 of them. More questions make it harder to share the answers."
                : "AI cannot write questions until its key is in the .env file."}
            </p>
          </div>
          <ul>
            {skills.map((row) => (
              <li key={row.skill} className={`${PAD} flex items-center justify-between gap-4 border-t border-line py-2.5`}>
                <span>
                  <b className="block font-semibold">{row.skill}</b>
                  <span className="block text-base text-mute">
                    {row.ready} ready{row.by_ai > 0 && `, ${row.by_ai} by AI`}
                    {row.waiting > 0 && `, ${row.waiting} to check`}
                  </span>
                </span>
                {ai && <WriteQuestions skill={row.skill} />}
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </AppPage>
  );
}
