import type { Metadata } from "next";
import Link from "next/link";
import { primaryButton } from "@/components/app/ui";

export const metadata: Metadata = { title: "Page not found" };

export default function NotFoundPage() {
  return (
    <main className="flex min-h-screen flex-col items-start justify-center gap-4 bg-stone px-5 text-lg text-ink sm:px-10">
      <h1 className="text-4xl font-semibold tracking-[-0.04em]">Page not found</h1>
      <p className="text-mute">The address may be wrong, or the page has moved.</p>
      <Link href="/" className={primaryButton}>
        Go to the homepage
      </Link>
    </main>
  );
}
