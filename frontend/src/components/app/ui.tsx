import Link from "next/link";
import { Brand } from "@/components/brand";
import { signOut } from "@/lib/auth-actions";

const BUTTON =
  "inline-flex items-center justify-center rounded-[10px] border px-6 text-center font-semibold leading-tight transition-colors disabled:opacity-60 motion-reduce:transition-none";
export const primaryButton = `${BUTTON} min-h-13 border-transparent bg-forest text-white enabled:hover:bg-forest-hover`;
export const secondaryButton = `${BUTTON} min-h-13 border-edge bg-white text-ink enabled:hover:bg-stone`;
export const smallButton = `${BUTTON} min-h-11 border-edge bg-white px-4 text-base text-ink enabled:hover:bg-stone`;
export const inputClass =
  "min-h-13 w-full rounded-[10px] border border-edge bg-white px-4 aria-invalid:border-2 aria-invalid:border-red";
export const choiceClass =
  "min-h-13 rounded-[10px] bg-white px-3 text-base leading-tight font-semibold inset-ring inset-ring-line enabled:hover:bg-stone aria-pressed:inset-ring-2 aria-pressed:inset-ring-ink";

const WRAP = "mx-auto w-full max-w-[1416px] px-5 sm:px-10";

const STUDENT_PAGES = [
  { label: "Profile", href: "/profile" },
  { label: "Scores", href: "/scores" },
];

type PageProps = {
  name: string;
  title: string;
  intro: string;
  /** The page that is open, for students, who have more than one. */
  current?: "/profile" | "/scores";
  children: React.ReactNode;
};

/** The frame around every signed-in page. */
export function AppPage({ name, title, intro, current, children }: PageProps) {
  return (
    <div className="flex min-h-screen flex-col bg-stone text-lg leading-normal text-ink">
      <header className="border-b border-line bg-white pb-8">
        <div className={`${WRAP} flex flex-wrap items-center gap-x-5 gap-y-2 py-3.5`}>
          <Link href="/" className="mr-auto inline-flex min-h-11 items-center text-[22px]" aria-label="SkillVerity AI, home">
            <Brand />
          </Link>
          {current && (
            <nav aria-label="Main" className="flex gap-1 max-sm:order-last max-sm:w-full">
              {STUDENT_PAGES.map(({ label, href }) => (
                <Link
                  key={href}
                  href={href}
                  aria-current={href === current ? "page" : undefined}
                  className="inline-flex min-h-11 items-center rounded-[10px] px-3 font-medium hover:bg-stone aria-[current=page]:bg-track aria-[current=page]:font-semibold"
                >
                  {label}
                </Link>
              ))}
            </nav>
          )}
          <span className="max-w-60 truncate font-medium max-sm:hidden">{name}</span>
          <form action={signOut}>
            <button className={smallButton}>Sign out</button>
          </form>
        </div>
        <div className={`${WRAP} pt-5`}>
          <h1 className="text-[clamp(36px,3.6vw,52px)] leading-[1.1] font-semibold tracking-[-0.04em] text-balance [overflow-wrap:anywhere]">
            {title}
          </h1>
          <p className="mt-2 text-pretty text-mute">{intro}</p>
        </div>
      </header>
      <main className={`${WRAP} flex-1 py-6 pb-14`}>{children}</main>
      <footer className="border-t border-line bg-white text-base text-mute">
        <div className={`${WRAP} py-5`}>© 2026 SkillVerity AI</div>
      </footer>
    </div>
  );
}

export function Panel({ className = "", children }: { className?: string; children: React.ReactNode }) {
  return <section className={`rounded-2xl border border-line bg-white ${className}`}>{children}</section>;
}

export function PanelTitle({ children }: { children: React.ReactNode }) {
  return <h2 className="text-2xl leading-tight font-semibold tracking-[-0.02em]">{children}</h2>;
}

export function ErrorText({ children }: { children?: React.ReactNode }) {
  return (
    <p role="alert" className="text-base font-medium text-red empty:hidden">
      {children}
    </p>
  );
}
