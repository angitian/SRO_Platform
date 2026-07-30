"use client";

import Link from "next/link";

const navItems = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/upload", label: "Upload" },
  { href: "/analysis", label: "Analysis" },
  { href: "/agents", label: "Agents" },
  { href: "/settings", label: "Settings" },
];

export function Navbar() {
  return (
    <nav className="border-b bg-background px-4 py-3">
      <div className="flex items-center gap-6">
        <Link href="/" className="font-bold text-lg">
          SRO Platform
        </Link>
        <div className="flex gap-4 text-sm">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="text-muted-foreground hover:text-foreground transition-colors"
            >
              {item.label}
            </Link>
          ))}
        </div>
      </div>
    </nav>
  );
}
