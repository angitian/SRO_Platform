# core_system/pipeline — Pipeline Orchestration

## วัตถุประสงค์
ชั้น orchestration กลาง: ควบคุม flow การประมวลผลเอกสาร (controller), ส่งต่องาน (message_bus), เก็บสถานะ (state_manager), ตรวจสุขภาพ (monitor), และ logging แบบมีโครงสร้าง/audit

## ทำไมมีโมดูลนี้
งานสกัด/ประมวลผลเป็นขั้นตอนหลาย stage ต้องมีจุดควบคุมเดียว ไม่ใช่ logic กระจายใน endpoint

## เป็นเจ้าของอะไร
- `controller.py` (⚠️ 948 บรรทัด) — orchestrator หลักของ pipeline
- `message_bus.py` — ส่งข้อความ/งานระหว่าง stage
- `state_manager.py` — state machine ของ extraction run
- `monitor.py`, `metrics.py` — health/metrics
- `logging/` — `structured_logger.py`, `audit_logger.py`, `query_filter.py` (audit log ของระบบ)

## สัญญากับโมดูลอื่น
- ถูกเรียกจาก `app/services/*` (extraction_service) และ endpoint
- `core_system/sro_core` เป็น consumer/worker ใน pipeline
- Audit log ที่นี่ = แหล่งข้อมูลของหน้า admin/usage (security log)

## จุดที่เคยพัง (จำไว้)
- ไฟล์ใหญ่หลายไฟล์ (controller 948, state_manager 831, monitor 868) — มีแผนแยกใน MODULARIZATION_PLAN.md (logging → 3 โมดูล)
- Audit log ต้อง commit ให้ตรงเวลา (มี regression test เรื่องนี้ใน test_admin_control)
