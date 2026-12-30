interface SearBxngMarkProps {
  className?: string;
}

export function SearBxngMark({ className = 'w-5 h-5' }: SearBxngMarkProps) {
  return (
    <svg
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      <rect x="4" y="4" width="56" height="56" rx="14" fill="#2f6b7e" />
      <circle cx="29" cy="28" r="12.5" stroke="#ffffff" strokeWidth="5" />
      <path
        d="M38.5 37.5L49 48"
        stroke="#ffffff"
        strokeWidth="6"
        strokeLinecap="round"
      />
      <path
        d="M45.5 15.5L47.3 20.2L52 22L47.3 23.8L45.5 28.5L43.7 23.8L39 22L43.7 20.2L45.5 15.5Z"
        fill="#c05f3d"
      />
    </svg>
  );
}
