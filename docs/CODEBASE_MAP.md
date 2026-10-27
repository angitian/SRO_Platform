# SRO App V2 — Codebase Map (ดัชนีโค้ด)

> **เอกสารนี้คือ "แผนที่" ของโค้ดเบสทั้งหมด** — ใช้ค้นหาว่าฟีเจอร์/ระบบ X อยู่ที่ไฟล์ไหน ก่อนต้องเปิดอ่านโค้ด
> หลักการใช้งาน: `AGENTS.md` (กติกา) → `CODEBASE_MAP.md` (ฟีเจอร์อยู่ไหน) → `<module>/README.md` (โมดูลทำไมมี) → โค้ดจริง
> ข้อมูลสถิติ (LOC/ไฟล์) regenerate ได้ด้วย `python scripts/gen_codebase_map.py` — ถ้าตัวเลขไม่ตรง ให้รันสคริปต์ก่อนแก้

---

## 1. สถิติโดยรวม (วัด <!-- GEN:DATE -->2026-09-03<!-- /GEN:DATE -->)

<!-- GEN:STATS -->
| ส่วน | ไฟล์ | บรรทัด | หมายเหตุ |
|---|---|---|---|
| Backend `app/` | 136 | 34,590 | API + services + models + schemas |
| Backend `core_system/` | 117 | 36,333 | pipeline, agent_core, sro_core, cache, resources |
| Backend `plugins/` | 36 | 20,077 | base (framework) + kru (teacher plugin) |
| Backend tests | 91 | 12,809 | pytest (test_api/, test_services/, ฯลฯ) |
| **Backend รวม** | **452** | **~111,000** | รวม alembic/scripts (ไม่รวม venv) |
| Frontend `app/` | 66 | 23,206 | Next.js pages (43 routes) |
| Frontend `components/` | 193 | 25,584 | UI components |
| Frontend `lib/` | 56 | 7,263 | API client, encryption, store, realtime |
| **Frontend รวม** | **362** | **61,517** | TS/TSX (ไม่รวม node_modules/.next) |
| API endpoints | — | 185 | `@router.*` ใน `backend/app/api/` |
| DB tables | — | 44 | จาก __tablename__ ใน models |
<!-- /GEN:STATS -->

---

## 2. สถาปัตยกรรมระดับสูง (ASCII)

```
                        ┌─────────────────────────────────────────────┐
                        │           Frontend (Next.js 14, :3000)       │
                        │  app/ pages → components/ → lib/ (API+store) │
                        └──────────────────────┬──────────────────────┘
                                               │ /api/v1/* (proxy)
                        ┌──────────────────────▼──────────────────────┐
                        │             Backend (FastAPI, :8000)          │
                        │  app/api/v1/*  (185 endpoints, RBAC)          │
                        │        │                                      │
                        │  app/services/  (business logic, LLM layer)   │
                        │        │                                      │
                        │  plugins/kru (teacher domain)  plugins/base    │
                        │        │         (framework)                  │
                        │  core_system/ (pipeline, sro_core, agent_core)│
                        │        │                                      │
                        │  app/models/ + alembic/ (PostgreSQL + SQLite) │
                        └──────────────────────────────────────────────┘
```

**กฎชั้น (ตามจริง):** `api → services → models` และ `plugins/*` โค้ดของ plugin อยู่รวมในโฟลเดอร์ตัวเอง (models/schemas/processors) — ห้าม `plugins/kru` import ข้ามเข้า `plugins/base` ยกเว้นผ่าน interface ที่ประกาศไว้

---

## 3. ตารางโมดูล

### 3.1 Backend — `backend/`

