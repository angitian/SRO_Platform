"use client";

interface ScoreStatCardsProps {
  statistics: any;
}

export function ScoreStatCards({ statistics }: ScoreStatCardsProps) {
  if (!statistics) return null;

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div className="bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-100 dark:border-emerald-900/50 rounded-2xl p-4 text-center">
        <p className="text-xxs text-emerald-600 dark:text-emerald-400 font-bold">ค่าเฉลี่ยคะแนน</p>
        <p className="text-2xl font-bold text-emerald-700 dark:text-emerald-400 mt-1">{typeof statistics.mean === "number" ? statistics.mean.toFixed(1) : "-"}</p>
      </div>
      <div className="bg-blue-50 dark:bg-blue-950/40 border border-blue-100 dark:border-blue-900/50 rounded-2xl p-4 text-center">
        <p className="text-xxs text-blue-600 dark:text-blue-400 font-bold">ส่วนเบี่ยงเบนมาตรฐาน (SD)</p>
        <p className="text-2xl font-bold text-blue-700 dark:text-blue-400 mt-1">{typeof statistics.sd === "number" ? statistics.sd.toFixed(2) : "-"}</p>
      </div>
      <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-100 dark:border-amber-900/50 rounded-2xl p-4 text-center">
        <p className="text-xxs text-amber-600 dark:text-amber-400 font-bold">อัตราการผ่านเกณฑ์</p>
        <p className="text-2xl font-bold text-amber-700 dark:text-amber-400 mt-1">{typeof statistics.pass_rate === "number" ? statistics.pass_rate.toFixed(0) : "-"}%</p>
      </div>
      <div className="bg-purple-50 dark:bg-purple-950/40 border border-purple-100 dark:border-purple-900/50 rounded-2xl p-4 text-center">
        <p className="text-xxs text-purple-600 dark:text-purple-400 font-bold">คะแนนสูงสุด / ต่ำสุด</p>
        <p className="text-xl font-bold text-purple-700 dark:text-purple-400 mt-1.5">
          {statistics.max ?? "-"} / {statistics.min ?? "-"}
        </p>
      </div>
    </div>
  );
}
