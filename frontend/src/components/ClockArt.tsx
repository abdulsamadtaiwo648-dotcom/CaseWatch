// Decorative illustration from the design. Hidden from screen readers.
export default function ClockArt() {
  return (
    <svg viewBox="0 0 240 142" fill="none" aria-hidden="true" className="h-[142px] w-full">
      <defs>
        <pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r="1" fill="#7ea8a1" opacity=".47" />
        </pattern>
      </defs>
      <path fill="url(#grid)" d="M8 7h224v128H8z" />
      <circle cx="120" cy="71" r="59" fill="#dceee9" stroke="#a3c8bf" strokeDasharray="3 5" />
      <circle cx="120" cy="71" r="46" fill="#f7fcfa" stroke="#82b6ab" strokeWidth="1.3" />
      <path d="M120 25a46 46 0 0 1 46 46" stroke="#0e7c7b" strokeWidth="3" strokeLinecap="round" />
      <path d="M120 33v5m0 66v5M82 71h5m66 0h5" stroke="#69a79a" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M120 47v24l16 11" stroke="#0e7c7b" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="120" cy="71" r="3.5" fill="#0e7c7b" />
      <circle cx="174" cy="103" r="13" fill="#0e7c7b" stroke="#e7f3ef" strokeWidth="3" />
      <path d="m169.5 103 3 3 5-5.5" stroke="white" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M47 49h11m-5.5-5.5v11m130-24h12m-6-6v12M48 110h7m-3.5-3.5v7" stroke="#6b9e94" strokeWidth="1.3" strokeLinecap="round" />
    </svg>
  );
}