| Path | ความรับผิดชอบ | ไฟล์หลัก |
|---|---|---|
| `app/api/v1/` | REST API ทั้งหมด (185 endpoints) — auth, users, projects, documents, kru, admin, analytics, encryption, curriculum, students | `router.py`, `deps.py`, `dependencies/rbac.py` (RBAC v2: mep_head/academic_head/director + MEP scope) |
| `app/api/v1/kru/timetable.py` | API ตารางสอน: blocks CRUD/import, generate, validate-move, publish (+auto-assign), substitutes + ledger, **rooms CRUD**, **share links (ADR-0023)**, **workload** | — |
| `app/api/v1/kru/timetable_variants.py` | **API Timetable Studio variant days (ADR-0022)**: create/list/detail, pin/cut/revert, day-solve, activate/deactivate, delete — master-safe per-date overrides | — |
| `app/api/v1/public_schedules.py` | **Public schedule viewer (ADR-0023)**: `/public/schedules/{token}` + `/meta` — ไม่ require auth, gated โดย share token, ไม่เปิดชื่อนักเรียน (PDPA) | — |
| `app/api/v1/kru/calendar.py` | API Mission Control: events + overlay, horizon, daily, tasks, pacing, makeup, smartdoc-sync | — |
| `app/api/v1/kru/govdoc.py` | API GovDoc: extract .docx → draft, list, confirm → connector, sign | — |
| `app/api/v1/notifications.py` | API การแจ้งเตือน in-app: list, unread-count, read, read-all | — |
| `app/api/v1/kru/` | Endpoint ของ Kru plugin: extraction, scores, assessment, analytics, classroom (**กลุ่มใหญ่สุด**) | `_extraction_endpoints.py` (1,088), `_score_endpoints.py` (1,314), `_assessment_items.py` (1,032) |
| `app/api/v1/permissions.py` | **Feature Permission Registry (ADR-0021)**: matrix (global + per-school), PUT global (admin) / school (admin|school_admin), effective สำหรับ FE gate | — |
| `app/services/permission_service.py` | Registry service: default matrix (mirror APP_ACCESS), resolver school→global→default, CRUD, effective | — |
| `app/models/feature_permission.py` | ตาราง `feature_permissions` (global) + `school_feature_overrides` (per-school) — migration `feature_permission_tables` | — |
| `app/api/v1/kru/staff_assignments.py` | **Staff Directory & Term Assignments (ADR-0020)**: roster, term workload view, batch-save, clone-term, single CRUD — RBAC school_admin/academic_head/admin | — |
| `app/api/v1/admin/` | Admin control: usage/per-user, file activity, audit logs, RBAC management | `control.py` |
| `app/services/` | Business logic ชั้นกลาง: auth, documents, extraction, scores, term summary, SRO, AI diagnostic, debate, file activity, **LLM layer** | `auth_service.py` (836), `term_summary.py` (1,271), `score_extractor.py`, `score_analytics.py` |
| `app/services/llm/` | Multi-provider LLM: OpenAI / Gemini / custom + usage tracking + factory | `openai_provider.py`, `gemini_provider.py`, `factory.py`, `usage.py`, `base.py` |
| `app/models/` | SQLAlchemy core models (28 tables): user, document, project, extraction_run, plugin, sro, entity, text_chunk, knowledge_graph, teacher_profile, audit_log, file_activity_log | `user.py`, `document.py`, `file_activity_log.py` |
| `app/schemas/` | Pydantic request/response — **คือสัญญา API** ต้องตรงกับ TS types ฝั่ง frontend | ต่อไฟล์ model |
| `app/core/`, `app/config/`, `app/database/` | security (JWT/hash/encryption), settings/env, DB session/Rls | `security.py`, `settings.py`, `database.py` |
| `plugins/base/` | Plugin framework: registry, manager, events, coordination, config | `plugin_registry.py` (898), `plugin_manager.py` (754), `events.py` (704) |
| `plugins/kru/` | **Teacher domain plugin** — หัวใจระบบ: document processors (PDF/DOCX), extraction validator, LLM verifier, analytics engine, performance tracker, curriculum importer, exporters, **timetable models (M5/M6)**, **mission-control models (M10)** | `performance_tracker.py` (1,401), `models.py` (1,300), `schemas.py` (878), `document_processor.py` (707) |
| `plugins/kru/timetable/` | **ตารางสอน (M5/M6 + ADR-0022)**: OR-Tools CP-SAT solver (weekly + day solver), preflight, Excel/CSV importer, auto-assign, variant-day service | `solver.py`, `preflight.py`, `excel_parser.py`, `auto_assign.py`, `service.py` |
| `plugins/kru/mission_control/` | **Mission Control (M10 core)**: rolling horizon (idempotent), event overlay + deficit ledger, make-up (Common Free Windows), pacing telemetry, SmartDoc connector | `rolling_horizon.py`, `makeup.py`, `pacing.py`, `smartdoc_connector.py` |
| `plugins/kru/staff/` | **ทะเบียนบุคลากรและภาระงาน (ADR-0020)**: models 3 ตาราง (term snapshot + homeroom + subject), Pydantic contracts, service (batch/clone/single), read views (roster/workload/terms) — deterministic matching (ADR-0002) | `models.py`, `schemas.py`, `service.py`, `views.py` |
| `plugins/govdoc/` | **GovDoc (M4)**: สกัดเอกสารราชการไทย (anchors/regex + Thai locale) → canonical JSON + archive | `extraction.py`, `thai_locale.py`, `models.py` |
| `workers/` | Worker jobs (APScheduler): mission control nightly (rolling horizon + pacing + burn-down) | `mission_control/workers.py` |
| `core_system/pipeline/` | Orchestration: controller, message bus, state machine, monitor, structured/audit logging | `controller.py` (948), `state_manager.py` (831), `message_bus.py` (736), `logging/` |
| `core_system/sro_core/` | SRO knowledge graph: chunker, entity resolver, graph builder, graph analytics, quality control | `entity_resolver.py` (728), `graph_builder.py`, `pipeline.py` |
| `core_system/agent_core/` | Multi-agent system: debate engine (7 บทบาท), management agents, processing agents, confidence/calibration, context buffer, JSON repair | `agents/debate_agents/`, `orchestrator.py`, `debate_engine/` |
| `core_system/cache/`, `database/`, `resources/` | Cache manager, query optimizer/performance tuner, CPU/memory/IO resource management | `cache_manager.py`, `query_optimizer.py`, `resource_manager.py` |
| `alembic/` | Migration เดียวที่ถูกต้อง (ห้าม `create_all` drift) | `versions/` |
| `tests/` | pytest 91 ไฟล์ — API tests ต้องผ่าน proxy :3000 ตาม AGENTS.md | `test_api/`, `test_services/` |

