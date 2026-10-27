import PublicScheduleViewer from "./viewer";

// /s/{token} — public timetable viewer (time_table.md §6.3).
// No login required — gated by the unguessable share token (ADR-0023).
// Server component wrapper keeps the client viewer in one file.
export default function PublicSchedulePage({ params }: { params: { token: string } }) {
  return <PublicScheduleViewer token={params.token} />;
}