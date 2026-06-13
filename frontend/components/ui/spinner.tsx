import * as React from "react";
import { cn } from "@/lib/utils";

export interface SpinnerProps extends React.HTMLAttributes<HTMLDivElement> {
  size?: "sm" | "md" | "lg";
}

const Spinner = React.forwardRef<HTMLDivElement, SpinnerProps>(
  ({ className, size = "md", ...props }, ref) => {
    return (
      <div
        ref={ref}
        className={cn("flex items-center justify-center", className)}
        {...props}
      >
        <div
          className={cn(
            "animate-spin rounded-full border-2 border-current border-t-transparent",
            {
              "h-4 w-4": size === "sm",
              "h-6 w-6": size === "md",
              "h-8 w-8": size === "lg",
            }
          )}
        />
      </div>
    );
  }
);
Spinner.displayName = "Spinner";

export { Spinner };
