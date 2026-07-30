import * as React from "react";
import { cn } from "@/lib/utils";

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?:
    | "default"
    | "secondary"
    | "destructive"
    | "outline"
    | "success"
    | "warning"
    | "bloom-remember"
    | "bloom-understand"
    | "bloom-apply"
    | "bloom-analyze"
    | "bloom-evaluate"
    | "bloom-create";
}

function Badge({ className, variant = "default", ...props }: BadgeProps) {
  return (
    <div
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2",
        {
          "border-transparent bg-primary text-primary-foreground hover:bg-primary/80":
            variant === "default",
          "border-transparent bg-secondary text-secondary-foreground hover:bg-secondary/80":
            variant === "secondary",
          "border-transparent bg-destructive text-destructive-foreground hover:bg-destructive/80":
            variant === "destructive",
          "text-foreground border-border": variant === "outline",
          "border-transparent bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-300":
            variant === "success",
          "border-transparent bg-amber-100 text-amber-800 dark:bg-amber-900/60 dark:text-amber-300":
            variant === "warning",
          "border-transparent bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300":
            variant === "bloom-remember",
          "border-transparent bg-yellow-100 text-yellow-800 dark:bg-yellow-950 dark:text-yellow-300":
            variant === "bloom-understand",
          "border-transparent bg-orange-100 text-orange-800 dark:bg-orange-950 dark:text-orange-300":
            variant === "bloom-apply",
          "border-transparent bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300":
            variant === "bloom-analyze",
          "border-transparent bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300":
            variant === "bloom-evaluate",
          "border-transparent bg-pink-100 text-pink-800 dark:bg-pink-950 dark:text-pink-300":
            variant === "bloom-create",
        },
        className
      )}
      {...props}
    />
  );
}

export { Badge };
