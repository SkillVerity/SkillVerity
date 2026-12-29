"use client";

import { primaryButton } from "@/components/app/ui";

export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return (
    <main className="flex min-h-screen flex-col items-start justify-center gap-4 bg-stone px-5 text-lg text-ink sm:px-10">
      <h1 className="text-4xl font-semibold tracking-[-0.04em]">This page could not load</h1>
      <p className="text-mute">Something went wrong on our side. Your details are safe.</p>
      <button type="button" onClick={reset} className={primaryButton}>
        Try again
      </button>
    </main>
  );
}
