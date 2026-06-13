"use client";

import { forwardRef, InputHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export interface ThaiTextInputProps extends InputHTMLAttributes<HTMLInputElement> {
  thaiOnly?: boolean;
  allowNumbers?: boolean;
}

export const ThaiTextInput = forwardRef<HTMLInputElement, ThaiTextInputProps>(
  ({ thaiOnly = false, allowNumbers = false, className, onChange, ...props }, ref) => {
    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
      let value = e.target.value;

      if (thaiOnly) {
        // Allow Thai characters and optional numbers
        const thaiPattern = allowNumbers
          ? /[\u0E00-\u0E7F0-9\s]/g
          : /[\u0E00-\u0E7F\s]/g;
        value = value.match(thaiPattern)?.join("") || "";
      }

      if (onChange) {
        const syntheticEvent = {
          ...e,
          target: {
            ...e.target,
            value,
          },
        };
        onChange(syntheticEvent as React.ChangeEvent<HTMLInputElement>);
      }
    };

    return (
      <input
        ref={ref}
        onChange={handleChange}
        className={cn(
          "flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50",
          className
        )}
        {...props}
      />
    );
  }
);

ThaiTextInput.displayName = "ThaiTextInput";
