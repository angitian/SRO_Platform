"use client";

import { useState } from "react";
import { CheckCircle, AlertCircle, Lightbulb, Target, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

interface ExtractedObjective {
  id: string;
  title: string;
  bloomLevel: string;
  confidence: number;
}

interface HITLPanelProps {
  contextTitle?: string;
  objectives?: ExtractedObjective[];
  onConfirm?: (data: HITLFormData) => void;
}

export interface HITLFormData {
  planTitle: string;
  objectives: string;
  strengths: string;
  weaknesses: string;
  rubricCriteria: string;
  verified: boolean;
}

export function HITLPanel({ contextTitle = "คณิตศาสตร์ ม.1/1 · แท็บข้อสอบ", objectives = [] }: HITLPanelProps) {
  const [formData, setFormData] = useState<HITLFormData>({
    planTitle: "",
    objectives: "",
    strengths: "",
    weaknesses: "",
    rubricCriteria: "",
    verified: false,
  });
  const [saved, setSaved] = useState(false);

  const canConfirm = formData.planTitle && formData.objectives;

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  const bloomLabel: Record<string, string> = {
    remember: "จำ",
    understand: "เข้าใจ",
    apply: "ประยุกต์",
    analyze: "วิเคราะห์",
    evaluate: "ประเมิน",
    create: "สร้างสรรค์",
  };

  return (
    <Card className="p-4 h-full">
      <p className="text-xs font-semibold text-muted-foreground uppercase mb-3">
        🤖 AI Extraction & ตรวจสอบ
      </p>

      {/* Context Breadcrumb */}
      <div className="bg-gradient-to-r from-purple-50 to-indigo-50 dark:from-purple-950/30 dark:to-indigo-950/30 border border-purple-200 dark:border-purple-800 rounded-lg p-3 mb-4">
        <p className="text-xs text-purple-700 dark:text-purple-400 font-medium flex items-center gap-1.5">
          <AlertCircle className="w-3.5 h-3.5" />
          {contextTitle}
        </p>
      </div>

      <div className="space-y-3 max-h-[50vh] overflow-y-auto mb-4 pr-1">
        {/* Extracted Objectives */}
        {objectives.length > 0 && (
          <div className="space-y-2">
            <p className="text-xs font-semibold text-muted-foreground uppercase">🤖 วัตถุประสงค์ที่ AI สกัดได้</p>
            {objectives.map((obj) => (
              <div key={obj.id} className="bg-card border border-border rounded-lg p-3">
                <div className="flex items-center justify-between mb-1">
                  <p className="font-medium text-sm text-foreground">{obj.title}</p>
                  <Badge variant="outline" className="text-xs">
                    {bloomLabel[obj.bloomLevel] || obj.bloomLevel}
                  </Badge>
                </div>
                <p className="text-xs text-muted-foreground">
                  ความมั่นใจ: {(obj.confidence * 100).toFixed(0)}%
                </p>
              </div>
            ))}
          </div>
        )}

        {/* Editable HITL Form */}
        <div className="space-y-3">
          <p className="text-xs font-semibold text-muted-foreground uppercase flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5" />
            แก้ไขและยืนยันข้อมูล
          </p>

          <div>
            <label className="block text-xs font-medium text-muted-foreground mb-1">ชื่อแผนการสอน / ชุดข้อสอบ</label>
            <input
              type="text"
              value={formData.planTitle}
              onChange={(e) => setFormData({ ...formData, planTitle: e.target.value })}
              placeholder="เช่น บทที่ 1: จำนวนเต็ม"
              className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-muted-foreground mb-1">วัตถุประสงค์รวม</label>
            <textarea
              value={formData.objectives}
              onChange={(e) => setFormData({ ...formData, objectives: e.target.value })}
              placeholder="นักเรียนสามารถ..."
              rows={3}
              className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 resize-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-muted-foreground mb-1 flex items-center gap-1">
              <Lightbulb className="w-3.5 h-3.5 text-amber-500" />
              จุดแข็ง (Strengths)
            </label>
            <textarea
              value={formData.strengths}
              onChange={(e) => setFormData({ ...formData, strengths: e.target.value })}
              placeholder="จุดเด่นที่ AI วิเคราะห์ได้..."
              rows={2}
              className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 resize-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-muted-foreground mb-1 flex items-center gap-1">
              <Target className="w-3.5 h-3.5 text-red-500" />
              จุดอ่อน (Weaknesses)
            </label>
            <textarea
              value={formData.weaknesses}
              onChange={(e) => setFormData({ ...formData, weaknesses: e.target.value })}
              placeholder="จุดที่นักเรียนยังต้องพัฒนา..."
              rows={2}
              className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 resize-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-muted-foreground mb-1">เกณฑ์รูบริกส์ (Rubric Criteria)</label>
            <textarea
              value={formData.rubricCriteria}
              onChange={(e) => setFormData({ ...formData, rubricCriteria: e.target.value })}
              placeholder="เกณฑ์การให้คะแนน..."
              rows={2}
              className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 resize-none"
            />
          </div>
        </div>
      </div>

      {/* Confirm Button */}
      <Button
        onClick={handleSave}
        disabled={!canConfirm}
        className={`w-full font-semibold text-sm py-3 rounded-xl flex items-center justify-center gap-2 transition-all shadow-md hover:shadow-lg ${
          saved
            ? "bg-emerald-700 text-white"
            : "bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white"
        }`}
      >
        {saved ? (
          <>
            <CheckCircle className="w-5 h-5" />
            บันทึกสำเร็จ
          </>
        ) : (
          <>
            <CheckCircle className="w-5 h-5" />
            ยืนยันข้อมูลถูกต้อง & บันทึกใช้งาน
          </>
        )}
      </Button>
    </Card>
  );
}
