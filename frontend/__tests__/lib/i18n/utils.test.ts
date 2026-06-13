import { formatDate, formatNumber, formatCurrency, formatThaiDate } from "@/lib/i18n/utils";

describe("i18n Utils", () => {
  describe("formatDate", () => {
    it("formats date in Thai locale", () => {
      const date = new Date("2024-01-15");
      const result = formatDate(date, "th");
      expect(result).toMatch(/15/);
    });

    it("formats date in English locale", () => {
      const date = new Date("2024-01-15");
      const result = formatDate(date, "en");
      expect(result).toMatch(/01/);
    });
  });

  describe("formatNumber", () => {
    it("formats number in Thai locale", () => {
      const result = formatNumber(1234.56, "th");
      expect(result).toContain("1,234");
    });

    it("formats number in English locale", () => {
      const result = formatNumber(1234.56, "en");
      expect(result).toContain("1,234");
    });

    it("formats number with custom options", () => {
      const result = formatNumber(1234.56, "en", { minimumFractionDigits: 2 });
      expect(result).toBe("1,234.56");
    });
  });

  describe("formatCurrency", () => {
    it("formats currency in Thai locale", () => {
      const result = formatCurrency(1234.56, "th");
      expect(result).toContain("฿");
    });

    it("formats currency in English locale", () => {
      const result = formatCurrency(1234.56, "en");
      expect(result).toContain("$");
    });
  });

  describe("formatThaiDate", () => {
    it("formats date with Buddhist calendar", () => {
      const date = new Date("2024-01-15");
      const result = formatThaiDate(date);
      expect(result).toContain("2567"); // 2024 + 543 = 2567
    });
  });
});
