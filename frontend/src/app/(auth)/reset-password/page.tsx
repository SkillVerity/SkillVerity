import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { AuthShell, SampleScore } from "@/components/auth/auth-shell";
import styles from "@/components/auth/auth.module.css";
import { NewPasswordForm } from "@/components/auth/small-forms";
import { getMe } from "@/lib/api";
import { readNote } from "@/lib/sign-up-cookie";

export const metadata: Metadata = { title: "Choose a new password" };

export default async function ResetPasswordPage() {
  const me = await getMe();
  // Only reachable from the link in a reset email.
  if (!me || !(await readNote()).resetPassword) redirect("/forgot-password");
  return (
    <AuthShell offer="sign-out" aside={<SampleScore />}>
      <h1>Choose a new password</h1>
      <p className={styles.lead}>For {me.email}. Other devices will be signed out.</p>
      <NewPasswordForm />
    </AuthShell>
  );
}
