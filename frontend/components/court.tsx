export function Shuttle() {
  return (
    <svg
      viewBox="0 0 64 64"
      fill="none"
      stroke="currentColor"
      strokeWidth="3.5"
      strokeLinejoin="round"
      aria-hidden
    >
      <g transform="rotate(40 32 32)">
        <path d="M22 40 10 10l11 3L32 5l11 8 11-3-12 30Z M21 13l7 27m15-27-7 27M32 6v34M17 28h30" />
        <path fill="currentColor" d="M22 46h20v3a10 10 0 0 1-20 0Z" />
      </g>
    </svg>
  );
}

export function Court() {
  return (
    <svg className="court" viewBox="0 0 520 290" fill="none" aria-hidden>
      <defs>
        <pattern id="mesh" width="5" height="5" patternUnits="userSpaceOnUse">
          <path d="M5 0H0V5" stroke="#b7d8c6" strokeWidth=".8" />
        </pattern>
        <linearGradient id="floor" x2="0" y2="1">
          <stop stopColor="#1469ae" />
          <stop offset="1" stopColor="#0f315f" />
        </linearGradient>
      </defs>
      <g
        transform="matrix(.81 .32 -.68 .4 329 32)"
        stroke="#a6e2ff"
        strokeWidth="2.6"
      >
        <rect width="240" height="455" fill="url(#floor)" />
        <path d="M15 0v455M225 0v455M0 28h240M0 427h240M0 152h240M0 303h240M120 0v152m0 151v152" />
      </g>
      <path d="M174 123v-55l195 77v55Z" fill="url(#mesh)" />
      <path d="M174 126V68l195 77v57" stroke="white" strokeWidth="3.5" />
      <path
        d="M101 219Q270 -82 385 142"
        stroke="#cefa32"
        strokeWidth="2"
        strokeDasharray="6 7"
      />
      <ellipse cx="101" cy="219" rx="20" ry="10" fill="#cefa32" opacity=".3" />
      <ellipse cx="101" cy="219" rx="8" ry="4" fill="#cefa32" />
      <g transform="translate(257 48) rotate(63)" fill="#cefa32">
        <path d="M-11 6-25-28l14 2 11-8 11 8 14-2L11 6Z" />
        <path d="M-10 10h20a10 10 0 0 1-20 0" />
        <path
          d="M-11-26-4 6m15-32L4 6M0-32V6M-17-9h34"
          stroke="#35548a"
          strokeWidth="2"
        />
      </g>
    </svg>
  );
}