### 3.2 Frontend — `frontend/`

| Path | ความรับผิดชอบ | ไฟล์หลัก |
|---|---|---|
| `app/` | Next.js App Router — 43 routes แบ่งเป็น: `plugins/kru/*` (หน้าครู), `admin/*`, `dashboard/*`, `documents/*`, `upload/*`, `agents/*`, `analysis/*`, auth pages, **`apps/` (คลังแอป v2)**, **`academic/pacing-telemetry` (v2)** | `plugins/kru/workspace/page.tsx` (2,514!) |
| `app/plugins/kru/` | UI ของ Kru plugin: workspace (upload exam/plan), students, courses, gradebook, exam-analyzer, classroom-report, curriculum-auditor, analytics, executive, profile, **mission-control/calendar + timetable/admin (v2 wrappers)** | `workspace/page.tsx`, `students/page.tsx` (1,134) |
| `app/admin/` | Admin UI: users, rbac-management (4 tabs — รวม Feature Permissions ADR-0021), usage, health, key-management, curriculum-import | `usage/page.tsx` (774), `users/page.tsx` (420) |
| `components/kru/` | Component ของ Kru: upload zones, score grid, mapping modal, report modals, first-run wizard | `DetailedReportModal.tsx` (1,076), `upload/ScorePasteGrid.tsx` (766) |
| `components/layout/` | Shell, sidebar 4 กลุ่ม (v2), header, mode switcher, **role switcher (dev)**, responsive grid/container | `Sidebar.tsx`, `nav-model.ts`, `AppShell.tsx`, `AppHeader.tsx`, `mode-switcher.tsx`, `role-switcher.tsx` |
| `components/cockpit/` | **Today Cockpit (v2)**: หน้าแรก "ภาพรวมวันนี้" — timeline, งานด่วน, pacing radar | `TodayCockpit.tsx`, `DailyTimelineZone.tsx`, `ActionTasksZone.tsx`, `PacingRadarZone.tsx` |
| `components/app-directory/` | **คลังแอป (v2)**: grid + การ์ด tier (ฟรี/Pro/School License) | `AppDirectoryGrid.tsx`, `ModularAppCard.tsx` |
| `components/academic/` | **Pacing Telemetry page (v2)** — เรดาร์ชั่วโมงสอน 80% | `pacing-telemetry-page.tsx` |
| `components/timetable/` | **Timetable Studio (ADR-0022 + ADR-0023)**: workspace เต็มจอ — sidebar **flow 10 ขั้นตอน** (accordion 6 stages: เตรียมข้อมูล/สร้างตาราง/จัดตาราง/แจกจ่าย/ปรับตามกิจกรรม/ระบบสอนแทน) + panels: ImportPanel, RoomsPanel (classrooms+rooms), SpecialPeriodsPanel, BlocksPanel, WorkloadPanel (merge roster ทุกครู), WeeklyGrid, DocumentsPanel (Excel/PDF), SharePanel (QR), DayVariantView, SubstitutePanel, PublicGrid | `TimetableWorkspace.tsx`, `TimetableRail.tsx`, `WeeklyGrid.tsx`, `DayVariantView.tsx`, `useTimetableDraft.ts` |
| `components/staff/` | **ทะเบียนบุคลากร (ADR-0020)**: tab container (roster/grid/history), grid paste+Excel upload (SheetJS, header-aware), paste preview, filter bar, teacher modal, clone-term modal, **merge ครูซ้ำ** | `StaffDirectoryContainer.tsx`, `StaffGridPasteView.tsx`, `TeacherFormModal.tsx`, `TermCloneModal.tsx`, `PastePreviewModal.tsx`, `TeacherMergeModal.tsx` |
| `components/` (อื่น) | exam renderer, charts, graph, visualization, accessibility, shared, ui, agents, analysis, debate | `exam/exam-sheet-renderer.tsx` (534) |
| `lib/` | API clients (`api.ts`, `kru-api.ts`), auth store (zustand), **encryption ฝั่ง client** (aes-gcm, keyring, reencryption), excel parser, smart-mapping, websocket, realtime, performance, i18n, **context/app-mode-context (v2)** | `kru-api.ts` (791), `api.ts`, `store/auth-store.ts`, `aes-gcm.ts`, `keyring.ts` |
| `types/` | **TS types เขียนมือ** — ต้องตรงกับ Pydantic schemas ฝั่ง backend (AGENTS.md ข้อ 5) ⚠️ จุดเสี่ยง drift — **v2: app-context/cockpit/app-directory** | `api.ts`, `models.ts`, `ui.ts`, `cockpit.ts`, `app-directory.ts` |
| `e2e/` | Playwright specs (ต้องผ่าน proxy :3000) | `upload-audit.spec.ts` (1,194), `sro-audit.spec.ts`, `sidebar.spec.ts`, `home-dashboard.spec.ts` |
| `__tests__/` | Jest unit tests | — |

