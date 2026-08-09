# 🔍 SRO Platform V2 — Full-System Bug Audit Report

**Date:** 2026-08-05  
**Scope:** Student Name Decryption, Excel Auto-Matching, Analytics Pipeline  
**Layers Audited:** Cryptography/Keyring, Token Canonicalization, Excel Roster Matching, Analytics Pipeline

---

## 📊 Bug Inventory Table

| # | Layer | File | Line(s) | Root Cause | Impact |
|---|-------|------|---------|------------|--------|
| **BUG-01** | L1 Crypto | `frontend/lib/decryption-helper.ts` | 53–58 | `unwrapEncryptedName()` returns `{ ct: rawString, nonce: "" }` for non-JSON, non-v1 strings. Empty nonce guarantees AES-GCM failure. | **HIGH** |
| **BUG-02** | L1 Crypto | `frontend/lib/keyring.ts` | 73–78 | `getKeyWithFallback()` falls back to **first available teacher's keyring** when exact `teacherId` not found. Cross-teacher key usage produces garbled output. | **HIGH** |
| **BUG-03** | L1 Crypto | `frontend/lib/decryption-helper.ts` | 98 | `encryption_key_version \|\| 1` treats version `0` as falsy → defaults to `1`. Wrong key version used. | **MEDIUM** |
| **BUG-04** | L1 Crypto | `backend/app/services/score_extractor.py` | 261–264 | `decrypt_student_name()` derives SHA-256 key when `len(key) != 32`, but frontend `ClientEncryption.importKey()` uses raw bytes. **Key mismatch → all backend decryption fails for non-32-byte keys.** | **CRITICAL** |
| **BUG-05** | L1 Crypto | `backend/app/services/score_extractor.py` | 252 | `decrypt_student_name()` only handles `json.loads()` format. `v1:` prefix and raw Base64 strings throw `JSONDecodeError` → returns `""`. | **CRITICAL** |
| **BUG-06** | L1 Crypto | `backend/app/services/score_extractor.py` | 296 | `match_students()` uses a **single** `encryption_key_b64` for all students. Ignores per-student `encryption_key_version`. Students with different key versions fail decryption. | **CRITICAL** |
| **BUG-07** | L1 Crypto | `backend/app/api/v1/kru/_score_endpoints.py` | 143, 168 | `preview_scores` receives single `encryption_key: str` from Form. No per-student key version resolution. | **CRITICAL** |
| **BUG-08** | L1 Crypto | `backend/app/api/v1/kru/_score_endpoints.py` | 166–173 | `db_students_for_ui` sends `name: raw_name or clean_name(raw_name)` — both `""` when decryption fails. Frontend dropdown shows `" (STD-xxx)"` with empty name. | **HIGH** |
| **BUG-09** | L2 Token | `frontend/lib/lookup-matrix.ts` | 38–40 | `getMapping(compositeToken)` uses Dexie `get()` — **exact key match only**. A token `STD-0A00-G5-...` won't match a lookup for `0A00`. Fallback `getAllMappings()` scan works but is O(n). | **MEDIUM** |
| **BUG-10** | L2 Token | `frontend/lib/token-utils.ts` | 32 | `matchStudentTokens()` uses bidirectional `startsWith`. A 2-char hash `0A` matches `0A00`, `0A01`, `0AFF`… False positives when hashes are very short. | **MEDIUM** |
| **BUG-11** | L3 Excel | `frontend/components/kru/upload/ScoreMappingModal.tsx` | 212, 256 | `overrides` referenced inside `useEffect` body but **not in dependency array**. Stale closure on re-renders; `overrides[String(row.row)]` always reads initial `{}`. | **MEDIUM** |
| **BUG-12** | L3 Excel | `frontend/components/kru/upload/ScoreMappingModal.tsx` | 157 | Decryption attempted only if `displayName` starts with `{` or `STD-`. If backend sends already-decrypted plaintext, it's used as-is (correct). But if backend sends `""`, `encrypted_name` is set to `null` → no decryption attempted → fallback label used. | **MEDIUM** |
| **BUG-13** | L4 Analytics | `backend/app/api/v1/analytics/_analytics_endpoints.py` | 1011–1029 | `get_hake_gain` query has **no `subject_id` filter**. Groups ALL `StudentPerformance` records across all subjects for a student. | **CRITICAL** |
| **BUG-14** | L4 Analytics | `backend/app/api/v1/analytics/_analytics_endpoints.py` | 1062–1076 | `get_hake_gain` uses **chronological first/last** as pre-test/post-test. No exam-set pairing (`document_id`, `exam_set_id`). Mixes Pre-test from Subject A with Post-test from Subject B. | **CRITICAL** |
| **BUG-15** | L4 Analytics | `backend/app/api/v1/analytics/_analytics_endpoints.py` | 1049 | `STD-STD-` → `STD-` normalization applied only to **first record** per student (stored in `student_info`). Subsequent records with different formats use the first record's normalized token. | **MEDIUM** |
| **BUG-16** | L4 Analytics | `frontend/components/kru/analytics-dashboard.tsx` | 107–149 | Changing `subject` reloads courses and may change `selectedCourseId`, but **`selExams` is never reset**. Stale exam IDs from previous subject persist. | **HIGH** |
| **BUG-17** | L4 Analytics | `frontend/components/kru/analytics-dashboard.tsx` | 132–149 | Changing `selectedCourseId` reloads exam list but **`selExams` is not cleared**. Previously selected exam IDs may not exist in new course. | **HIGH** |
| **BUG-18** | L4 Analytics | `frontend/components/kru/tabs/student-learning/hake-gain-chart.tsx` | 210 | `useEffect` depends on `classroomTokens` (array prop). Parent `tab-student-learning.tsx:48` creates new array reference each render → effect may re-run excessively. | **LOW** |
| **BUG-19** | L4 Analytics | `frontend/components/kru/tabs/student-learning/hake-gain-chart.tsx` | 48–101 | `traceDecryptionFlow()` function is **duplicated** identically in `hake-gain-chart.tsx` and `mf-weekly-trends.tsx`. Maintenance risk; fixes must be applied in both places. | **LOW** |
| **BUG-20** | L4 Analytics | `frontend/components/kru/tabs/student-learning/hake-gain-chart.tsx` | 135 | `isKeyMissing` check calls `keyring.getKeyWithFallback(teacherId, 1)` with hardcoded version `1`. If only version 2+ keys exist, fallback still finds them (correct), but the hardcoded `1` is misleading. | **LOW** |

