// Subject → color palette for the Timetable Studio grid.
// Deterministic hash so the same subject always gets the same color.

const PALETTE = [
  { bg: "bg-sky-100", border: "border-sky-300", text: "text-sky-800" },
  { bg: "bg-emerald-100", border: "border-emerald-300", text: "text-emerald-800" },
  { bg: "bg-amber-100", border: "border-amber-300", text: "text-amber-800" },
  { bg: "bg-rose-100", border: "border-rose-300", text: "text-rose-800" },
  { bg: "bg-violet-100", border: "border-violet-300", text: "text-violet-800" },
  { bg: "bg-teal-100", border: "border-teal-300", text: "text-teal-800" },
  { bg: "bg-indigo-100", border: "border-indigo-300", text: "text-indigo-800" },
  { bg: "bg-orange-100", border: "border-orange-300", text: "text-orange-800" },
  { bg: "bg-lime-100", border: "border-lime-300", text: "text-lime-800" },
  { bg: "bg-cyan-100", border: "border-cyan-300", text: "text-cyan-800" },
  { bg: "bg-fuchsia-100", border: "border-fuchsia-300", text: "text-fuchsia-800" },
  { bg: "bg-slate-100", border: "border-slate-300", text: "text-slate-700" },
];

// Special fixed colors for homeroom / grade-group activities.
export const ACTIVITY_STYLE = {
  bg: "bg-violet-50",
  border: "border-violet-300",
  text: "text-violet-700",
};

function hashString(s: string): number {
  let h = 0;
  for (let i = 0; i < s.length; i++) {
    h = (h * 31 + s.charCodeAt(i)) >>> 0;
  }
  return h;
}

export function subjectStyle(subject: string | null | undefined, isHomeroom?: boolean) {
  if (!subject) return PALETTE[11];
  if (isHomeroom) return ACTIVITY_STYLE;
  return PALETTE[hashString(subject) % PALETTE.length];
}
