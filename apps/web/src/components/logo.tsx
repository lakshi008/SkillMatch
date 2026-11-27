export function Logo({ withText = true }: { withText?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2">
      <svg width="28" height="28" viewBox="0 0 32 32" aria-hidden>
        <defs>
          <linearGradient id="smg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#3ED8C3" />
            <stop offset="1" stopColor="#7E8CFF" />
          </linearGradient>
        </defs>
        <rect
          x="2"
          y="2"
          width="28"
          height="28"
          rx="9"
          fill="#161F38"
          stroke="url(#smg)"
          strokeWidth="1.5"
        />
        <circle cx="12" cy="13" r="3.2" fill="#3ED8C3" />
        <circle
          cx="20.5"
          cy="19.5"
          r="3.2"
          fill="none"
          stroke="#F4B35E"
          strokeWidth="1.6"
          strokeDasharray="2.4 1.6"
        />
        <path
          d="M14.4 15.2 L18.3 17.6"
          stroke="url(#smg)"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
      </svg>
      {withText && (
        <span className="font-display text-lg font-semibold tracking-tight">SkillMatch</span>
      )}
    </span>
  );
}