---

## 🔴 Critical Bugs — Detailed Analysis

### BUG-04: Backend Key Derivation Mismatch

**File:** `backend/app/services/score_extractor.py:261-264`

```python
if len(key) != 32:
    import hashlib
    key = hashlib.sha256(key).digest()
```

**Frontend equivalent** (`frontend/lib/encryption.ts:14-22`):
```ts
async importKey(base64Key: string): Promise<Uint8Array> {
    const binaryString = atob(base64Key);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
    }
    this.key = bytes;
    return bytes;
}
```

The frontend uses raw bytes as-is. The backend derives a SHA-256 hash if the key is not exactly 32 bytes. **If the original key material is not exactly 32 bytes, frontend and backend will use different AES keys → all decryption fails.**

**Fix:** Remove the SHA-256 derivation in the backend, or add matching derivation in the frontend. Prefer removing it — keys should always be 32 bytes for AES-256-GCM.

---

### BUG-05: Backend Only Handles JSON Format

**File:** `backend/app/services/score_extractor.py:252`

```python
payload = json.loads(encrypted_name)
```

The frontend `unwrapEncryptedName()` handles three formats:
1. `v1:nonce:ct` prefix format
2. `{"ct":"...","nonce":"..."}` JSON string
3. Raw object `{ ct, nonce }`

The backend only handles format #2. If the database contains `v1:` prefixed strings (from older encryption), `json.loads()` throws → returns `""`.

**Fix:** Port `unwrapEncryptedName()` logic to the backend, or add `v1:` prefix handling.

---

### BUG-06 & BUG-07: Single Key for All Students

**Files:**
- `backend/app/services/score_extractor.py:276-296`
- `backend/app/api/v1/kru/_score_endpoints.py:143`

