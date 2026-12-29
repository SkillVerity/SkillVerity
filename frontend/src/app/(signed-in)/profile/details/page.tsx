import type { Metadata } from "next";
import { DetailsForm } from "@/components/app/details-form";
import { AppPage } from "@/components/app/app-page";
import { api, ApiError, requireMe, type CvDraft } from "@/lib/api";

export const metadata: Metadata = { title: "Your details" };

/** What fixed rules find in the CV, or why it could not be read. */
async function readCv(): Promise<{ draft?: CvDraft; problem?: string }> {
  try {
    return { draft: await api<CvDraft>("/me/cv/read", { method: "POST", json: {} }) };
  } catch (error) {
    if (error instanceof ApiError) return { problem: error.message };
    throw error;
  }
}

export default async function DetailsPage({ searchParams }: PageProps<"/profile/details">) {
  const me = await requireMe("student");
  const student = me.student!;
  const fromCv = (await searchParams).from === "cv" && student.cv !== null;
  const [{ draft, problem }, ai] = await Promise.all([
    fromCv ? readCv() : Promise.resolve({ draft: undefined, problem: undefined }),
    api<{ ready: boolean; service: string }>("/me/ai"),
  ]);

  return (
    <AppPage
      name={me.full_name}
      title={fromCv ? "Check your details" : "Your details"}
      intro={
        draft
          ? "We filled in what we could read from your CV. Correct it, add the rest, then save."
          : "Employers see these next to your scores when you apply."
      }
      area="student"
      back={{ label: "Profile", href: "/profile" }}
    >
      {problem && (
        <p role="alert" className="mb-6 rounded-2xl bg-peach px-5 py-4 sm:px-8">
          {problem}
        </p>
      )}
      <DetailsForm
        start={{
          full_name: me.full_name,
          // What the student saved before stays. The CV only fills in what is still empty.
          contact_email: student.contact_email || draft?.contact_email || me.email,
          phone: student.phone || draft?.phone || "",
          city: student.city || draft?.city || "",
          goal: student.goal ?? draft?.goal ?? null,
          has_degree: student.has_degree ?? draft?.has_degree ?? null,
          education: student.education || draft?.education || "",
          years_experience: String(student.years_experience ?? draft?.years_experience ?? 0),
          about: student.about || draft?.about || "",
          experience: student.experience,
        }}
        skills={draft?.skills ?? []}
        aiService={ai.ready && student.cv && !problem ? ai.service : null}
        filled={Boolean(draft)}
      />
    </AppPage>
  );
}
