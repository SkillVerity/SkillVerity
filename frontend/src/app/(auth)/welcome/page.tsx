import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { AuthShell, StudentNext } from "@/components/auth/auth-shell";
import styles from "@/components/auth/auth.module.css";
import { RoleForm } from "@/components/auth/small-forms";
import { getMe, HOME } from "@/lib/api";
import { createSupabase } from "@/lib/supabase";

export const metadata: Metadata = { title: "Welcome" };

export default async function WelcomePage() {
  const me = await getMe();
  if (!me) redirect("/sign-in");
  if (me.role) redirect(HOME[me.role]);
  const { data } = await (await createSupabase()).auth.getClaims();
  const metadata = data?.claims.user_metadata;
  return (
    <AuthShell offer="sign-out" aside={<StudentNext />}>
      <h1>How will you use SkillVerity?</h1>
      <p className={styles.lead}>You are signed in as {me.email}. This choice cannot be changed later.</p>
      <RoleForm fullName={String(metadata?.full_name ?? metadata?.name ?? "")} />
    </AuthShell>
  );
}
