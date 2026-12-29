"use client";

import Link from "next/link";
import { useState } from "react";
import { Brand } from "@/components/brand";
import styles from "./home.module.css";
import { SECTIONS } from "./sections";

export function SiteHeader() {
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);

  return (
    <header className={styles.header}>
      <Link href="/" className={styles.brand} aria-label="SkillVerity AI, home">
        <Brand size={28} />
      </Link>
      <nav className={styles.nav} aria-label="Main">
        {SECTIONS.map((section) => (
          <a key={section.href} href={section.href} className={styles.navLink}>
            {section.label}
          </a>
        ))}
      </nav>
      <div className={styles.account}>
        <Link href="/sign-in" className={`${styles.navLink} ${styles.accountLink}`}>
          Sign in
        </Link>
        <Link href="/sign-up" className={`${styles.button} ${styles.primary} ${styles.compact} ${styles.accountLink}`}>
          Create profile
        </Link>
        <button
          type="button"
          className={`${styles.button} ${styles.secondary} ${styles.compact} ${styles.menuButton}`}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {open ? "Close" : "Menu"}
        </button>
      </div>
      {open && (
        <nav className={styles.menu} aria-label="Menu">
          {SECTIONS.map((section) => (
            <a key={section.href} href={section.href} onClick={close}>
              {section.label}
            </a>
          ))}
          <Link href="/sign-up">Create profile</Link>
          <Link href="/sign-in">Sign in</Link>
        </nav>
      )}
    </header>
  );
}
