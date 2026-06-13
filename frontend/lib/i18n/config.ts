export const defaultLocale = "th";
export const locales = ["th", "en"] as const;
export type Locale = (typeof locales)[number];

export const localeNames: Record<Locale, string> = {
  th: "ไทย",
  en: "English",
};

export const localeFlags: Record<Locale, string> = {
  th: "🇹🇭",
  en: "🇬🇧",
};

export const isRTL: Record<Locale, boolean> = {
  th: false,
  en: false,
};

export const localeConfigs: Record<
  Locale,
  {
    name: string;
    flag: string;
    rtl: boolean;
    dateFormat: string;
    timeFormat: string;
    currency: string;
    numberFormat: Intl.NumberFormatOptions;
  }
> = {
  th: {
    name: "ไทย",
    flag: "🇹🇭",
    rtl: false,
    dateFormat: "DD/MM/YYYY",
    timeFormat: "HH:mm",
    currency: "THB",
    numberFormat: {
      style: "decimal",
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
    },
  },
  en: {
    name: "English",
    flag: "🇬🇧",
    rtl: false,
    dateFormat: "MM/DD/YYYY",
    timeFormat: "HH:mm",
    currency: "USD",
    numberFormat: {
      style: "decimal",
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
    },
  },
};
