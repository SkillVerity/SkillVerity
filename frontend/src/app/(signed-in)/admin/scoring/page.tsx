import type { Metadata } from "next";
import { ScoringForm } from "@/components/app/admin-forms";
import { AppPage } from "@/components/app/app-page";
import { api, requireMe, type Scoring } from "@/lib/api";

export const metadata: Metadata = { title: "Scoring" };

export default async function ScoringPage() {
  const me = await requireMe("admin");
  const scoring = await api<Scoring>("/admin/scoring");
  return (
    <AppPage name={me.full_name} title="Scoring" intro="The same rules for every student. No one, including you, can change one person’s score." area="admin">
      <ScoringForm key={scoring.versions[0]?.id ?? 0} {...scoring} />
    </AppPage>
  );
}
