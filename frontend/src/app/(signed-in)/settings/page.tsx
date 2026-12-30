import type { Metadata } from "next";
import { SOURCE_NAMES, SourceBody } from "@/components/app/first-day";
import { DeleteAccount, DetailsForm, Setting } from "@/components/app/settings-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, secondaryButton } from "@/components/app/ui";
import { requireMe } from "@/lib/api";
import { signOut } from "@/lib/auth-actions";
import { PROFILE_STEPS } from "@/lib/profile-steps";

export const metadata: Metadata = { title: "Settings" };

export default async function SettingsPage() {
  const me = await requireMe("student");
  const student = me.student!;
  return (
    <AppPage name={me.full_name} title="Settings" intro="Your profile, your connected work and who can see it." area="student">
      <div className="flex flex-col gap-6">
        <Panel className="px-[clamp(20px,2.8vw,40px)]">
          <DetailsForm name={me.full_name} student={student} />
        </Panel>
        <Panel className="px-[clamp(20px,2.8vw,40px)]">
          <Setting title="Connected work" hint="Your scores come from here. We read public projects, and private ones only if you pick them.">
            <div className="flex flex-col divide-y divide-line">
              {PROFILE_STEPS.map(({ id }) => (
                <div key={id} className="py-4 first:pt-0 last:pb-0">
                  <h3 className="mb-1 text-xl leading-snug font-semibold tracking-[-0.01em]">{SOURCE_NAMES[id]}</h3>
                  <SourceBody id={id} student={student} />
                </div>
              ))}
            </div>
          </Setting>
          <Setting title="Account" hint="Deleting your account removes your CV and scores.">
            <p className="text-base font-semibold">Email</p>
            <p className="mb-5 [overflow-wrap:anywhere]">{me.email}</p>
            <div className="flex flex-wrap items-start gap-3">
              <form action={signOut}>
                <button className={secondaryButton}>Sign out</button>
              </form>
              <DeleteAccount />
            </div>
          </Setting>
        </Panel>
      </div>
    </AppPage>
  );
}