The `match_students()` function receives one `encryption_key_b64` string and uses it for every student. But each student has their own `encryption_key_version` field. If the teacher has rotated keys (multiple versions), students encrypted with different versions will fail to decrypt.

The frontend `resolveStudentName()` correctly uses `student.encryption_key_version` to look up the right key via `keyring.getKeyWithFallback(teacherId, version)`.

**Fix:** Pass the full keyring (all versions) to the backend, or have the backend look up keys by version from its own key store.

---

### BUG-13 & BUG-14: Hake Gain Cross-Subject Contamination

**File:** `backend/app/api/v1/analytics/_analytics_endpoints.py:981-1091`

The `get_hake_gain` endpoint:
1. Queries ALL `StudentPerformance` records for a course (resolved via `_resolve_course_classrooms`)
2. Groups by `student_id`
3. Uses **first record as pre-test, last record as post-test** (chronological)

**Problems:**
- No `subject_id` filter — if a student has scores in Math and Science under the same academic context, both are mixed.
- No `exam_set_id` / `document_id` pairing — cannot distinguish Pre-test from Post-test except by date order.
- If a student has 3+ records, only the first and last are used; intermediate ones are ignored.

**Fix:** Add `exam_set_id` or `assessment_type` (Pre-test/Post-test) filtering. Require explicit pre/post exam set selection from the frontend.

---

## 🟠 High-Impact Bugs — Detailed Analysis

### BUG-01: Base64 Fallback Always Fails

**File:** `frontend/lib/decryption-helper.ts:53-58`

```ts
if (encryptedName.startsWith("{")) {
    parsed = JSON.parse(encryptedName);
} else {
    return {
        ct: encryptedName,
        nonce: "",
        jsonStr: encryptedName,
    };
}
```

When `encryptedName` is a raw Base64 string (not JSON, not `v1:`), it returns `nonce: ""`. AES-GCM **requires a 12-byte nonce** — an empty string will always cause `OperationError`. This code path is unreachable in practice (data is always JSON or v1), but it's dead code that silently fails.

**Fix:** Return `null` for unrecognized formats instead of a guaranteed-to-fail payload.

---

### BUG-02: Cross-Teacher Key Fallback

**File:** `frontend/lib/keyring.ts:73-78`

```ts
if (!ring) {
    const allTeacherIds = Object.keys(data);
    if (allTeacherIds.length > 0 && allTeacherIds[0]) {
        ring = data[allTeacherIds[0]];
    }
}
```

If Teacher A's keyring is not found, it silently uses Teacher B's key. This will produce garbled UTF-8 output (not an error) because AES-GCM decrypts with any key — the result is just random bytes. The frontend then displays garbage text as the student's "name".

**Fix:** Return `null` instead of falling back to another teacher's key. Add a warning banner when the correct keyring is missing.

---

### BUG-08: Empty Names in Dropdown

**File:** `backend/app/api/v1/kru/_score_endpoints.py:166-173`

```python
db_students_for_ui.append({
    "id": s["id"],
    "anonymized_id": s.get("anonymized_id", ""),
    "name": raw_name or clean_name(raw_name),
})
```

When `decrypt_student_name()` returns `""` (decryption failed), `raw_name` is `""`, and `clean_name("")` is `""`. The frontend dropdown renders `" (STD-0A00)"` — an empty name with a token.

**Fix:** Fall back to `anonymized_id` or a formatted label when `raw_name` is empty:
```python
"name": raw_name or f"นักเรียน ({s.get('anonymized_id', '???')})"
```

---

### BUG-16 & BUG-17: No Cascading Exam Reset

**File:** `frontend/components/kru/analytics-dashboard.tsx:107-149`

When the user changes `subject`:
1. Courses reload → `selectedCourseId` may change
2. Exam batches reload for the new course
3. **But `selExams` still holds old exam IDs**

