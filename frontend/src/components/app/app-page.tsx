import Link from "next/link";
import { AppNav, type Area } from "@/components/app/app-nav";
import { smallButton } from "@/components/app/ui";
import { Brand } from "@/components/brand";
import { getMe } from "@/lib/api";
import { signOut } from "@/lib/auth-actions";

const WRAP = "mx-auto w-full max-w-[1920px] px-[clamp(20px,2.7vw,48px)]";

type PageProps = {
  name: string;
  title: string;
  intro: string;
  /** Whose menu to show. Leave it out for people who have only one page. */
  area?: Area;
  /** Where the link above the title goes back to. */
  back?: { label: string; href: string };
  /** Shown beside the title. */
  aside?: React.ReactNode;
  /** Links to related views, under the title. */
  tabs?: { label: string; href: string; current: boolean }[];
  children: React.ReactNode;
};

const START: Record<Area, string> = { student: "/home", employer: "/company/home", admin: "/admin" };

/** The frame around every signed-in page. */
export async function AppPage({ name, title, intro, area, back, aside, tabs, children }: PageProps) {
  // Already asked for by the page itself, so this costs nothing.
  const updates = area === "student" ? ((await getMe())?.student?.new_updates ?? 0) : 0;
  return (
    <div className="flex min-h-screen flex-col bg-stone text-lg leading-normal text-ink">
      <header className={`border-b border-line bg-white ${tabs ? "" : "pb-8"}`}>
        <div className={`${WRAP} flex flex-wrap items-center gap-x-5 gap-y-3 py-3.5`}>
          <Link
            href={area ? START[area] : "/"}
            className="mr-auto inline-flex min-h-11 items-center text-[22px]"
            aria-label="SkillVerity AI, home"
          >
            <Brand />
          </Link>
          {area && <AppNav area={area} updates={updates} />}
          <span className="max-w-60 truncate border-line font-medium max-[1319px]:hidden min-[1320px]:border-l min-[1320px]:pl-5">
            {name}
          </span>
          {!area && (
            <form action={signOut}>
              <button className={smallButton}>Sign out</button>
            </form>
          )}
        </div>
        <div className={`${WRAP} flex flex-wrap items-end justify-between gap-x-8 gap-y-5 pt-[clamp(12px,1.6vw,24px)]`}>
          <div className="min-w-0 max-w-4xl">
            {back && (
              <Link href={back.href} className="inline-flex min-h-11 items-center gap-2 font-semibold hover:underline">
                <span aria-hidden="true">←</span>
                {back.label}
              </Link>
            )}
            <h1 className="text-[clamp(36px,3.6vw,52px)] leading-[1.06] font-semibold tracking-[-0.04em] text-balance [overflow-wrap:anywhere]">
              {title}
            </h1>
            <p className="mt-2 text-pretty text-mute">{intro}</p>
          </div>
          {aside}
        </div>
        {tabs && (
          <nav aria-label="Views" className={`${WRAP} mt-3 flex flex-wrap gap-x-7`}>
            {tabs.map((tab) => (
              <Link
                key={tab.href}
                href={tab.href}
                aria-current={tab.current ? "page" : undefined}
                className="inline-flex min-h-12 items-center font-medium text-mute hover:text-ink aria-[current=page]:font-semibold aria-[current=page]:text-ink aria-[current=page]:shadow-[inset_0_-3px_0_var(--color-ink)]"
              >
                {tab.label}
              </Link>
            ))}
          </nav>
        )}
      </header>
      <main className={`${WRAP} flex-1 py-6 pb-[clamp(40px,24px+3.2vw,80px)]`}>{children}</main>
      <footer className="border-t border-line bg-white text-base text-mute">
        <div className={`${WRAP} py-[22px]`}>© 2026 SkillVerity AI</div>
      </footer>
    </div>
  );
}