---

## 4. ดัชนี "ฟีเจอร์ → ไฟล์" (ใช้บ่อยที่สุด)

| ฟีเจอร์/หน้าที่ | Backend | Frontend |
|---|---|---|
| **Login/Register/Auth** | `app/api/v1/auth.py`, `app/services/auth_service.py`, `app/core/security.py` | `lib/api/auth.ts`, `lib/store/auth-store.ts`, `app/login/`, `app/register/` |
| **Exam upload + extraction** | `app/api/v1/kru/_extraction_endpoints.py`, `_extraction_pipeline.py`, `plugins/kru/document_processor.py`, `docx_payload.py`, `extraction_validator.py`, `llm_verifier.py` | `app/plugins/kru/workspace/`, `components/kru/upload/` |
| **Score upload (Excel)** | `app/api/v1/kru/_score_endpoints.py`, `_score_helpers.py`, `app/services/score_extractor.py`, `score_analytics.py` | `components/kru/upload/ScorePasteGrid.tsx`, `ScoreMappingModal.tsx` |
| **Lesson plan** | `plugins/kru/lesson_plan_parser.py`, `_lesson_plan_models.py`, `_lesson_plan_metadata.py` | `app/plugins/kru/workspace/modals/LpHitlPopup.tsx` |
| **Analytics/รายงาน** | `app/api/v1/kru/analytics.py`, `app/services/term_summary.py`, `plugins/kru/analytics_engine.py`, `performance_tracker.py` | `app/plugins/kru/analytics/`, `executive/`, `components/kru/DetailedReportModal.tsx` |
| **Admin (users/RBAC/usage)** | `app/api/v1/admin/control.py`, `app/api/v1/users.py`, `app/api/dependencies/rbac.py` | `app/admin/users/`, `rbac-management/`, `usage/` |
| **Feature Permissions (ADR-0021)** | `app/api/v1/permissions.py`, `app/services/permission_service.py`, `app/models/feature_permission.py` (migration `feature_permission_tables`) | `components/admin/rbac/FeaturePermissionPanel.tsx` (tab 4 rbac-management), `lib/store/permission-store.ts`, `types/feature-permission.ts` |
| **Encryption/PDPA** | `app/api/v1/encryption/`, `app/services/encryption.py` | `lib/aes-gcm.ts`, `lib/keyring.ts`, `lib/reencryption.ts`, `lib/pdpa-utils.ts` |
| **OBEC curriculum** | `app/api/v1/curriculum/`, `plugins/kru/curriculum_importer.py`, `obec_db.py` | `app/admin/curriculum-import/`, `lib/constants/obec.ts` |
| **SRO / knowledge graph** | `core_system/sro_core/`, `app/api/v1/analysis/` (sro) | `app/analysis/knowledge-graph/` |
| **Agents/debate** | `core_system/agent_core/`, `app/api/v1/agents.py`, `debate.py` | `app/agents/`, `components/agents/`, `components/debate/` |
| **File activity / audit log** | `app/services/file_activity.py`, `app/models/file_activity_log.py`, `core_system/pipeline/logging/` | `app/admin/usage/` (security log tab) |
| **Health/monitoring** | `app/api/v1/monitoring.py`, `core_system/pipeline/monitor.py` | `app/admin/health/` |
| **Realtime/WebSocket** | — (backend REST เป็นหลัก) | `lib/websocket.ts`, `lib/realtime/`, `lib/store/realtime-store.ts` |
| **Timetable (M5/M6 + Studio)** | `app/api/v1/kru/timetable.py`, `timetable_variants.py`, `public_schedules.py`, `plugins/kru/timetable/` (solver/preflight/excel_parser/auto_assign/service), models ใน `plugins/kru/models.py` (+Rooms/VariantDay/VariantEntry/ShareLink) | `app/plugins/kru/timetable/` (legacy), **`app/plugins/kru/timetable/workspace/` + `components/timetable/` (Studio)**, **`app/s/[token]/` (public viewer)**, `types/timetable.ts`, `lib/kru-api.ts` |
| **Mission Control (M10)** | `app/api/v1/kru/calendar.py`, `plugins/kru/mission_control/`, `workers/mission_control/` | `app/plugins/kru/mission-control/`, `types/mission-control.ts` |
| **Notifications (Phase 3)** | `app/api/v1/notifications.py`, `app/services/notification_service.py`, `app/models/notification.py` | `components/layout/notification-bell.tsx`, `types/notification.ts` |
| **GovDoc/SmartDoc (M4)** | `app/api/v1/kru/govdoc.py`, `plugins/govdoc/`, connector: `plugins/kru/mission_control/smartdoc_connector.py` | `app/plugins/kru/govdoc/`, `lib/kru-api.ts` |
| **UX/UI v2 shell — sidebar 4 กลุ่ม + App Mode** | — (frontend-only; ADR-0019) | `components/layout/{Sidebar,AppHeader,AppShell,mode-switcher,role-switcher}.tsx`, `nav-model.ts`, `lib/context/app-mode-context.tsx`, `types/app-context.ts` |
| **Dev Role Preview (super admin)** | — | `lib/store/auth-store.ts` (`roleOverride` + `selectEffectiveRole`), `components/layout/role-switcher.tsx` |
| **Today Cockpit (หน้าแรก v2)** | `app/api/v1/kru/calendar.py` (daily enriched: classroom_name/teacher_name/room_id) | `components/cockpit/`, `app/page.tsx`, `types/cockpit.ts` |
| **App Directory (/apps)** | — | `components/app-directory/`, `app/apps/page.tsx`, `lib/constants/app-directory.ts`, `types/app-directory.ts` |
| **Staff Directory (ทะเบียนบุคลากรฯ)** | `app/api/v1/kru/staff_assignments.py`, `plugins/kru/staff/{models,schemas,service,views}.py`, migration `staff_assignment_tables` | `app/plugins/kru/staff/`, `components/staff/`, `types/staff-assignment.ts`, `lib/staff-tsv.ts` (การ์ดใน App Directory: `staff-directory`) |

