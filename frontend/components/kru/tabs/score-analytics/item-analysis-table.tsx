"use client";

interface ItemAnalysisTableProps {
  itemAnalysis: any[];
}

export function ItemAnalysisTable({ itemAnalysis }: ItemAnalysisTableProps) {
  if (!itemAnalysis || itemAnalysis.length === 0) return null;

  const hasValidData = itemAnalysis.some((ia: any) =>
    (ia.mean !== undefined && ia.mean !== null && ia.mean > 0) ||
    (ia.pct !== undefined && ia.pct !== null && ia.pct > 0)
  );

  if (!hasValidData) {
    return (
      <div className="bg-muted/50 border border-border rounded-2xl p-5 text-center space-y-2">
        <p className="text-sm font-bold text-foreground">📊 ผลการวิเคราะห์รายข้อสอบ</p>
        <p className="text-xs text-muted-foreground leading-relaxed max-w-lg mx-auto">
          รายงานนี้อัปโหลดในรูปแบบคะแนนสอบรวม (Total Score Sheet) ระบบจึงแสดงผลการวิเคราะห์ระดับความสำเร็จและการกระจายผลสัมฤทธิ์ภาพรวมได้ครบถ้วน แต่ไม่สามารถประมวลผลค่าสถิติหรือดัชนีจำแนกแบบแยกรายข้อสอบได้
        </p>
      </div>
    );
  }

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm space-y-4">
      <h3 className="text-sm font-bold text-foreground">วิเคราะห์คุณภาพข้อสอบแยกข้อ</h3>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground">ข้อสอบ</th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground">คะแนนเฉลี่ย</th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground">สัดส่วนตอบถูก (%)</th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground">อัตราผ่าน (%)</th>
            </tr>
          </thead>
          <tbody>
            {itemAnalysis.map((ia: any, i: number) => (
              <tr key={i} className="border-t border-border/50 hover:bg-muted/30">
                <td className="px-3 py-2.5 text-foreground font-medium">{ia.item_label || ia.question_no || `ข้อ ${i + 1}`}</td>
                <td className="text-center px-3 py-2.5 text-muted-foreground">{typeof ia.mean === "number" ? ia.mean.toFixed(2) : "-"}</td>
                <td className="text-center px-3 py-2.5 text-muted-foreground font-semibold">{typeof ia.pct === "number" ? ia.pct.toFixed(0) : "-"}%</td>
                <td className="text-center px-3 py-2.5 text-muted-foreground">{typeof ia.correct_rate === "number" ? ia.correct_rate.toFixed(0) : "-"}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
