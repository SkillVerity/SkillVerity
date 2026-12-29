import type { Metadata } from "next";
import Link from "next/link";
import { ScoreSheet } from "@/components/app/score-sheet";
import { primaryButton } from "@/components/app/ui";
import { Brand } from "@/components/brand";
import { getShared } from "@/lib/api";

export const metadata: Metadata = {
  title: "Skill profile",
  // Only for people who got the link, so search engines must not list it.
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

export default async function SharedPage({ params }: PageProps<"/shared/[token]">) {
  const sheet = await getShared((await params).token);
  return (
    <div className="min-h-screen bg-stone px-5 pb-16 text-lg leading-normal text-ink">
      <header className="mx-auto max-w-[760px] py-5 print:hidden">
        <Link href="/" aria-label="SkillVerity AI, home" className="inline-flex min-h-11 items-center text-[22px]">
          <Brand />
        </Link>
      </header>
      <main className="mx-auto max-w-[760px]">
        {sheet ? (
          <ScoreSheet sheet={sheet} />
        ) : (
          <div className="flex flex-col items-start gap-4 rounded-2xl border border-line bg-white px-[clamp(20px,4vw,50px)] py-12">
            <h1 className="text-[36px] leading-tight font-semibold tracking-[-0.03em]">This page is not shared any more</h1>
            <p>The link has ended, or the student stopped sharing it. Ask them for a new one.</p>
            <Link href="/" className={primaryButton}>
              See what SkillVerity is
            </Link>
          </div>
        )}
      </main>
    </div>
  );
}
