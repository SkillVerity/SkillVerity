"use client";

import { useActionState, useId } from "react";
import { ErrorText, inputClass, primaryButton, smallButton } from "@/components/app/ui";
import type { ActionState } from "@/lib/action-tools";
import type { Company } from "@/lib/api";
import { decideCompany } from "@/lib/admin-actions";
import { submitCompany } from "@/lib/profile-actions";

function Input({ label, ...props }: { label: string } & React.ComponentProps<"input">) {
  const id = useId();
  return (
    <div className="flex min-w-0 flex-col gap-2">
      <label htmlFor={id} className="text-base font-semibold">
        {label}
      </label>
      <input {...props} id={id} className={inputClass} />
    </div>
  );
}

type CompanyState = ActionState & { values?: Record<string, string> };

/** Keeps what was typed, so a mistake never empties the form. */
async function sendAndKeep(_: CompanyState, form: FormData): Promise<CompanyState> {
  const values = Object.fromEntries([...form].map(([name, value]) => [name, String(value)]));
  return { ...(await submitCompany({}, form)), values };
}

export function CompanyForm({ company, emailDomain }: { company: Company | null; emailDomain: string }) {
  const [state, action, pending] = useActionState(sendAndKeep, {});
  const value = (name: "name" | "website" | "secp_number" | "city") => state.values?.[name] ?? company?.[name];

  return (
    <form action={action} className="flex flex-col gap-5">
      <div className="grid gap-5 sm:grid-cols-2">
        <Input label="Company name" name="name" autoComplete="organization" maxLength={160} defaultValue={value("name")} />
        <Input label="Website" name="website" autoComplete="url" maxLength={255} defaultValue={value("website")} />
        <Input label="SECP registration number" name="secp_number" maxLength={40} defaultValue={value("secp_number")} />
        <Input label="City" name="city" autoComplete="address-level2" maxLength={80} defaultValue={value("city")} />
      </div>
      {company && (
        <label className="flex items-start gap-3 text-base">
          <input type="checkbox" name="different_domain" className="mt-1 size-5 accent-forest" />
          Our website and our email ({emailDomain}) use different addresses, and both belong to the company.
        </label>
      )}
      <ErrorText>{state.error}</ErrorText>
      <button disabled={pending} className={primaryButton}>
        {pending ? "Sending" : company ? "Send again" : "Send for checking"}
      </button>
      <p className="text-base text-mute">Only our checking team sees the registration number.</p>
    </form>
  );
}

export function DecisionForm({ companyId, companyName }: { companyId: string; companyName: string }) {
  const id = useId();
  const [state, action, pending] = useActionState(decideCompany, {});
  return (
    <form action={action} aria-label={`Decision for ${companyName}`} className="flex flex-col gap-3">
      <input type="hidden" name="company_id" value={companyId} />
      <label htmlFor={id} className="text-base font-semibold">
        Note to the company
      </label>
      <textarea id={id} name="note" maxLength={500} rows={2} className={`${inputClass} py-3`} />
      <p className="text-base text-mute">Needed when you ask for details or turn it down.</p>
      <ErrorText>{state.error}</ErrorText>
      <div className="flex flex-wrap gap-2">
        <button name="decision" value="approved" disabled={pending} className={smallButton}>
          Verify
        </button>
        <button name="decision" value="needs_correction" disabled={pending} className={smallButton}>
          Ask for details
        </button>
        <button name="decision" value="rejected" disabled={pending} className={`${smallButton} text-red`}>
          Turn down
        </button>
      </div>
    </form>
  );
}
