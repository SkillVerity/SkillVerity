"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { AppNav, type Area } from "@/components/app/app-nav";
import { Brand } from "@/components/brand";

const WRAP = "mx-auto w-full max-w-[1920px] px-[clamp(20px,2.7vw,48px)]";
const GREY = "rounded-2xl bg-track motion-safe:animate-pulse";

/** Shows at once after a click on a tab, while the details of the page are on their way. */
export default function Loading() {
  const path = usePathname();
  let area: Area = "student";
  if (path.startsWith("/company")) area = "employer";
  if (path.startsWith("/admin")) area = "admin";
  // These pages have no menu.
  const hasMenu = path !== "/paused" && path !== "/company";

  return (
    <div className="flex min-h-screen flex-col bg-stone text-lg leading-normal text-ink">
      <header className="border-b border-line bg-white pb-8">
        <div className={`${WRAP} flex flex-wrap items-center gap-x-5 gap-y-3 py-3.5`}>
          <Link href="/" className="mr-auto inline-flex min-h-11 items-center text-[22px]" aria-label="SkillVerity AI, home">
            <Brand />
          </Link>
          {hasMenu && <AppNav area={area} updates={0} />}
        </div>
        <div className={`${WRAP} pt-[clamp(12px,1.6vw,24px)]`}>
          <div className={`h-12 max-w-md ${GREY}`} />
          <div className={`mt-3 h-6 max-w-xl ${GREY}`} />
        </div>
      </header>
      <main className={`${WRAP} flex-1 py-6`}>
        <p role="status" className="sr-only">
          Loading
        </p>
        <div className={`h-80 ${GREY}`} />
        <div className={`mt-6 h-56 ${GREY}`} />
      </main>
    </div>
  );
}
