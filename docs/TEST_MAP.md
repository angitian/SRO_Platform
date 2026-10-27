# TEST_MAP — ดัชนีโมดูล → เทสไฟล์ (ใช้กับ AGENTS.md ข้อ 17)

> สร้างอัตโนมัติ: `python scripts/gen_test_map.py` — รันใหม่ทุกครั้งที่เพิ่ม/ลบเทสไฟล์
> Generated: 2026-10-27

วิธีใช้: แก้ไฟล์ในโมดูลไหน → หาแถว prefix ที่ตรง → รันเฉพาะเทสในแถวนั้น (`pytest <file> -q` / `npx jest <file>` / `npx playwright test e2e/<spec>.spec.ts --project=chromium --reporter=line`)

## 1. Backend — โมดูลที่แก้ → pytest files

| โมดูล (prefix) | pytest ที่ครอบคลุม |
|---|---|
| `backend/app/api/dependencies/` | test_rbac_v2.py |
| `backend/app/api/deps/` | test_analytics_classroom_resolution.py |
| `backend/app/api/router/` | test_security.py |
| `backend/app/api/v1/kru/` | test_exam_metadata.py, test_exam_verifier.py, test_extraction_error_message.py, test_helpers.py, test_latest_run_errors.py, test_merge_exam_item_images.py, test_obec_auto_alignment.py, test_retry_empty_extraction.py, … +1 |
| `backend/app/config/database/` | test_analytics_classroom_resolution.py, test_pdpa_student_guard.py, test_training_dataset.py |
| `backend/app/config/settings/` | test_analytics_classroom_resolution.py, test_admin_control.py, test_usage_detail.py |
| `backend/app/core/audit_sanitize/` | test_admin_control.py |
| `backend/app/core/security/` | test_admin_school_scope.py, test_analytics_classroom_resolution.py, test_govdoc.py, test_mission_control.py, test_staff_assignments.py, test_subject_catalog.py, test_teacher_code_import.py, test_timetable.py, … +8 |
| `backend/app/main/` | test_analytics_classroom_resolution.py, test_key_migration_logs.py, test_rbac.py |
| `backend/app/models/audit_log/` | test_admin_control.py |
| `backend/app/models/document/` | test_pg_schema_enum.py, test_exam_assets.py, test_lesson_plans.py, test_score_template.py, test_scores_json_upload.py, test_training_dataset.py |
| `backend/app/models/extraction_run/` | test_lesson_plans.py, test_latest_run_errors.py |
| `backend/app/models/file_activity_log/` | test_admin_control.py |
| `backend/app/models/project/` | test_pg_schema_enum.py, test_exam_assets.py, test_lesson_plans.py, test_score_template.py, test_scores_json_upload.py, test_training_dataset.py |
| `backend/app/models/user/` | test_academic_context_unique.py, test_uuid_dual_format.py, test_admin_school_scope.py, test_analytics_classroom_resolution.py, test_govdoc.py, test_mission_control.py, test_staff_assignments.py, test_subject_catalog.py, … +14 |
| `backend/app/schemas/teacher_profile/` | test_teacher_profile.py |
| `backend/app/schemas/user/` | test_auth_service.py |
| `backend/app/services/` | test_notifications.py |
| `backend/app/services/auth_service/` | test_auth_service.py |
| `backend/app/services/encryption/` | test_encryption_service.py, test_pdpa_student_guard.py, test_performance_phase5.py, test_security_phase5.py, test_encryption.py |
| `backend/app/services/school_context/` | test_school_context.py, test_admin_onboarding.py |
| `backend/app/services/score_analytics/` | test_score_analytics.py |
| `backend/app/services/score_extractor/` | test_score_template.py, test_encryption_service.py |
| `backend/plugins/govdoc/extraction/` | test_govdoc_extraction.py |
| `backend/plugins/govdoc/thai_locale/` | test_govdoc_thai_locale.py |
| `backend/plugins/kru/` | test_admin_school_directory.py |
| `backend/plugins/kru/_lesson_plan_metadata/` | test_lesson_plan_metadata.py, test_obec_db_consolidation.py, test_performance_phase5.py |
| `backend/plugins/kru/curriculum_importer/` | test_curriculum_importer.py |
| `backend/plugins/kru/document_processor/` | test_document_processor.py |
| `backend/plugins/kru/docx_payload/` | test_docx_payload.py |
| `backend/plugins/kru/exam_parser_core/` | test_exam_parser_core.py |
| `backend/plugins/kru/extraction_validator/` | test_docx_payload.py |
| `backend/plugins/kru/image_assets/` | test_image_assets.py |
| `backend/plugins/kru/mission_control/` | test_mission_control.py |
| `backend/plugins/kru/models/` | test_e2e_teacher_flow_v28.py, test_academic_context_unique.py, test_uuid_dual_format.py, test_academic_contexts.py, test_admin_school_scope.py, test_analytics_classroom_resolution.py, test_classrooms.py, test_exam_assets.py, … +26 |
| `backend/plugins/kru/obec_db/` | test_obec_db_consolidation.py |
| `backend/plugins/kru/pdf_exporter/` | test_e2e_teacher_flow_v28.py |
| `backend/plugins/kru/school_directory/` | test_school_directory.py |
| `backend/plugins/kru/staff/` | test_staff_assignments.py |
| `backend/plugins/kru/subjects/` | test_subject_catalog.py |
| `backend/plugins/kru/teacher_codes/` | test_subject_catalog.py, test_teacher_code_import.py |
| `backend/plugins/kru/timetable/` | test_teacher_code_import.py, test_timetable_solver.py |