---

## 5. Cross-cutting concerns (เรื่องที่ตัดผ่านหลายโมดูล — อ่านก่อนแตะโค้ดที่เกี่ยวข้อง)

| Concern | กติกา | ไฟล์หลัก |
|---|---|---|
| **UUID both-format** | SQLite เก็บ 32 chars (ไม่มี hyphen), PostgreSQL 36 chars — ห้าม query UUID ด้วย string ตรงๆ ต้อง normalize (ดู AGENTS.md ข้อ 9, `_uuid_key()` ใน `admin/control.py`) | `app/api/v1/admin/control.py`, AGENTS.md |
| **Soft-delete scope isolation** | soft-delete ต้อง filter `is_active` + scope `document_id`/`teacher_id`/`school_id` เสมอ (AGENTS.md ข้อ 4, 10) | models + queries ทั่วไป |
| **Zero-knowledge student data** | `students` ห้ามเก็บ plaintext ชื่อ — ใช้ `anonymized_id` + `encrypted_name` (PDPA) | `app/api/v1/students/`, encryption services, `docs/STUDENT_ANONYMIZATION_PDPA_PLAN.md` |
| **RBAC + RLS school-mode** | role admin/teacher + row-level security ต่อ school | `app/api/dependencies/rbac.py`, `app/database/`, `docs/v2/plans/RBAC_SCHOOL_MODE_PLAN.md` |
| **LLM multi-provider** | ผ่าน `services/llm/factory.py` เท่านั้น — ห้ามเรียก provider SDK ตรงใน endpoint | `app/services/llm/` |
| **API contract FE↔BE** | Pydantic response schema ต้องตรงกับ TS interface ใน `frontend/types/` 100% (AGENTS.md ข้อ 5) ⚠️ ตอนนี้เขียนมือ — จุดที่ควร automate ทีหลัง | `app/schemas/`, `frontend/types/` |
| **ทดสอบผ่าน proxy** | ทดสอบ API ผ่าน :3000 เสมอ ไม่ใช่ :8000 ตรงๆ (AGENTS.md ข้อ 8) | `backend/tests/`, `frontend/e2e/` |
| **Migration** | ใช้ Alembic อย่างเดียว ห้าม `create_all`/สคริปต์ drop (AGENTS.md ข้อ 6) | `alembic/`, `.agents/skills/db_migration/` |

