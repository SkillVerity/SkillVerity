import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { AuthShell, EmployerNext, StudentNext } from "@/components/auth/auth-shell";
import styles from "@/components/auth/auth.module.css";
import { CodeForm, ResendForm } from "@/components/auth/small-forms";
import { redirectIfSignedIn } from "@/lib/api";
import { env } from "@/lib/env";
import { readNote } from "@/lib/sign-up-cookie";

export const metadata: Metadata = { title: "Confirm your email" };

export default async function CheckEmailPage() {
  await redirectIfSignedIn();
  const { email, role } = await readNote();
  if (!email) redirect("/sign-in");
  const employer = role === "employer";
  return (
    <AuthShell offer="sign-in" aside={employer ? <EmployerNext /> : <StudentNext />}>
      <p className={styles.step}>Step 1 of 2</p>
      <h1>Confirm your email</h1>
      {env.emailMode === "code" ? (
        <>
          <p className={styles.lead}>We sent a 6-digit code to {email}.</p>
          <CodeForm />
        </>
      ) : (
        <p className={styles.lead}>We sent a link to {email}. Open it in this browser to continue.</p>
      )}
      <ResendForm />
      <p className={styles.fine}>
        Wrong address?{" "}
        <Link href={employer ? "/sign-up?for=company" : "/sign-up"} className={styles.link}>
          Change it
        </Link>
      </p>
    </AuthShell>
  );
}
