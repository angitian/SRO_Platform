"use client";

import dynamic from "next/dynamic";

const WorkspaceSelectorClient = dynamic(() => import("./workspace-selector-client"), {
  ssr: false,
});

export default WorkspaceSelectorClient;
