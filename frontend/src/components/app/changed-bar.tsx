import { StartButton } from "@/components/app/evaluation-forms";
import type { Evaluations } from "@/lib/api";

export const BAR = "flex flex-wrap items-center gap-x-6 gap-y-3 border-line bg-peach px-[clamp(20px,2.1vw,32px)] py-3.5 not-first:border-t";

type Changed = NonNullable<NonNullable<Evaluations["scored"]>["changed"]>;

const WORDS: Record<Changed, [string, string]> = {
  github: ["You connected another GitHub account.", "Your scores still come from the old one."],
  cv: ["You uploaded a new CV.", "Your scores still come from the old one."],
  old: ["Your last check is old.", "We now read all your projects, and a quiz gives the most points. Check again to get your new scores."],
  private_on: ["You allowed private projects.", "The ones you picked on GitHub count after your next check."],
  private_off: ["You stopped sharing private projects.", "Your scores still count them until your next check."],
};

/** Tells the student that the scores are out of date, with the button that fixes it. */
export function ChangedBar({ changed, canCheck }: { changed: Changed; canCheck: boolean }) {
  const [strong, rest] = WORDS[changed];
  return (
    <div className={BAR}>
      <p className="flex-[1_1_300px]">
        <b className="font-semibold">{strong}</b> {rest}
      </p>
      {canCheck && <StartButton quiet>Check my work again</StartButton>}
    </div>
  );
}