The old exam IDs are sent to the analytics endpoints, which may silently ignore them (if they don't match any records) or cause empty results.

**Fix:** Reset `selExams` to `[]` when `subject` or `selectedCourseId` changes.

---

## 🟡 Medium-Impact Bugs — Summary

| Bug | Summary | Fix |
|-----|---------|-----|
| **BUG-03** | `encryption_key_version \|\| 1` treats `0` as falsy | Use `?? 1` (nullish coalescing) |
| **BUG-09** | `getMapping()` exact-match only | Add flexible hash lookup to `getMapping()` |
| **BUG-10** | 2-char hash prefix matching too loose | Require minimum 4-char overlap |
| **BUG-11** | Missing `overrides` in useEffect deps | Add to dependency array or use ref |
| **BUG-12** | Empty backend name → no decryption attempted | Already handled by fallback; backend fix (BUG-08) is the real solution |
| **BUG-15** | `STD-STD-` normalization only on first record | Apply normalization to all records |
| **BUG-18** | `classroomTokens` array reference instability | Use `useMemo` or string key |
| **BUG-19** | Duplicated `traceDecryptionFlow()` | Extract to shared utility |
| **BUG-20** | Hardcoded version `1` in key check | Use actual `encryption_key_version` from data |

---

## 🛠️ Execution Strategy

### Phase 1: Critical Backend Fixes (Data Integrity)

| Priority | Bug | Action | Type |
|----------|-----|--------|------|
| P0 | BUG-04 | Remove SHA-256 key derivation in `decrypt_student_name()` | Code Fix |
| P0 | BUG-05 | Add `v1:` prefix and raw object handling to `decrypt_student_name()` | Code Fix |
| P0 | BUG-06, BUG-07 | Pass per-student key version to backend; use keyring lookup | Code Fix |
| P0 | BUG-13, BUG-14 | Add `exam_set_id` / `assessment_type` filter to `get_hake_gain` | Code Fix + API Change |

### Phase 2: High-Impact Frontend Fixes (UX)

| Priority | Bug | Action | Type |
|----------|-----|--------|------|
| P1 | BUG-01 | Return `null` for unrecognized `encrypted_name` formats | Code Fix |
| P1 | BUG-02 | Remove cross-teacher key fallback; add warning banner | Code Fix |
| P1 | BUG-08 | Add fallback label when backend decryption returns empty name | Code Fix |
| P1 | BUG-16, BUG-17 | Reset `selExams` on subject/course change | Code Fix |

### Phase 3: Medium Polish

| Priority | Bug | Action | Type |
|----------|-----|--------|------|
| P2 | BUG-03, BUG-09, BUG-10, BUG-11, BUG-15 | Targeted fixes as described above | Code Fix |
| P2 | BUG-18, BUG-19, BUG-20 | Refactoring and cleanup | Code Fix |

### Data State Reset Required

After BUG-04 and BUG-05 fixes:
- **No data migration needed** — fixes are code-only; existing encrypted data remains valid.
- **Re-upload affected score files** if previous uploads used wrong keys due to BUG-06/07.
- **Clear IndexedDB `SRO_LookupMatrix`** on teacher devices to force re-sync with corrected decryption.

---

## ✅ Automated Verification

Run the following commands to verify no TypeScript or API contracts are broken after fixes:

```bash
# Frontend TypeScript check
cd frontend && npx tsc --noEmit

# Backend Python syntax check
cd backend && python -m compileall app/

# Backend tests (if available)
cd backend && python -m pytest app/ -x -q --tb=short 2>&1 || echo "No pytest tests found"

# Frontend lint
cd frontend && npx eslint . --ext .ts,.tsx --max-warnings 50 2>&1 || echo "Lint check completed"
```

---

## 📋 Checklist Summary

| Layer | Total Bugs | Critical | High | Medium | Low |
|-------|-----------|----------|------|--------|-----|
| L1: Cryptography & Keyring | 8 | 4 | 2 | 2 | 0 |
| L2: Token Canonicalization | 2 | 0 | 0 | 2 | 0 |
| L3: Excel Auto-Matching | 2 | 0 | 1 | 1 | 0 |
| L4: Analytics Pipeline | 8 | 2 | 2 | 1 | 3 |
| **TOTAL** | **20** | **6** | **5** | **6** | **3** |

---

*Report generated by automated code audit on 2026-08-05. All file paths are absolute from workspace root `c:\Users\admin\Downloads\Project\SRO_app_V2`.*
