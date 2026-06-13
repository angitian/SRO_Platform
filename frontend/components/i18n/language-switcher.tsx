"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useLocale } from "@/lib/i18n/locale-provider";
import { locales, localeFlags, localeNames, Locale } from "@/lib/i18n/config";
import { Languages, ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";

export function LanguageSwitcher() {
  const { locale, setLocale } = useLocale();
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className="relative">
      <Button
        variant="ghost"
        size="icon"
        onClick={() => setIsOpen(!isOpen)}
        aria-label="Change language"
        aria-expanded={isOpen}
      >
        <Languages className="h-5 w-5" />
        <ChevronDown className="h-4 w-4 ml-1" />
      </Button>
      
      {isOpen && (
        <div className="absolute right-0 top-full mt-2 w-40 rounded-md border bg-background shadow-lg z-50">
          {locales.map((loc) => (
            <button
              key={loc}
              onClick={() => {
                setLocale(loc as Locale);
                setIsOpen(false);
              }}
              className={cn(
                "w-full px-3 py-2 text-left text-sm hover:bg-muted flex items-center",
                locale === loc && "bg-accent"
              )}
            >
              <span className="mr-2">{localeFlags[loc]}</span>
              {localeNames[loc]}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
