import type { Metadata } from "next";
import { CompanyForm } from "@/components/app/company-forms";
import { AppPage, Panel, PanelTitle } from "@/components/app/ui";
import { requireMe, type Company } from "@/lib/api";

export const metadata: Metadata = { title: "Your company" };

function heading(company: Company | null) {
  switch (company?.status) {
    case undefined:
      return { title: "Tell us about your company", intro: "We check every company before it can see students." };
    case "needs_correction":
      return { title: "We need one correction", intro: "Change the details below, then send them again." };
    case "pending":
      return { title: `We are checking ${company!.name}`, intro: "A person makes the final check. The result will show on this page." };
    case "approved":
      return { title: `${company!.name} is verified`, intro: "You can post jobs now. Seeing candidates opens soon." };
    case "rejected":
      return { title: `We could not verify ${company!.name}`, intro: "This company cannot post jobs or see students." };
  }
}

export default async function CompanyPage() {
  const me = await requireMe("employer");
  const { company } = me;
  const { title, intro } = heading(company);
  const canEdit = !company || company.status === "needs_correction";

  return (
    <AppPage name={me.full_name} title={title} intro={intro} current={company?.status === "approved" ? "/company" : undefined}>
      <div className="flex max-w-3xl flex-col gap-6">
        {company?.review_note && (
          <p className="rounded-2xl bg-peach px-5 py-4 [overflow-wrap:anywhere] sm:px-8">{company.review_note}</p>
        )}
        <Panel className="px-5 py-6 sm:px-8">
          {canEdit ? (
            <CompanyForm company={company} emailDomain={me.email.split("@")[1] ?? me.email} />
          ) : (
            <>
              <PanelTitle>What you sent</PanelTitle>
              <CompanyFacts company={company} />
            </>
          )}
        </Panel>
      </div>
    </AppPage>
  );
}

function CompanyFacts({ company }: { company: Company }) {
  const facts = [
    ["Work email", company.work_email],
    ["Website", company.website],
    ["SECP registration number", company.secp_number],
    ["City", company.city],
  ];
  return (
    <dl className="mt-4 border-b border-line">
      {facts.map(([name, value]) => (
        <div key={name} className="flex flex-wrap justify-between gap-x-6 border-t border-line py-3">
          <dt className="text-mute">{name}</dt>
          <dd className="min-w-0 font-semibold [overflow-wrap:anywhere]">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
