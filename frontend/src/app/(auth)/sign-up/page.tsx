import type { Metadata } from "next";
import Link from "next/link";
import { AuthShell, EmployerNext, StudentNext } from "@/components/auth/auth-shell";
import styles from "@/components/auth/auth.module.css";
import { ProviderButtons } from "@/components/auth/provider-buttons";
import { SignUpForm } from "@/components/auth/sign-up-form";
import { redirectIfSignedIn } from "@/lib/api";
import { enabledProviders } from "@/lib/providers";
import { readNote } from "@/lib/sign-up-cookie";

export const metadata: Metadata = { title: "Create your account" };

export default async function SignUpPage({ searchParams }: PageProps<"/sign-up">) {
  await redirectIfSignedIn();
  const role = (await searchParams).for === "company" ? "employer" : "student";
  const { fullName, email } = await readNote();
  return (
    <AuthShell offer="sign-in" aside={role === "employer" ? <EmployerNext /> : <StudentNext />}>
      <p className={styles.step}>Step 1 of 2</p>
      <h1>Create your account</h1>
      <nav className={styles.choices} aria-label="Who the account is for">
        <RoleLink href="/sign-up" selected={role === "student"}>
          Student
        </RoleLink>
        <RoleLink href="/sign-up?for=company" selected={role === "employer"}>
          Employer
        </RoleLink>
      </nav>
      {role === "student" ? (
        <ProviderButtons providers={await enabledProviders()} role="student" />
      ) : (
        <p className={styles.fine}>Use your work email. It is one of the things we check.</p>
      )}
      <SignUpForm key={role} role={role} fullName={fullName} email={email} />
    </AuthShell>
  );
}

function RoleLink({ href, selected, children }: { href: string; selected: boolean; children: React.ReactNode }) {
  return (
    <Link href={href} className={styles.choice} aria-current={selected ? "page" : undefined} replace scroll={false}>
      {children}
    </Link>
  );
}
