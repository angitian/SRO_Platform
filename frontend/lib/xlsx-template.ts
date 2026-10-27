// ดาวน์โหลด Excel template — SheetJS aoa → .xlsx (dynamic import เหมือน readStaffFile)
export async function downloadTemplateXlsx(
  filename: string,
  aoa: (string | number)[][],
): Promise<void> {
  const XLSX = await import("xlsx");
  const ws = XLSX.utils.aoa_to_sheet(aoa);
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, "Sheet1");
  XLSX.writeFile(wb, filename);
}
