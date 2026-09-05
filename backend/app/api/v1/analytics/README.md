# app/api/v1/analytics — Analytics Endpoints

## วัตถุประสงค์
HTTP layer สำหรับ analytics: ตัวเลขรวม/เจาะรายละเอียดของระบบและของครู (LLM usage, uploads, classrooms, performance) — ฟีดหน้า admin/usage และ dashboards

## ทำไมมีโมดูลนี้
ข้อมูล analytics กระจัดกระจายในหลายตาราง (LLMUsageLog, Document, AcademicContext, Teacher) ต้องมีจุดรวม query + aggregate เดียว

## เป็นเจ้าของอะไร
- `_analytics_endpoints.py` (⚠️ 1,144 บรรทัด) — endpoints หลัก
- `_analytics_helpers.py` — ช่วย aggregate

## สัญญากับโมดูลอื่น
- อ่านจาก models: `plugins/kru/models.py` (LLMUsageLog), `app/models/` (Document), Teacher/AcademicContext
- logic หนักๆ ไป `plugins/kru/analytics_engine.py` / `app/services/term_summary.py` / `score_analytics.py`
- ระวัง UUID both-format (ADR-0004) ทุก query ที่ filter ด้วย user_id/document_id

## จุดที่เคยพัง (จำไว้)
- per-user usage เคยแสดง 0 เพราะ UUID format ไม่ตรง (fix ที่ `admin/control.py` + regression test)
- ไฟล์ >1,000 บรรทัด — ควรแยก endpoint ตามหัวข้อ (usage/performance/classroom)
