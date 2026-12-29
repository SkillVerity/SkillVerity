import type { Metadata } from "next";
import { CompanyForm } from "@/components/app/company-forms";
import { CompanySettings, JoinButton, TeamForm } from "@/components/app/company-settings";
import { DeleteAccount, Setting } from "@/components/app/settings-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, secondaryButton, smallButton } from "@/components/app/ui";
import { api, requireMe, type Company, type Me, type TeamMember } from "@/lib/api";
import { signOut } from "@/lib/auth-actions";
import { removeFromTeam } from "@/lib/hiring-actions";
import { longDate } from "@/lib/sources";

export const metadata: Metadata = { title: "Your company" };

function heading(company: Company | null) {
  switch (company?.status) {
    case "needs_correction":
      return { title: "We need one correction", intro: "Change the details below, then send them again." };
    case "pending":
      return { title: `We are checking ${company.name}`, intro: "A person makes the final check. The result will show on this page." };
    case "rejected":
      return { title: `We could not verify ${company.name}`, intro: "This company cannot post jobs or see students." };
    default:
      return { title: "Tell us about your company", intro: "We check every company before it can see students." };
  }
}

export default async function CompanyPage() {
  const me = await requireMe("employer");
  if (me.company?.status === "approved") return <VerifiedCompany me={me} company={me.company} />;

  const { company } = me;
  const canEdit = !company || company.status === "needs_correction";
  return (
    <AppPage name={me.full_name} {...heading(company)}>
      <div className="flex max-w-3xl flex-col gap-6">
        {!company && me.team_invite && (
          <section className="rounded-2xl bg-peach px-5 py-6 sm:px-8">
            <PanelTitle>{me.team_invite} added you to its hiring team</PanelTitle>
            <p className="mt-2 mb-4">You can then see its candidates and decide together. Your name is saved with every decision.</p>
            <JoinButton />
          </section>
        )}
        {company?.review_note && (
          <p className="rounded-2xl bg-peach px-5 py-4 [overflow-wrap:anywhere] sm:px-8">{company.review_note}</p>
        )}
        <Panel className="px-5 py-6 sm:px-8">
          {canEdit ? (
            <CompanyForm company={company} emailDomain={me.email.split("@")[1] ?? me.email} />
          ) : (
            <>
              <PanelTitle>What you sent</PanelTitle>
              <dl className="mt-4 border-b border-line">
                {[
                  ["Work email", company.work_email],
                  ["Website", company.website],
                  ["SECP registration number", company.secp_number],
                  ["City", company.city],
                ].map(([name, value]) => (
                  <div key={name} className="flex flex-wrap justify-between gap-x-6 border-t border-line py-3">
                    <dt className="text-mute">{name}</dt>
                    <dd className="min-w-0 font-semibold [overflow-wrap:anywhere]">{value}</dd>
                  </div>
                ))}
              </dl>
            </>
          )}
        </Panel>
      </div>
    </AppPage>
  );
}

async function VerifiedCompany({ me, company }: { me: Me & { full_name: string }; company: Company }) {
  const team = await api<TeamMember[]>("/me/company/team");
  const domain = company.work_email.split("@")[1] ?? "";
  const matches = company.website === domain || company.website.endsWith(`.${domain}`);
  const row = "flex flex-wrap items-center justify-between gap-x-6 gap-y-2 py-3 first:pt-0 last:pb-0";
  const strong = "block text-xl leading-snug font-semibold tracking-[-0.01em] [overflow-wrap:anywhere]";

  return (
    <AppPage
      name={me.full_name}
      title={company.name}
      intro={`Verified company${company.approved_at ? ` since ${longDate.format(new Date(company.approved_at))}` : ""}`}
      area="employer"
    >
      <div className="flex flex-col gap-6">
        <Panel className="px-[clamp(20px,2.8vw,40px)]">
          <CompanySettings company={company} canEdit={me.owns_company} />
        </Panel>
        <Panel className="px-[clamp(20px,2.8vw,40px)]">
          <Setting title="Verification" hint="SkillVerity checks a company before it can see any student.">
            <ul className="divide-y divide-line">
              <li className={row}>
                <span className="min-w-0">
                  <span className={strong}>Registration number</span>
                  <span className="text-base text-mute">{company.secp_number}</span>
                </span>
                <b className="font-semibold">Checked</b>
              </li>
              <li className={row}>
                <span className="min-w-0 [overflow-wrap:anywhere]">
                  <span className={strong}>Work email</span>
                  <span className="text-base text-mute">
                    {company.work_email} {matches ? "matches your website" : "was checked by a person"}
                  </span>
                </span>
                <b className="font-semibold">Checked</b>
              </li>
            </ul>
          </Setting>
          <Setting title="Hiring team" hint="Each decision is recorded with the name of the person who made it.">
            <ul className="divide-y divide-line">
              {team.map((member) => (
                <li key={member.email} className={row}>
                  <span className="min-w-0">
                    <span className={strong}>{member.name ?? member.email}</span>
                    <span className="block text-base [overflow-wrap:anywhere] text-mute">{member.name ? member.email : "Has not joined yet"}</span>
                  </span>
                  <span className="flex items-center gap-4 text-base text-mute">
                    {member.owner ? "Owner" : member.joined && "Can decide"}
                    {me.owns_company && member.id && (
                      <form action={removeFromTeam}>
                        <input type="hidden" name="member_id" value={member.id} />
                        <button className={smallButton} aria-label={`Remove ${member.email}`}>
                          Remove
                        </button>
                      </form>
                    )}
                  </span>
                </li>
              ))}
            </ul>
            {me.owns_company && <TeamForm />}
          </Setting>
          <Setting
            title="Account"
            hint={me.owns_company ? "Deleting your account also deletes the company, its jobs and its record." : "Decisions you made stay in the company's record."}
          >
            <p className="text-base font-semibold">Email</p>
            <p className="mb-5 [overflow-wrap:anywhere]">{me.email}</p>
            <div className="flex flex-wrap items-start gap-3">
              <form action={signOut}>
                <button className={secondaryButton}>Sign out</button>
              </form>
              <DeleteAccount what={me.owns_company ? "your account, your company, its jobs and all its applications" : "your account"} />
            </div>
          </Setting>
        </Panel>
      </div>
    </AppPage>
  );
}
