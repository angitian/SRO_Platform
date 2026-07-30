"use client";

interface AtRiskStudentsProps {
  students: any[];
  studentNameMap: Record<string, string>;
  showStudentNames: boolean;
}

export function AtRiskStudents({ students, studentNameMap, showStudentNames }: AtRiskStudentsProps) {
  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4 text-card-foreground">
      <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
        🚨 กลุ่มเสี่ยงซ่อมเสริม (Red Zone)
        {students.length > 0 && (
          <span className="text-xxs font-bold text-red-700 dark:text-red-300 bg-red-100 dark:bg-red-950/60 px-2 py-0.5 rounded-full">
            {students.length} คน
          </span>
        )}
      </h3>
      {students.length > 0 ? (
        <div className="max-h-[160px] overflow-y-auto pr-1 space-y-2">
          {students.map((stud: any, idx: number) => {
            const realName = studentNameMap[stud.anonymized_id];
            const displayName = showStudentNames && realName ? realName : (stud.anonymized_id || `Student #${idx + 1}`);
            return (
              <div key={idx} className="flex items-center justify-between text-xs bg-red-50/50 dark:bg-red-950/30 border border-red-100 dark:border-red-900/50 rounded-xl p-2.5">
                <div className="flex flex-col">
                  <span className="font-bold text-foreground">{displayName}</span>
                  {showStudentNames && realName && stud.anonymized_id && (
                    <span className="text-xxs text-muted-foreground font-mono">{stud.anonymized_id}</span>
                  )}
                </div>
                <span className="text-red-700 dark:text-red-400 font-bold bg-red-50 dark:bg-red-950/40 px-2 py-0.5 rounded border border-red-200 dark:border-red-900/50 shrink-0">
                  {stud.total_score} / {stud.max_score} คะแนน ({((stud.total_score / stud.max_score) * 100).toFixed(0)}%)
                </span>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="py-8 text-center text-muted-foreground text-xs flex flex-col items-center justify-center gap-2">
          <span className="text-lg">🎉</span>
          <p>ยินดีด้วย! ยังไม่มีนักเรียนในกลุ่มคะแนนต่ำกว่า 60%</p>
        </div>
      )}
    </div>
  );
}
