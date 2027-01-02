"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { signOut } from "@/lib/auth-actions";

const PAGES = {
  student: [
    { label: "Home", href: "/home" },
    { label: "Profile", href: "/profile" },
    { label: "Jobs", href: "/jobs" },
    { label: "Opportunities", href: "/opportunities" },
    { label: "Trends", href: "/trends" },
    { label: "Roadmaps", href: "/roadmaps" },
    { label: "Quizzes", href: "/quizzes" },
    { label: "Interviews", href: "/interviews" },
    { label: "Settings", href: "/settings" },
  ],
  employer: [
    { label: "Home", href: "/company/home" },
    { label: "Jobs", href: "/company/jobs" },
    { label: "Candidates", href: "/company/candidates" },
    { label: "Find people", href: "/company/people" },
    { label: "Interviews", href: "/company/interviews" },
    { label: "Reports", href: "/company/reports" },
    { label: "Company", href: "/company" },
  ],
  admin: [
    { label: "Home", href: "/admin" },
    { label: "Companies", href: "/admin/companies" },
    { label: "People", href: "/admin/people" },
    { label: "Job sources", href: "/admin/sources" },
    { label: "Skills", href: "/admin/skills" },
    { label: "Questions", href: "/admin/questions" },
    { label: "Roadmaps", href: "/admin/roadmaps" },
    { label: "Scoring", href: "/admin/scoring" },
    { label: "Opportunities", href: "/admin/opportunities" },
    { label: "Activity", href: "/admin/activity" },
  ],
};

export type Area = keyof typeof PAGES;

/** Pages without a menu entry of their own, and the entry they belong to. */
const BELONGS_TO: Record<string, string> = { "/company/compare": "/company/candidates" };

const LINK =
  "inline-flex min-h-11 items-center rounded-[10px] px-[13px] font-medium whitespace-nowrap hover:bg-stone aria-[current=page]:bg-track aria-[current=page]:font-semibold max-[1279px]:-mx-[13px]";

/** The menu of the student, company or admin area. It folds behind a button when there is no room. */
export function AppNav({ area, updates }: { area: Area; updates: number }) {
  const path = usePathname();
  // The page stored here is the one the menu was opened on, so it closes after a click on a link.
  const [openOn, setOpenOn] = useState<string | null>(null);
  const open = openOn === path;
  // The longest matching address wins, so /company/jobs does not also mark /company.
  const shown = BELONGS_TO[path] ?? path;
  const current = PAGES[area]
    .map((page) => page.href)
    .filter((href) => shown === href || shown.startsWith(`${href}/`))
    .sort((a, b) => b.length - a.length)[0];

  return (
    <>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpenOn(open ? null : path)}
        className="min-h-11 rounded-[10px] border border-edge bg-white px-4 text-base font-semibold hover:bg-stone min-[1280px]:hidden"
      >
        {open ? "Close" : "Menu"}
      </button>
      <nav
        aria-label="Main"
        className={`${open ? "grid" : "hidden"} order-last w-full grid-cols-2 gap-x-6 border-t border-line pt-3 min-[1280px]:order-none min-[1280px]:flex min-[1280px]:w-auto min-[1280px]:gap-1 min-[1280px]:border-0 min-[1280px]:pt-0`}
      >
        {PAGES[area].map(({ label, href }) => (
          <Link
            key={href}
            href={href}
            aria-current={href === current ? "page" : undefined}
            className={LINK}
          >
            {label}
          </Link>
        ))}
        {area === "student" && (
          <Link href="/updates" aria-current={path === "/updates" ? "page" : undefined} className={`${LINK} gap-2`}>
            Updates
            {updates > 0 && (
              <span className="inline-flex h-[26px] min-w-[26px] items-center justify-center rounded-full bg-peach px-1.5 text-base font-semibold">
                {updates}
                <span className="sr-only"> new</span>
              </span>
            )}
          </Link>
        )}
        {/* Students and companies sign out on their settings page. */}
        {area === "admin" && (
          <form action={signOut}>
            <button className={LINK}>Sign out</button>
          </form>
        )}
      </nav>
    </>
  );
}
