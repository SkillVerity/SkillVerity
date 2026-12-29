import type { Metadata } from "next";
import Link from "next/link";
import { AuthShell, SampleScore } from "@/components/auth/auth-shell";
import styles from "@/components/auth/auth.module.css";
import { ForgotForm } from "@/components/auth/small-forms";

export const metadata: Metadata = { title: "Reset your password" };

export default function ForgotPasswordPage() {
  return (
    <AuthShell offer="sign-up" aside={<SampleScore />}>
      <h1>Reset your password</h1>
      <p className={styles.lead}>Enter the email you signed up with. We will send you a link.</p>
      <ForgotForm />
      <p className={styles.fine}>
        <Link href="/sign-in" className={styles.link}>
          Back to sign in
        </Link>
      </p>
    </AuthShell>
  );
}
