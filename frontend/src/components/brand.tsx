type BrandProps = { size?: number; onDark?: boolean };

export function Brand({ size = 26, onDark = false }: BrandProps) {
  return (
    <span className="inline-flex items-center gap-[9px] leading-none tracking-[-0.03em] whitespace-nowrap">
      <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" className="-mt-0.5 flex-none">
        <path d="M.6 9.4h6.2l2.3 4.6-3.3 5.4z" fill={onDark ? "#fff" : "#0F3F2F"} />
        <path d="M6.8 20h5.8L23 3h-5.8z" fill={onDark ? "#A5E3C6" : "#0B7A55"} />
      </svg>
      <span>
        Skill<b className="font-semibold">Verity</b> AI
      </span>
    </span>
  );
}