## 2. Frontend — path ที่แก้ → Jest files

| Path (prefix) | Jest ที่ครอบคลุม |
|---|---|
| `frontend/app/admin/` | admin-usage-keymigration.test.tsx, admin-users-thai.test.tsx |
| `frontend/components/admin/` | admin-charts.test.tsx |
| `frontend/components/charts/` | admin-charts.test.tsx |
| `frontend/components/kru/` | DatasetConsentToggle.test.tsx, ScorePasteGrid.test.tsx, first-run-wizard.test.tsx, obec-alignment-matrix.test.tsx, pending-tasks.test.tsx, school-search.test.tsx, workspace-tabs.test.tsx |
| `frontend/components/layout/` | sidebar-admin-nav.test.tsx |
| `frontend/components/shared/` | toast-provider.test.tsx |
| `frontend/components/ui/` | button.test.tsx, button.test.tsx, card.test.tsx, input.test.tsx, modal.test.tsx |
| `frontend/lib/api/` | admin-usage-keymigration.test.tsx, admin-users-thai.test.tsx, api.test.ts, auth.test.ts |
| `frontend/lib/constants/` | app-access.test.ts |
| `frontend/lib/context/` | sidebar-admin-nav.test.tsx |
| `frontend/lib/encryption/` | encryption.test.ts |
| `frontend/lib/i18n/` | utils.test.ts |
| `frontend/lib/keyStorage/` | keyStorage.test.ts |
| `frontend/lib/keyring/` | keyring.test.ts |
| `frontend/lib/kru-api/` | obec-alignment-matrix.test.tsx, pending-tasks.test.tsx |
| `frontend/lib/performance/` | cache.test.ts, memoize.test.ts |
| `frontend/lib/realtime/` | sync-manager.test.ts |
| `frontend/lib/sort-utils/` | sort-utils.test.ts |
| `frontend/lib/staff-assignments/` | staff-assignments.test.ts |
| `frontend/lib/staff-tsv/` | staff-tsv.test.ts |
| `frontend/lib/store/` | sidebar-admin-nav.test.tsx, admin-usage-keymigration.test.tsx, toast-provider.test.tsx, toast-store.test.ts, auth-store.test.ts, project-store.test.ts, realtime-store.test.ts, ui-store.test.ts |
| `frontend/lib/user-table-utils/` | user-table-utils.test.ts |
| `frontend/lib/websocket/` | websocket.test.ts |
| `frontend/types/cockpit/` | cockpit-utils.test.ts |
| `frontend/types/feature-permission/` | feature-permission.test.ts |
| `frontend/types/staff-assignment/` | staff-assignments.test.ts |

## 3. E2E — route ที่แก้ → Playwright specs

| Route root | spec ที่ไปถึง |
|---|---|
| `/` | auth-journey.spec.ts, home-dashboard.spec.ts, sidebar.spec.ts |
| `/admin/curriculum-import` | curriculum.spec.ts |
| `/admin/key-management` | encryption.spec.ts, rbac.spec.ts |
| `/admin/rbac-management` | rbac.spec.ts |
| `/admin/usage` | sidebar.spec.ts |
| `/admin/users` | rbac.spec.ts |
| `/apps` | sidebar.spec.ts |
| `/dashboard` | full-workflow.spec.ts |
| `/documents` | curriculum.spec.ts |
| `/login` | full-workflow.spec.ts, obec-selector.spec.ts, settings-gemini.spec.ts, wave2-obec-coverage.spec.ts |
| `/onboarding` | rbac.spec.ts |
| `/plugins/kru` | auth-journey.spec.ts, curriculum.spec.ts, encryption.spec.ts, exam-docx-upload.spec.ts, full-workflow.spec.ts, kru-core-workflow.spec.ts, obec-selector.spec.ts, rbac.spec.ts, … +5 |
| `/register` | full-workflow.spec.ts |
| `/settings` | encryption.spec.ts, full-workflow.spec.ts, rbac.spec.ts, settings-gemini.spec.ts |
| `/upload` | curriculum.spec.ts, full-workflow.spec.ts |
| `/upload/status` | curriculum.spec.ts |

## 4. E2E — API prefix ที่แตะ → Playwright specs

| API prefix | spec ที่เรียก |
|---|---|
