/**
 * Lightweight CSV export helper — no external dependency.
 *
 * Why not `xlsx`: the dep is already in package.json but pulling it in for
 * a flat user list is overkill (bundle + parsing overhead). A Blob-based
 * CSV download is ~20 lines, works in all modern browsers, and opens
 * directly in Excel/Google Sheets with Thai text intact (UTF-8 BOM).
 */

interface CsvColumn<T> {
  header: string;
  accessor: (row: T) => string | number | boolean | null | undefined;
}

/**
 * Export an array of rows to a CSV file and trigger a browser download.
 *
 * @param rows    Data rows to export.
 * @param columns Column definitions (header label + accessor).
 * @param filename Download filename (without extension).
 */
export function exportToCsv<T>(
  rows: T[],
  columns: CsvColumn<T>[],
  filename: string,
): void {
  // UTF-8 BOM so Excel detects encoding and renders Thai correctly.
  const BOM = "\uFEFF";
  const escape = (val: unknown): string => {
    const s = val == null ? "" : String(val);
    // Quote fields containing comma, quote, or newline; escape quotes.
    if (/[",\n\r]/.test(s)) {
      return `"${s.replace(/"/g, '""')}"`;
    }
    return s;
  };

  const headerLine = columns.map((c) => escape(c.header)).join(",");
  const dataLines = rows.map((row) =>
    columns.map((c) => escape(c.accessor(row))).join(","),
  );
  const csv = BOM + [headerLine, ...dataLines].join("\r\n");

  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${filename}.csv`;
  link.click();
  URL.revokeObjectURL(url);
}