---

## 6. Giant-file watchlist (ไฟล์ที่ควรแยกทีหลัง — เป้าหมาย ≤ 600 บรรทัด)

อ้างอิง `MODULARIZATION_PLAN.md` เป็น blueprint การแยก

<!-- GEN:WATCHLIST -->
### Backend (เกิน 600 บรรทัด)
| ไฟล์ | LOC |
|---|---|
| `backend/app/api/v1/kru/_score_endpoints.py` | 1,472 |
| `backend/app/services/term_summary.py` | 1,441 |
| `backend/plugins/kru/performance_tracker.py` | 1,423 |
| `backend/app/api/v1/analytics/_analytics_endpoints.py` | 1,269 |
| `backend/app/api/v1/kru/_extraction_endpoints.py` | 1,214 |
| `backend/app/api/v1/kru/_extraction_pipeline.py` | 1,153 |
| `backend/app/api/v1/kru/_assessment_items.py` | 1,148 |
| `backend/plugins/kru/analytics_engine.py` | 1,026 |
| `backend/plugins/kru/schemas.py` | 1,014 |
| `backend/core_system/pipeline/controller.py` | 966 |
| `backend/plugins/kru/models.py` | 953 |
| `backend/app/services/auth_service.py` | 923 |
| `backend/plugins/base/plugin_registry.py` | 912 |
| `backend/core_system/pipeline/monitor.py` | 888 |
| `backend/core_system/pipeline/state_manager.py` | 846 |

