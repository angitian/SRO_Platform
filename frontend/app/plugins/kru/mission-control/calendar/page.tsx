import { Suspense } from "react";
import { CalendarFocusView } from "@/components/kru/mission-control/calendar-focus-view";

export default function MissionCalendarPage() {
  return (
    <Suspense fallback={<div className="p-6 text-center">กำลังโหลดปฏิทิน...</div>}>
      <CalendarFocusView />
    </Suspense>
  );
}
