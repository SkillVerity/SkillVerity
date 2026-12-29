import type { Metadata } from "next";
import { AuthShell, SampleScore } from "@/components/auth/auth-shell";
import styles from "@/components/auth/auth.module.css";
import { ProviderButtons } from "@/components/auth/provider-buttons";
import { SignInForm } from "@/components/auth/sign-in-form";
import { redirectIfSignedIn } from "@/lib/api";
import { enabledProviders } from "@/lib/providers";

export const metadata: Metadata = { title: "Sign in" };

const NOTICES = new Map([
  ["confirmed", "If you just confirmed your email, sign in to continue."],
  ["expired", "That link is too old or was already used. Sign in, or ask for a new one."],
  ["failed", "That sign-in did not finish. Please try again."],
]);

export default async function SignInPage({ searchParams }: PageProps<"/sign-in">) {
  await redirectIfSignedIn();
  const { notice } = await searchParams;
  const message = NOTICES.get(String(notice));
  return (
    <AuthShell offer="sign-up" aside={<SampleScore />}>
      <h1>Sign in</h1>
      {message && (
        <p className={styles.note} role="status">
          {message}
        </p>
      )}
      <ProviderButtons providers={await enabledProviders()} />
      <SignInForm />
      <p className={styles.fine}>Students and companies sign in here. We open the right area for your account.</p>
    </AuthShell>
  );
}