### Frontend (เกิน 600 บรรทัด)
| ไฟล์ | LOC |
|---|---|
| `frontend/app/plugins/kru/workspace/page.tsx` | 2,679 |
| `frontend/e2e/upload-audit.spec.ts` | 1,357 |
| `frontend/app/plugins/kru/students/page.tsx` | 1,220 |
| `frontend/components/kru/DetailedReportModal.tsx` | 1,122 |
| `frontend/components/layout/sidebar.tsx` | 1,075 |
| `frontend/app/plugins/kru/workspace/modals/LpHitlPopup.tsx` | 1,047 |
| `frontend/lib/kru-api.ts` | 888 |
| `frontend/components/kru/upload/ScorePasteGrid.tsx` | 819 |
| `frontend/app/admin/usage/page.tsx` | 806 |
| `frontend/app/plugins/kru/courses/page.tsx` | 767 |
| `frontend/app/plugins/kru/workspace/modals/TermSummaryReportModal.tsx` | 699 |
| `frontend/components/kru/upload/ScoreMappingModal.tsx` | 693 |
| `frontend/app/plugins/kru/workspace/tabs/TabPerformance.tsx` | 685 |
| `frontend/app/plugins/kru/workspace/modals/ExamDetailModal.tsx` | 684 |
| `frontend/app/plugins/kru/gradebook/page.tsx` | 682 |
<!-- /GEN:WATCHLIST -->

---

## 7. แหล่งข้อมูลต่อ (docs ที่เล่าเรื่อง)

| เรื่อง | เอกสาร |
|---|---|
| **แผนเวอร์ชันถัดไป (v3.0 — School Suite)** | `docs/v2/README.md` + `docs/v2/PLAN.md` (3 กลุ่ม + เฟส A–F) |
| ภาพรวมงาน 6 เฟส (P1–P6) + การตัดสินใจสถาปัตยกรรม | `docs/FINAL_REPORT.md` |
| สถาปัตยกรรม + tech stack (ระดับ CTO) | `docs/archive/CTO_Consulting_*.txt` (4 ฉบับ) |
| Schema ฐานข้อมูล (single source of truth) | `docs/DATABASE_SCHEMA.md` |
| แผนแยกไฟล์ใหญ่ | `MODULARIZATION_PLAN.md` |
| วิธีรัน local / docker | `LOCAL_DEV_GUIDE.md`, `DOCKER_SETUP_GUIDE.md` |
| การตัดสินใจสำคัญ (ทำไมมีระบบนี้) | `docs/adr/` (ดู Phase 2) |
| กติกาที่ได้จากบั๊กจริง | `.agents/AGENTS.md` |

---

## 8. การดูแลเอกสารนี้ (anti-rot)

- ตัวเลขสถิติ (LOC/ตาราง/รายการไฟล์) — รัน `python scripts/gen_codebase_map.py` เพื่อ regenerate
- ตารางโมดูล + ดัชนีฟีเจอร์ — อัปเดตเมื่อ:
  - สร้าง/ย้ายโมดูล หรือไฟล์หลักของฟีเจอร์เปลี่ยนตำแหน่ง
  - เพิ่ม cross-cutting concern ใหม่ (เช่น กติกาการจัดการข้อมูลใหม่)
- skill `architecture-review` ตรวจว่าแผนนี้ตรงกับโค้ดจริง; skill `code-review` เช็คว่าโมดูลที่แตะมี README และดัชนีอัปเดต
- ถ้าไฟล์ใหม่ >600 บรรทัดเกิดขึ้น → ใส่ watchlist ทันที
