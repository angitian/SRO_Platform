"use client";

// /plugins/kru/subjects — ทะเบียนวิชาเรียน (subject catalog).
// Master list of subjects the school teaches — same name across grades stays
// separate rows with their own สพฐ. codes (คณิตศาสตร์ ป.1 ≠ ป.2). Rows marked
// auto_created were generated from imports and are awaiting curation.
import { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  BookOpen,
  GraduationCap,
  Loader2,
  Pencil,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import {
  gradeLevelLabel,
  SchoolSubject,
  SubjectListResponse,
} from "@/types/subject";
import { TeacherRosterItem, TeacherRosterListResponse } from "@/types/staff-assignment";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Card, CardContent } from "@/components/ui/card";
import SubjectModal from "@/components/subjects/SubjectModal";

/** "คณิตศาสตร์ (ป.1)" — same-name rows are disambiguated by grade chips. */
function subjectLabel(s: SchoolSubject): string {
  const grades = (s.grade_levels ?? []).map(gradeLevelLabel);
  return grades.length ? `${s.name} (${grades.join(", ")})` : s.name;
}

export default function SubjectsPage() {
  const router = useRouter();
  const [subjects, setSubjects] = useState<SchoolSubject[]>([]);
  const [teachers, setTeachers] = useState<TeacherRosterItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<SchoolSubject | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [subRes, teacherRes] = await Promise.all([
        kruApi.getSubjects() as Promise<{ data: SubjectListResponse }>,
        kruApi.getStaffTeachers() as Promise<{ data: TeacherRosterListResponse }>,
      ]);
      setSubjects(subRes.data.subjects ?? []);
      setTeachers((teacherRes.data.items ?? []).filter((t) => t.is_active));
    } catch (e: any) {
      setError(
        e?.response?.data?.detail ??
          "โหลดทะเบียนวิชาไม่สำเร็จ — ต้องเป็นผู้ดูแลโรงเรียน/หัวหน้าวิชาการ",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return subjects;
    return subjects.filter(
      (s) =>
        s.name.toLowerCase().includes(q) ||
        (s.subject_code ?? "").toLowerCase().includes(q) ||
        (s.subject_area ?? "").toLowerCase().includes(q),
    );
  }, [subjects, search]);

  // Group same-name rows together so per-grade codes read as a set.
  const groups = useMemo(() => {
    const m = new Map<string, SchoolSubject[]>();
    filtered.forEach((s) => {
      const key = s.name.trim().toLowerCase();
      m.set(key, [...(m.get(key) ?? []), s]);
    });
    return m;
  }, [filtered]);

  const onDelete = async (s: SchoolSubject) => {
    if (!confirm(`ลบวิชา "${subjectLabel(s)}" ออกจากทะเบียน? (ลบแบบ soft-delete)`))
      return;
    try {
      await kruApi.deleteSubject(s.id);
      load();
    } catch (e: any) {
      alert(e?.response?.data?.detail ?? "ลบไม่สำเร็จ");
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-4 p-6">
      {/* header */}
      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push("/plugins/kru/staff")}
        >
          <ArrowLeft className="mr-1 h-4 w-4" /> ทะเบียนบุคลากร
        </Button>
        <div className="flex items-center gap-2">
          <BookOpen className="h-5 w-5 text-primary" />
          <h1 className="text-lg font-semibold">จัดการวิชาเรียน</h1>
          <Badge variant="secondary" className="tabular-nums">
            {subjects.length} วิชา
          </Badge>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <div className="relative">
            <Search className="absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
            <Input
              className="w-56 pl-7"
              placeholder="ค้นหาวิชา/รหัส/กลุ่มสาระ"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <Button
            size="sm"
            onClick={() => {
              setEditing(null);
              setModalOpen(true);
            }}
          >
            <Plus className="mr-1 h-4 w-4" /> เพิ่มวิชา
          </Button>
        </div>
      </div>

      <p className="text-xs text-muted-foreground">
        วิชาที่โรงเรียนเปิดสอน — ชื่อเดียวกันคนละชั้นแยกแถวเพื่อเก็บรหัส สพฐ.
        เฉพาะชั้น (เช่น คณิตศาสตร์ ป.1 = ค11101, ป.2 = ค12101)
      </p>

      {error && (
        <div className="flex items-center gap-2 rounded-md border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertTriangle className="h-4 w-4 shrink-0" /> {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center gap-2 py-20 text-muted-foreground">
          <Loader2 className="h-5 w-5 animate-spin" /> กำลังโหลดทะเบียนวิชา…
        </div>
      ) : filtered.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center gap-2 py-16 text-center">
            <GraduationCap className="h-10 w-10 text-muted-foreground/40" />
            <p className="text-sm text-muted-foreground">
              {search
                ? "ไม่พบวิชาที่ตรงกับคำค้นหา"
                : "ยังไม่มีวิชาในทะเบียน — เพิ่มเอง หรือระบบจะสร้างให้อัตโนมัติจากการนำเข้าตารางสอน"}
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-2">
          {filtered.map((s) => {
            const sameName = (groups.get(s.name.trim().toLowerCase()) ?? []).length > 1;
            return (
              <Card key={s.id} className={s.is_active ? "" : "opacity-60"}>
                <CardContent className="flex flex-wrap items-center gap-3 py-3">
                  {/* name + code */}
                  <div className="min-w-[220px]">
                    <div className="flex items-center gap-2">
                      <span className="font-medium">{s.name}</span>
                      {s.auto_created && (
                        <Badge
                          variant="outline"
                          className="gap-1 border-amber-500/50 text-[10px] text-amber-600 dark:text-amber-400"
                          title="สร้างอัตโนมัติจากการนำเข้า — ตรวจสอบและแก้ไขให้สมบูรณ์"
                        >
                          <Sparkles className="h-3 w-3" /> สร้างจาก import
                        </Badge>
                      )}
                      {sameName && (
                        <Badge variant="outline" className="text-[10px]">
                          หลายชั้น
                        </Badge>
                      )}
                    </div>
                    <div className="mt-0.5 text-xs text-muted-foreground">
                      {s.subject_code ?? "—"}
                      {s.subject_area ? ` · ${s.subject_area}` : ""}
                    </div>
                  </div>

                  {/* grade chips */}
                  <div className="flex min-w-[120px] flex-wrap gap-1">
                    {(s.grade_levels ?? []).length > 0 ? (
                      s.grade_levels.map((g) => (
                        <Badge key={g} variant="secondary" className="text-[10px]">
                          {gradeLevelLabel(g)}
                        </Badge>
                      ))
                    ) : (
                      <span className="text-[10px] text-muted-foreground">
                        ทุกชั้น
                      </span>
                    )}
                  </div>

                  {/* teacher pool */}
                  <div className="flex min-w-[160px] flex-1 flex-wrap gap-1">
                    {s.teachers.length > 0 ? (
                      s.teachers.slice(0, 4).map((t) => (
                        <Badge key={t.id} variant="outline" className="text-[10px]">
                          {t.teacher_code ?? "?"} · {t.first_name}
                        </Badge>
                      ))
                    ) : (
                      <span className="text-[10px] text-muted-foreground">
                        ยังไม่มีครูประจำวิชา
                      </span>
                    )}
                    {s.teachers.length > 4 && (
                      <Badge variant="outline" className="text-[10px]">
                        +{s.teachers.length - 4}
                      </Badge>
                    )}
                  </div>

                  {/* card usage */}
                  <Badge
                    variant={s.card_count > 0 ? "secondary" : "outline"}
                    className="tabular-nums text-[10px]"
                    title="จำนวนการ์ดวิชาในหน้าคอร์สที่เชื่อมกับวิชานี้"
                  >
                    {s.card_count > 0 ? `ใช้ใน ${s.card_count} การ์ด` : "ยังไม่มีการ์ด"}
                  </Badge>

                  {/* actions */}
                  <div className="flex gap-1">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-8 w-8 p-0"
                      title="แก้ไข"
                      onClick={() => {
                        setEditing(s);
                        setModalOpen(true);
                      }}
                    >
                      <Pencil className="h-4 w-4" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-8 w-8 p-0"
                      title="ลบ (soft-delete)"
                      onClick={() => onDelete(s)}
                    >
                      <Trash2 className="h-4 w-4 text-muted-foreground hover:text-destructive" />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      <SubjectModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onSaved={load}
        subject={editing}
        teachers={teachers}
      />
    </div>
  );
}
