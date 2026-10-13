# GovDoc (M4 basics)

Thai official-document extraction + archive (`school_documents`) feeding the
SmartDoc connector (`plugins/kru/mission_control/smartdoc_connector.py`).

## Why it exists

คำสั่ง/หนังสือเวียน (.docx) ตกหล่นในไลน์ — this package extracts a canonical
JSON (header/narrative/financial/schedule_activities/deadlines) determinis-
tically (anchors: ด้วย/ตามที่/ในการนี้/จึงเรียนมา… + regex), archives it, and
lets school_admin confirm → the connector turns schedules into calendar
events and deadlines into teacher_action_tasks.

## Contract

* `extract_govdoc(text)` — pure function, canonical JSON + confidence score.
* `parse_thai_date('14 กันยายน 2569')` / `baht_text(45000)` — Thai locale.
* `SchoolDocument` — archive row (status draft → pending_signature → signed →
  archived); `template_id` nullable until BYOT (M2).
* API: `app/api/v1/kru/govdoc.py` (upload/extract/list/confirm/sign).

## Rules

* Deterministic-first (ADR-0002); LLM only as a suggestion pass + HITL confirm.
* UUID both-format (AGENTS 9) + school_id scope + is_active (AGENTS 4).
* Dedupe on connector side by smartdoc_id (checkpoint).
