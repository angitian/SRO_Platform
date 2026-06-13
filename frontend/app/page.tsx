import { Suspense } from "react";
import WorkspaceSelectorClient from "./workspace-selector-client";

export default function HomePage() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading workspace...</div>}>
      <WorkspaceSelectorClient />
    </Suspense>
  );
}
