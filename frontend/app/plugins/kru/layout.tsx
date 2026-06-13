"use client";

import { KruLayout } from "@/components/kru/kru-layout";

export default function KruPluginLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <KruLayout>{children}</KruLayout>;
}
