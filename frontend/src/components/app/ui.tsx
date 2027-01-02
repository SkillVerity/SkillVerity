const BUTTON =
  "inline-flex items-center justify-center rounded-[10px] border px-6 text-center font-semibold leading-tight transition-colors disabled:opacity-60 motion-reduce:transition-none";
export const primaryButton = `${BUTTON} min-h-13 border-transparent bg-forest text-white enabled:hover:bg-forest-hover`;
export const secondaryButton = `${BUTTON} min-h-13 border-edge bg-white text-ink enabled:hover:bg-stone`;
export const smallButton = `${BUTTON} min-h-11 border-edge bg-white px-4 text-base text-ink enabled:hover:bg-stone`;
export const inputClass =
  "min-h-13 w-full rounded-[10px] border border-edge bg-white px-4 aria-invalid:border-2 aria-invalid:border-red";
const CHOICE =
  "rounded-[10px] bg-white px-3 text-base leading-tight font-semibold inset-ring inset-ring-line enabled:hover:bg-stone aria-pressed:inset-ring-2 aria-pressed:inset-ring-ink";
export const choiceClass = `${CHOICE} min-h-13`;
export const smallChoice = `${CHOICE} min-h-11`;
/** The same look for a link that chooses what a page shows. */
export const choiceLink = `${smallChoice} inline-flex items-center px-4 hover:bg-stone aria-[current=page]:inset-ring-2 aria-[current=page]:inset-ring-ink`;

export function Panel({ className = "", children }: { className?: string; children: React.ReactNode }) {
  return <section className={`rounded-2xl border border-line bg-white ${className}`}>{children}</section>;
}

export function PanelTitle({ children }: { children: React.ReactNode }) {
  return <h2 className="text-2xl leading-tight font-semibold tracking-[-0.02em]">{children}</h2>;
}

export function ErrorText({ children }: { children?: React.ReactNode }) {
  return (
    <p role="alert" className="text-base font-medium text-red empty:hidden">
      {children}
    </p>
  );
}

/** The small sign on everything that AI added. Put it in the corner of that part. */
export function AiMark() {
  return (
    <span title="Added by AI" className="inline-flex h-6 flex-none items-center rounded-md bg-forest px-1.5 text-sm leading-none font-semibold text-white">
      AI<span className="sr-only"> added this</span>
    </span>
  );
}

/** Short facts about a check, such as what was left out of it. */
export function Notes({ notes }: { notes: string[] }) {
  return notes.map((note) => (
    <p key={note} className="rounded-2xl border border-line bg-white px-[clamp(20px,2.8vw,40px)] py-4 text-base text-mute [overflow-wrap:anywhere]">
      {note}
    </p>
  ));
}
