"use client";

import { ReactNode } from "react";

export interface ResponsiveTypographyProps {
  children: ReactNode;
  as?: "h1" | "h2" | "h3" | "h4" | "h5" | "h6" | "p" | "span";
  size?: string;
  weight?: string;
  className?: string;
}

export function ResponsiveTypography({
  children,
  as: Component = "p",
  size = "text-base sm:text-lg lg:text-xl xl:text-2xl 2xl:text-3xl",
  weight = "font-normal",
  className = "",
}: ResponsiveTypographyProps) {
  const typographyClasses = [
    size,
    weight,
    className,
  ].filter(Boolean).join(" ");

  return (
    <Component className={typographyClasses}>
      {children}
    </Component>
  );
}
