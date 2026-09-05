import { Locale, localeConfigs } from "./config";

// Load translations dynamically
const translations: Record<Locale, any> = {
  th: () => import("./translations/th.json"),
  en: () => import("./translations/en.json"),
};

let currentTranslations: any = null;

export async function loadTranslations(locale: Locale): Promise<any> {
  const translationsModule = await translations[locale]();
  currentTranslations = translationsModule.default;
  return currentTranslations;
}

export function getTranslations(): any {
  return currentTranslations;
}

export function t(key: string, params?: Record<string, string | number>): string {
  if (!currentTranslations) return key;

  const keys = key.split(".");
  let value = currentTranslations;

  for (const k of keys) {
    if (value && typeof value === "object" && k in value) {
      value = value[k];
    } else {
      return key;
    }
  }

  if (typeof value === "string") {
    return value.replace(/\{(\w+)\}/g, (match, param) => {
      return params?.[param] !== undefined ? String(params[param]) : match;
    });
  }

  return key;
}

// Date formatting
export function formatDate(date: Date | string, locale: Locale): string {
  const dateObj = typeof date === "string" ? new Date(date) : date;
  const config = localeConfigs[locale];

  return new Intl.DateTimeFormat(locale, {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(dateObj);
}

export function formatDateTime(date: Date | string, locale: Locale): string {
  const dateObj = typeof date === "string" ? new Date(date) : date;
  const config = localeConfigs[locale];

  return new Intl.DateTimeFormat(locale, {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(dateObj);
}

// Thai Buddhist calendar year conversion
export function formatThaiDate(date: Date | string): string {
  const dateObj = typeof date === "string" ? new Date(date) : date;
  const buddhistYear = dateObj.getFullYear() + 543;

  return new Intl.DateTimeFormat("th-TH", {
    year: "numeric",
    month: "long",
    day: "numeric",
    calendar: "buddhist",
  }).format(dateObj).replace(/\d{4}/, String(buddhistYear));
}

// Number formatting
export function formatNumber(
  value: number,
  locale: Locale,
  options?: Intl.NumberFormatOptions
): string {
  const config = localeConfigs[locale];
  return new Intl.NumberFormat(locale, { ...config.numberFormat, ...options }).format(
    value
  );
}

// Thai number formatting (using Thai numerals)
export function formatThaiNumber(value: number): string {
  const thaiNumerals = ["๐", "๑", "๒", "๓", "๔", "๕", "๖", "๗", "๘", "๙"];
  return value
    .toString()
    .split("")
    .map((digit) => (digit === "." ? "." : thaiNumerals[parseInt(digit)]))
    .join("");
}

// Currency formatting
export function formatCurrency(
  value: number,
  locale: Locale,
  currency?: string
): string {
  const config = localeConfigs[locale];
  return new Intl.NumberFormat(locale, {
    style: "currency",
    currency: currency || config.currency,
  }).format(value);
}

// Thai Baht text conversion
export function formatBahtText(amount: number): string {
  const bahtText = [
    "",
    "หนึ่ง",
    "สอง",
    "สาม",
    "สี่",
    "ห้า",
    "หก",
    "เจ็ด",
    "แปด",
    "เก้า",
  ];
  const unitText = ["", "สิบ", "ร้อย", "พัน", "หมื่น", "แสน", "ล้าน"];

  if (amount === 0) return "ศูนย์บาทถ้วน";

  const satang = Math.round((amount % 1) * 100);
  const baht = Math.floor(amount);

  let result = "";

  // Convert baht
  if (baht > 0) {
    const bahtStr = convertNumberToThai(baht, bahtText, unitText);
    result = `${bahtStr}บาท`;
  }

  // Convert satang
  if (satang > 0) {
    const satangStr = convertNumberToThai(satang, bahtText, unitText);
    result += `${satangStr}สตางค์`;
  } else if (baht > 0) {
    result += "ถ้วน";
  }

  return result;
}

function convertNumberToThai(
  num: number,
  text: string[],
  unit: string[]
): string {
  if (num === 0) return "";

  const digits = num.toString().split("").map(Number);
  let result = "";
  const length = digits.length;

  for (let i = 0; i < length; i++) {
    const digit = digits[i]!;
    const unitIndex = length - i - 1;

    if (digit === 0) continue;

    // Special case for 20 (ยี่สิบ)
    if (digit === 2 && unitIndex === 1) {
      result += "ยี่";
    }
    // Special case for 1 in tens place (เอ็ดสิบ)
    else if (digit === 1 && unitIndex === 1 && length > 1) {
      result += "";
    }
    // Regular case
    else {
      result += text[digit];
    }

    result += unit[unitIndex];
  }

  return result;
}

// Time zone handling
export function formatInTimeZone(
  date: Date | string,
  timeZone: string,
  locale: Locale
): string {
  const dateObj = typeof date === "string" ? new Date(date) : date;
  return new Intl.DateTimeFormat(locale, {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(dateObj);
}

// Relative time formatting
export function formatRelativeTime(
  date: Date | string,
  locale: Locale,
  baseDate: Date = new Date()
): string {
  const dateObj = typeof date === "string" ? new Date(date) : date;
  const diffMs = dateObj.getTime() - baseDate.getTime();
  const diffSeconds = Math.floor(diffMs / 1000);
  const diffMinutes = Math.floor(diffSeconds / 60);
  const diffHours = Math.floor(diffMinutes / 60);
  const diffDays = Math.floor(diffHours / 24);

  const rtf = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });

  if (Math.abs(diffDays) > 0) {
    return rtf.format(diffDays, "day");
  } else if (Math.abs(diffHours) > 0) {
    return rtf.format(diffHours, "hour");
  } else if (Math.abs(diffMinutes) > 0) {
    return rtf.format(diffMinutes, "minute");
  } else {
    return rtf.format(diffSeconds, "second");
  }
}
