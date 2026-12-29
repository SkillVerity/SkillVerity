"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

const PAGES = {
  student: [
    { label: "Home", href: "/home" },
    { label: "Profile", href: "/profile" },
    { label: "Jobs", href: "/jobs" },
    { label: "Opportunities", href: "/opportunities" },
    { label: "Settings", href: "/settings" },
  ],
  employer: [
    { label: "Jobs", href: "/company/jobs" },
    { label: "Company", href: "/company" },
  ],
};

export type Area = keyof typeof PAGES;

/** The menu of the student or company area. It folds behind a button when there is no room. */
export function AppNav({ area }: { area: Area }) {
  const path = usePathname();
  // The page stored here is the one the menu was opened on, so it closes after a click on a link.
  const [openOn, setOpenOn] = useState<string | null>(null);
  const open = openOn === path;
  // The longest matching address wins, so /company/jobs does not also mark /company.
  const current = PAGES[area]
    .map((page) => page.href)
    .filter((href) => path === href || path.startsWith(`${href}/`))
    .sort((a, b) => b.length - a.length)[0];

  return (
    <>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpenOn(open ? null : path)}
        className="min-h-11 rounded-[10px] border border-edge bg-white px-4 text-base font-semibold hover:bg-stone min-[1200px]:hidden"
      >
        {open ? "Close" : "Menu"}
      </button>
      <nav
        aria-label="Main"
        className={`${open ? "grid" : "hidden"} order-last w-full grid-cols-2 gap-x-6 border-t border-line pt-3 min-[1200px]:order-none min-[1200px]:flex min-[1200px]:w-auto min-[1200px]:gap-1 min-[1200px]:border-0 min-[1200px]:pt-0`}
      >
        {PAGES[area].map(({ label, href }) => (
          <Link
            key={href}
            href={href}
            aria-current={href === current ? "page" : undefined}
            className="inline-flex min-h-11 items-center rounded-[10px] px-[13px] font-medium whitespace-nowrap hover:bg-stone aria-[current=page]:bg-track aria-[current=page]:font-semibold max-[1199px]:-mx-[13px]"
          >
            {label}
          </Link>
        ))}
      </nav>
    </>
  );
}
