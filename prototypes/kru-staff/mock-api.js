/* ════════════════════════════════════════════════════════════════════════
 * mock-api.js — window.KruApi mirrors kruApi (lib/kru-api.ts) 1:1.
 *
 * Every method has the SAME name/signature/response envelope as production,
 * so swapping `KruApi` → `kruApi` when porting back is mechanical. Responses
 * use `{ data: ... }` like axios. Mutations write to window.MockDB in memory.
 *
 * Emulates backend behaviour where it matters for UX testing:
 *   - identifier-conflict warnings on saveStaffBatch (placeholder code/email)
 *   - T### / SUBJ-### generation, snapshot revision creation (ADR-0020)
 *   - name-based teacher matching (no collapse of unrelated placeholders)
 * ════════════════════════════════════════════════════════════════════════ */
(function () {
"use strict";

const DB = () => window.MockDB;
const DELAY = () => new Promise((r) => setTimeout(r, 250 + Math.random() * 350));
const ok = (data) => ({ data });

const key = (y, t) => `${y}-${t}`;
const norm = (s) => (s ?? "").trim();
const lower = (s) => norm(s).toLowerCase();
const fullName = (t) => `${t.first_name} ${t.last_name ?? ""}`.trim();

function findTeacherByCode(code) {
  return DB().teachers.find((t) => lower(t.teacher_code) === lower(code)) ?? null;
}
function findTeacherByEmail(email) {
  return DB().teachers.find((t) => t.email && lower(t.email) === lower(email)) ?? null;
}
function findTeacherByName(first, last) {
  const n1 = lower(`${first} ${last}`);
  return DB().teachers.find((t) => lower(`${t.first_name} ${t.last_name}`) === n1) ?? null;
}
function findSubjectByCode(code) {
  return DB().subjects.find((s) => s.subject_code && lower(s.subject_code) === lower(code)) ?? null;
}
function findSubjectByName(name) {
  return DB().subjects.find((s) => lower(s.name) === lower(name)) ?? null;
}

/** Thai-title-aware name agreement — mirrors backend plugins/kru/teacher_codes.py
 *  (title-only differences are accepted; different names are rejected). */
const TITLE_TOKENS = [
  "นางสาว", "นาย", "นาง", "เด็กชาย", "เด็กหญิง", "ด.ช.", "ด.ญ.", "ดร.", "อาจารย์",
  "อ.", "ครู", "mr.", "mrs.", "ms.", "miss", "prof.", "dr.",
];
function stripNameTitle(name) {
  let s = norm(name);
  for (;;) {
    let stripped = false;
    for (const t of TITLE_TOKENS) {
      if (s.startsWith(t) || s.startsWith(t + " ")) {
        s = s.slice(t.length).trim();
        stripped = true;
        break;
      }
    }
    if (!stripped) break;
  }
  return s;
}
function namesAgree(storedName, fileName) {
  const a = stripNameTitle(storedName).toLowerCase();
  const b = stripNameTitle(fileName).toLowerCase();
  return a === b;
}

// ── room resolution (contract v2) — registry is the single source; unknown
// names auto-create a room (auto_created=true) and emit a warning, mirroring
// how the subjects catalog handles unknown subjects on import.
function resolveRoomOrCreate(name, rowNum, warnings, preferType) {
  const nm = norm(name);
  if (!nm) return null;
  let r = window.KruData.roomByName(nm);
  if (!r) {
    r = window.KruData.buildRoomFromName(nm);
    if (preferType) r.room_type = preferType;
    DB().rooms.push(r);
    warnings.push({ row: rowNum, message: `สร้างห้อง "${nm}" ให้อัตโนมัติในทะเบียนห้อง` });
  }
  return r;
}

/** how many assignment references point at a room (for delete guards). */
function countRoomUsage(roomId) {
  let n = 0;
  Object.values(DB().assignments).forEach((items) => {
    items.forEach((a) => {
      (a.homeroom_assignments ?? []).forEach((h) => { if (h.classroom_id === roomId) n++; });
      (a.subject_assignments ?? []).forEach((s) => {
        if (s.classroom_id === roomId) n++;
        if (s.lab_classroom_id === roomId) n++;
      });
    });
  });
  return n;
}

/** v6.1 — duty location name → duty_locations registry; auto-creates when
 *  missing (order = max+1, default_time_slot = row slot). Mirrors
 *  resolveRoomOrCreate — used by saveDuty + bulkCreateDuties. */
function resolveDutyLocationOrCreate(name, timeSlot) {
  const nm = norm(name);
  if (!nm) return null;
  const loc = DB().duty_locations.find((l) => lower(l.name) === lower(nm));
  if (loc) {
    if (timeSlot && !loc.default_time_slot) loc.default_time_slot = norm(timeSlot);
    return loc;
  }
  const maxOrder = DB().duty_locations.reduce((m, l) => Math.max(m, l.order ?? 0), 0);
  const created = {
    id: DB().newDutyLocationId(), name: nm,
    default_time_slot: norm(timeSlot),
    default_time_slots: norm(timeSlot) ? [norm(timeSlot)] : [],
    order: maxOrder + 1,
  };
  DB().duty_locations.push(created);
  return created;
}

// ══════════════════════ staff API (mirrors kruApi methods) ═════════════════
const KruApi = {

  // GET kru/staff/teachers — TeacherRosterListResponse
  async getStaffTeachers(params = {}) {
    await DELAY();
    let items = DB().teachers.slice();
    const q = lower(params.q ?? "");
    if (q) {
      items = items.filter((t) =>
        lower(t.full_name).includes(q) || lower(t.teacher_code).includes(q) ||
        lower(t.email).includes(q) || lower(t.department).includes(q));
    }
    return ok({ items, total: items.length });
  },

  // GET kru/staff/assignments — TermAssignmentListResponse
  async getStaffAssignments(params = {}) {
    await DELAY();
    const k = key(params.academic_year, params.term);
    if (params.revision_no != null) {
      const rev = DB().revisions[k]?.[params.revision_no];
      return ok({ items: rev ? JSON.parse(JSON.stringify(rev)) : [] });
    }
    return ok({ items: JSON.parse(JSON.stringify(DB().assignments[k] ?? [])) });
  },

  // GET kru/staff/assignments/terms — TermSnapshotListResponse
  async getStaffTerms() {
    await DELAY();
    return ok({ items: DB().snapshots.slice() });
  },

  // POST kru/staff/assignments/batch-save — BatchSaveRequest → BatchSaveResponse
  async saveStaffBatch(payload) {
    await DELAY();
    const { academic_year, term, rows = [] } = payload;
    const errors = [], warnings = [];
    const k = key(academic_year, term);

    // per-row upsert — mirrors _upsert_teacher_by_fields identifier guard
    const byTeacher = new Map();
    const subjSeen = new Map(); // key: name|levels → subject spec (for auto-create)
    rows.forEach((row, i) => {
      const rowNum = i + 1;
      const errs = window.KruData.validateStaffRow(row, rowNum);
      if (errs.length) { errs.forEach((e) => errors.push({ row: rowNum, message: e })); return; }

      // ── identifier-match-with-name-agreement (Part A guard) ──
      let t = null;
      const fName = norm(row.first_name), lName = norm(row.last_name);
      const fileFull = `${fName} ${lName}`.trim();
      if (row.teacher_code) {
        const owner = findTeacherByCode(row.teacher_code);
        if (owner && !namesAgree(fullName(owner), fileFull)) {
          warnings.push({
            row: rowNum,
            message: `รหัสครู "${row.teacher_code}" เป็นของ ${fullName(owner)} — ใช้ชื่อหาครูแทน`,
          });
        } else if (owner) t = owner;
      }
      if (!t && row.email) {
        const owner = findTeacherByEmail(row.email);
        if (owner && !namesAgree(fullName(owner), fileFull)) {
          warnings.push({
            row: rowNum,
            message: `อีเมล "${row.email}" เป็นของ ${fullName(owner)} — ใช้ชื่อหาครูแทน`,
          });
        } else if (owner) t = owner;
      }
      if (!t) t = findTeacherByName(fName, lName);

      // create when no match — generate T### when code missing/conflicted
      if (!t) {
        const code = row.teacher_code && !findTeacherByCode(row.teacher_code)
          ? norm(row.teacher_code)
          : DB().generateTeacherCode();
        t = {
          id: DB().newTeacherId(), teacher_code: code, employee_id: null,
          title: null, first_name: fName, last_name: lName,
          full_name: `${fName} ${lName}`.trim(), email: norm(row.email) || null,
          department: norm(row.department) || null, program_type: norm(row.program_type) || "regular",
          academic_rank: null, academic_roles: [], status: "active",
          homeroom_classrooms: [], is_active: true,
        };
        DB().teachers.push(t);
      }

      // subject-code collision → catalog resolves; else drop to NULL + warn
      let subjectCode = norm(row.subject_code) || null;
      if (subjectCode) {
        const catalogOwner = findSubjectByCode(subjectCode);
        if (catalogOwner && lower(catalogOwner.name) !== lower(row.subject_name)) {
          warnings.push({
            row: rowNum,
            message: `รหัสวิชา "${subjectCode}" ชนกับ catalog (${catalogOwner.name}) — ใช้รหัส catalog`,
          });
          subjectCode = catalogOwner.subject_code;
        }
      }

      if (!byTeacher.has(t.id)) {
        byTeacher.set(t.id, { teacher: t, homerooms: new Map(), subjects: [] });
      }
      const acc = byTeacher.get(t.id);
      if (row.homeroom_classroom) {
        const rm = resolveRoomOrCreate(row.homeroom_classroom, rowNum, warnings);
        if (rm) acc.homerooms.set(rm.name, rm);
      }
      if (row.subject_name || row.subject_code || row.classroom_name) {
        // v5 — multi co-teacher: array is canonical; legacy single code still read
        const coCodes = row.secondary_teacher_codes?.length
          ? row.secondary_teacher_codes
          : (row.secondary_teacher_code ? [row.secondary_teacher_code] : []);
        const secs = coCodes.map((c) => {
          const t = findTeacherByCode(c);
          if (!t) warnings.push({ row: rowNum, message: `ไม่พบครูร่วมสอนรหัส "${c}"` });
          return t;
        }).filter(Boolean);
        const cr = resolveRoomOrCreate(row.classroom_name, rowNum, warnings);
        const lr = row.lab_classroom_name
          ? resolveRoomOrCreate(row.lab_classroom_name, rowNum, warnings, "lab") : null;
        acc.subjects.push({
          subject_code: subjectCode, subject_name: norm(row.subject_name),
          room: cr, lab_room: lr, periods: row.periods_per_week,
          dbl: !!row.is_double_period, sec: secs[0] ?? null, secs,
        });

        // ── subject-catalog auto-create (contract v2) ──
        if (row.subject_name) {
          const lvls = cr ? [window.KruData.gradeLevelFromRoomName(cr.name)].filter(Boolean) : [];
          const knownAreas = [...window.KruData.SUBJECT_AREAS_TH, "กิจกรรมพัฒนาผู้เรียน"];
          const area = norm(row.department) && knownAreas.includes(norm(row.department))
            ? norm(row.department)
            : window.KruData.mapSubjectToDepartment(row.subject_name) ?? null;
          const skey = `${lower(row.subject_name)}|${[...lvls].sort().join(",")}`;
          if (!subjSeen.has(skey)) subjSeen.set(skey, { name: norm(row.subject_name), subject_code: subjectCode, subject_area: area, grade_levels: lvls });
        }
      }
    });

    // rebuild working assignments for the term (mock keeps latest only)
    const items = [...byTeacher.values()].map(({ teacher: t, homerooms, subjects }) => {
      const total = subjects.reduce((s, x) => s + x.periods, 0);
      const id = DB().newAssignmentId();
      t.homeroom_classrooms = [...homerooms.keys()];
      return {
        id, teacher_id: t.id, teacher_code: t.teacher_code,
        teacher_name: t.full_name, teacher_email: t.email,
        department: t.department, program_type: t.program_type,
        max_weekly_periods: 20,
        homeroom_assignments: [...homerooms.values()].map((rm, i) => ({
          id: `${id}-h${i}`, classroom_id: rm.id, classroom_name: rm.name, is_primary: i === 0,
        })),
        subject_assignments: subjects.map((s, i) => ({
          id: `${id}-s${i}`, subject_code: s.subject_code,
          subject_name: s.subject_name,
          classroom_id: s.room?.id ?? null, classroom_name: s.room?.name ?? null,
          periods_per_week: s.periods, is_double_period: s.dbl,
          lab_classroom_id: s.lab_room?.id ?? null,
          lab_classroom_name: s.lab_room?.name ?? null,
          secondary_teacher_id: s.sec?.id ?? null,
          secondary_teacher_name: s.sec?.full_name ?? null,
          secondary_teacher_names: (s.secs ?? []).map((x) => x.full_name),
        })),
        total_periods_assigned: total,
        workload_status: window.KruData.workloadStatusFor(total, 20),
      };
    });
    DB().assignments[k] = items;

    // upsert subjects into the catalog — dedupe by code or name+grade_levels
    let createdSubjects = 0;
    subjSeen.forEach((sp) => {
      const exists = DB().subjects.some((x) =>
        (sp.subject_code && x.subject_code === sp.subject_code) ||
        (x.name === sp.name &&
          JSON.stringify([...(x.grade_levels ?? [])].sort()) === JSON.stringify([...sp.grade_levels].sort())));
      if (exists) return;
      DB().subjects.push({
        id: DB().newSubjectId(), name: sp.name,
        subject_code: sp.subject_code || DB().generateSubjectCode(),
        subject_area: sp.subject_area, grade_levels: sp.grade_levels,
        auto_created: true, is_active: true, card_count: 0, teachers: [],
      });
      createdSubjects++;
      warnings.push({ row: null, message: `สร้างวิชา "${sp.name}" อัตโนมัติ` });
    });

    // ADR-0020: every save creates a new snapshot revision
    const revs = DB().snapshots.filter((s) => s.academic_year === academic_year && s.term === term);
    const revNo = (revs.reduce((m, s) => Math.max(m, s.revision_no), 0)) + 1;
    DB().snapshots.push({
      academic_year, term, revision_no: revNo,
      label: payload.label ?? `เทอม ${term}-${revNo}`, teacher_count: items.length,
      created_at: new Date().toISOString(), created_by_name: "ผู้ใช้ (mock)",
      note: payload.note ?? null,
    });
    DB().revisions[k] = DB().revisions[k] ?? {};
    DB().revisions[k][revNo] = JSON.parse(JSON.stringify(items));

    return ok({
      saved_teachers: byTeacher.size,
      saved_assignments: items.reduce((s, it) => s + it.subject_assignments.length, 0),
      created_subjects: createdSubjects,
      errors, warnings,
    });
  },

  // POST kru/staff/assignments/clone-term
  async cloneStaffTerm(payload) {
    await DELAY();
    const { source_year, source_term, target_year, target_term } = payload;
    if (source_year === target_year && source_term === target_term) {
      throw { response: { data: { detail: "ปลายทางซ้ำกับต้นทาง" } } };
    }
    const src = DB().assignments[key(source_year, source_term)] ?? [];
    const copied = JSON.parse(JSON.stringify(src));
    DB().assignments[key(target_year, target_term)] = copied;
    DB().revisions[key(target_year, target_term)] =
      DB().revisions[key(target_year, target_term)] ?? {};
    const revNo = 1;
    DB().revisions[key(target_year, target_term)][revNo] = copied;
    DB().snapshots.push({
      academic_year: target_year, term: target_term, revision_no: revNo,
      label: `เทอม ${target_term}-${revNo}`, teacher_count: copied.length,
      created_at: new Date().toISOString(), created_by_name: "ผู้ใช้ (mock)",
      note: `โคลนจาก ${source_year}/${source_term}`,
    });
    return ok({
      cloned_teachers: copied.length,
      cloned_assignments: copied.reduce((s, it) => s + (it.subject_assignments?.length ?? 0), 0),
      target_exists: false, skipped_inactive: 0, skipped_teachers: [],
    });
  },

  // POST kru/staff/terms — create a new term record (contract v2.8 — backend
  // must implement): clean slate or clone-from-source with granular options.
  async createTerm(payload) {
    await DELAY();
    const { academic_year, term, strategy = "clean",
            source_year, source_term, clone_options = {} } = payload ?? {};
    const ay = norm(academic_year);
    const t = String(term ?? "").trim();
    if (!/^\d{4}$/.test(ay)) {
      throw { response: { data: { detail: "ปีการศึกษาต้องเป็นตัวเลข 4 หลัก (เช่น 2569)" } } };
    }
    if (!["1", "2", "3"].includes(t)) {
      throw { response: { data: { detail: "ภาคเรียนไม่ถูกต้อง — เลือก 1, 2 หรือ 3 (ฤดูร้อน)" } } };
    }
    if (DB().terms.some((x) => x.academic_year === ay && x.term === t)) {
      throw { response: { data: { detail: `มีปี ${ay} เทอม ${t} อยู่ในระบบแล้ว` } } };
    }
    if (strategy === "clone") {
      if (!source_year || !source_term) {
        throw { response: { data: { detail: "ต้องเลือกเทอมต้นทางสำหรับการโคลน" } } };
      }
      if (source_year === ay && source_term === t) {
        throw { response: { data: { detail: "ปลายทางซ้ำกับเทอมต้นทาง" } } };
      }
      if (!DB().terms.some((x) => x.academic_year === source_year && x.term === source_term)) {
        throw { response: { data: { detail: `ไม่พบเทอมต้นทาง ${source_year}/${source_term}` } } };
      }
    }

    const rec = { id: DB().newTermId(), academic_year: ay, term: t,
      created_at: new Date().toISOString(), created_by_name: "ผู้ใช้ (mock)" };
    DB().terms.push(rec);
    const k = key(ay, t);
    const items = DB().assignments[k] ?? (DB().assignments[k] = []);
    items.length = 0;

    let clonedTeachers = 0, clonedActivities = 0;
    if (strategy === "clone") {
      const sk = key(source_year, source_term);
      const src = DB().assignments[sk] ?? [];
      const copyStaff = clone_options.staff_roles !== false;
      const copyHome = clone_options.homeroom !== false;
      const copyLoad = clone_options.teaching_load !== false;
      if (copyStaff) {
        src.forEach((a) => {
          const id = DB().newAssignmentId();
          const homerooms = copyHome ? (a.homeroom_assignments ?? []) : [];
          const subs = copyLoad ? (a.subject_assignments ?? []) : [];
          items.push({
            ...JSON.parse(JSON.stringify(a)),
            id,
            homeroom_assignments: homerooms.map((h, i) => ({ ...h, id: `${id}-h${i}` })),
            subject_assignments: subs.map((s, i) => ({ ...s, id: `${id}-s${i}` })),
            total_periods_assigned: copyLoad ? (a.total_periods_assigned ?? 0) : 0,
            workload_status: copyLoad ? a.workload_status : "UNDERLOAD",
          });
        });
        clonedTeachers = items.length;
      }
      if (clone_options.special_activities !== false) {
        DB().activities
          .filter((a) => a.academic_year === source_year && a.term === source_term && a.is_active)
          .forEach((a) => {
            const c = JSON.parse(JSON.stringify(a));
            c.id = DB().newActivityId();
            c.academic_year = ay; c.term = t;
            c.auto_created = false;
            DB().activities.push(c);
            clonedActivities++;
          });
      }
    }

    // seed revision 1 so the new term shows up in history + clone source lists
    const revNo = 1;
    DB().revisions[k] = DB().revisions[k] ?? {};
    DB().revisions[k][revNo] = JSON.parse(JSON.stringify(items));
    DB().snapshots.push({
      academic_year: ay, term: t, revision_no: revNo,
      label: `เทอม ${t}-${revNo} (ใหม่)`, teacher_count: items.length,
      created_at: new Date().toISOString(), created_by_name: "ผู้ใช้ (mock)",
      note: strategy === "clone" ? `โคลนจาก ${source_year}/${source_term}` : "เริ่มจากว่างเปล่า",
    });

    return ok({
      term: { id: rec.id, academic_year: ay, term: t },
      created_assignments: items.length,
      cloned_teachers: clonedTeachers,
      cloned_activities: clonedActivities,
    });
  },

  // POST kru/staff/assignments/snapshot — manual snapshot of current term state (append-only)
  async createSnapshot(payload) {
    await DELAY();
    const { academic_year, term, label, note } = payload ?? {};
    const k = key(academic_year, term);
    const items = DB().assignments[k] ?? [];
    const revs = DB().snapshots.filter((s) => s.academic_year === academic_year && s.term === term);
    const revNo = (revs.reduce((m, s) => Math.max(m, s.revision_no), 0)) + 1;
    const snap = {
      academic_year, term, revision_no: revNo,
      label: norm(label) || `เทอม ${term}-${revNo}`,
      teacher_count: items.length,
      created_at: new Date().toISOString(), created_by_name: "ผู้ใช้ (mock)",
      note: note ?? null,
    };
    DB().snapshots.push(snap);
    DB().revisions[k] = DB().revisions[k] ?? {};
    DB().revisions[k][revNo] = JSON.parse(JSON.stringify(items));
    return ok({ snapshot: snap });
  },

  // POST kru/staff/teachers/profile — ProfileSaveRequest
  async saveStaffProfile(payload) {
    await DELAY();
    const { academic_year, term, teacher: tr, homeroom_classrooms = [] } = payload;
    let t = tr.teacher_code ? findTeacherByCode(tr.teacher_code) : null;
    if (!t) t = findTeacherByName(tr.first_name, tr.last_name ?? "");
    if (!t) {
      t = {
        id: DB().newTeacherId(),
        teacher_code: tr.teacher_code || DB().generateTeacherCode(),
        employee_id: tr.employee_id ?? null, title: tr.title ?? null,
        first_name: norm(tr.first_name), last_name: norm(tr.last_name),
        full_name: `${norm(tr.first_name)} ${norm(tr.last_name)}`.trim(),
        email: tr.email ?? null, department: tr.department ?? null,
        program_type: tr.program_type ?? "regular",
        academic_rank: tr.academic_rank ?? null,
        academic_roles: tr.academic_roles ?? [], status: tr.status ?? "active",
        homeroom_classrooms: [], is_active: true,
      };
      DB().teachers.push(t);
    } else {
      Object.assign(t, {
        title: tr.title ?? t.title, email: tr.email ?? t.email,
        department: tr.department ?? t.department,
        program_type: tr.program_type ?? t.program_type,
        academic_rank: tr.academic_rank ?? t.academic_rank,
        academic_roles: tr.academic_roles ?? t.academic_roles,
        status: tr.status ?? t.status,
      });
    }
    // resolve homeroom names → room ids (auto-create missing rooms — contract v2)
    const warnings = [];
    const hr = homeroom_classrooms
      .map((nm) => resolveRoomOrCreate(nm, 0, warnings)).filter(Boolean);
    t.homeroom_classrooms = hr.map((rm) => rm.name);

    // reflect homeroom into the term assignment row
    const k = key(academic_year, term);
    const items = DB().assignments[k] ?? (DB().assignments[k] = []);
    let a = items.find((x) => x.teacher_id === t.id);
    if (!a) {
      const id = DB().newAssignmentId();
      a = {
        id, teacher_id: t.id, teacher_code: t.teacher_code, teacher_name: t.full_name,
        teacher_email: t.email, department: t.department, program_type: t.program_type,
        max_weekly_periods: 20, homeroom_assignments: [], subject_assignments: [],
        total_periods_assigned: 0, workload_status: "UNDERLOAD",
      };
      items.push(a);
    }
    a.homeroom_assignments = hr.map((rm, i) => ({
      id: `${a.id}-h${i}`, classroom_id: rm.id, classroom_name: rm.name, is_primary: i === 0,
    }));
    return ok({ teacher_id: t.id, term_assignment_id: a.id, homeroom_saved: hr.length, revision_no: null, warnings });
  },

  // POST kru/staff/teachers/{id}/assignments — AssignmentSaveRequest
  async saveTeacherAssignments(teacherId, payload) {
    await DELAY();
    const { academic_year, term, subjects = [] } = payload;
    const t = DB().teachers.find((x) => x.id === teacherId);
    if (!t) throw { response: { data: { detail: "ไม่พบครู" } } };
    const k = key(academic_year, term);
    const items = DB().assignments[k] ?? (DB().assignments[k] = []);
    let a = items.find((x) => x.teacher_id === teacherId);
    if (!a) {
      const id = DB().newAssignmentId();
      a = {
        id, teacher_id: t.id, teacher_code: t.teacher_code, teacher_name: t.full_name,
        teacher_email: t.email, department: t.department, program_type: t.program_type,
        max_weekly_periods: 20, homeroom_assignments: [], subject_assignments: [],
        total_periods_assigned: 0, workload_status: "UNDERLOAD",
      };
      items.push(a);
    }
    const flat = [];
    const warnings = [];
    subjects.forEach((s) => {
      (s.classrooms ?? []).forEach((room) => {
        const sec = s.secondary_teacher_code ? findTeacherByCode(s.secondary_teacher_code) : null;
        const cr = resolveRoomOrCreate(room, 0, warnings);
        const lr = s.lab_classroom_name
          ? resolveRoomOrCreate(s.lab_classroom_name, 0, warnings, "lab") : null;
        flat.push({
          id: `${a.id}-s${flat.length}`, subject_code: s.subject_code ?? null,
          subject_name: s.subject_name,
          classroom_id: cr?.id ?? null, classroom_name: cr?.name ?? norm(room),
          periods_per_week: s.periods_per_week ?? 1, is_double_period: !!s.is_double_period,
          lab_classroom_id: lr?.id ?? null, lab_classroom_name: lr?.name ?? null,
          secondary_teacher_id: sec?.id ?? null, secondary_teacher_name: sec?.full_name ?? null,
          secondary_teacher_names: sec ? [sec.full_name] : [],
        });
      });
    });
    a.subject_assignments = flat;
    a.total_periods_assigned = flat.reduce((s, x) => s + x.periods_per_week, 0);
    a.workload_status = window.KruData.workloadStatusFor(a.total_periods_assigned, 20);
    return ok({ teacher_id: t.id, term_assignment_id: a.id, saved_subjects: flat.length, total_periods: a.total_periods_assigned, revision_no: null, warnings });
  },

  // POST kru/staff/teachers/merge — MergeTeachersRequest
  async mergeStaffTeachers(payload) {
    await DELAY();
    const { target_teacher_id, source_teacher_ids = [] } = payload;
    let merged = 0;
    Object.values(DB().assignments).forEach((items) => {
      const keep = [];
      for (const a of items) {
        if (source_teacher_ids.includes(a.teacher_id)) { merged += a.subject_assignments.length; continue; }
        keep.push(a);
      }
      items.length = 0; items.push(...keep);
    });
    DB().teachers = DB().teachers.filter(
      (t) => t.id === target_teacher_id || !source_teacher_ids.includes(t.id));
    return ok({ moved_snapshots: 0, merged_children: merged, skipped_children: 0, moved_classrooms: 0, moved_user: false, deleted_sources: source_teacher_ids.length });
  },

  // POST kru/staff/teachers/{id}/deactivate
  async deactivateStaffTeacher(id) {
    await DELAY();
    const t = DB().teachers.find((x) => x.id === id);
    if (!t) throw { response: { data: { detail: "ไม่พบครู" } } };
    t.is_active = false;
    return ok({ teacher_id: id, is_active: false });
  },

  // DELETE kru/staff/teachers/{id}
  async deleteStaffTeacher(id) {
    await DELAY();
    DB().teachers = DB().teachers.filter((t) => t.id !== id);
    Object.values(DB().assignments).forEach((items) => {
      const i = items.findIndex((a) => a.teacher_id === id);
      if (i >= 0) items.splice(i, 1);
    });
    return ok({ ok: true });
  },

  // ════════════════════ subject catalog ════════════════════

  // GET kru/subjects
  async getSubjects(params = {}) {
    await DELAY();
    let items = DB().subjects.slice();
    if (!params.include_inactive) items = items.filter((s) => s.is_active);
    return ok({ subjects: items });
  },

  // POST kru/subjects
  async createSubject(payload) {
    await DELAY();
    const s = {
      id: DB().newSubjectId(), name: norm(payload.name),
      subject_code: norm(payload.subject_code) || DB().generateSubjectCode(),
      subject_area: norm(payload.subject_area) || null,
      grade_levels: payload.grade_levels ?? [],
      tags: (payload.tags ?? []).filter(Boolean),
      auto_created: false, is_active: true, card_count: 0,
      teachers: (payload.teacher_ids ?? [])
        .map((id) => DB().teachers.find((t) => t.id === id))
        .filter(Boolean)
        .map((t) => ({ id: t.id, teacher_code: t.teacher_code, first_name: t.first_name, last_name: t.last_name })),
    };
    DB().subjects.push(s);
    return ok({ subject: s });
  },

  // PATCH kru/subjects/{id}
  async updateSubject(id, payload) {
    await DELAY();
    const s = DB().subjects.find((x) => x.id === id);
    if (!s) throw { response: { data: { detail: "ไม่พบวิชา" } } };
    if (payload.name !== undefined) s.name = norm(payload.name);
    if (payload.subject_code !== undefined) s.subject_code = payload.subject_code;
    if (payload.subject_area !== undefined) s.subject_area = payload.subject_area;
    if (payload.grade_levels !== undefined) s.grade_levels = payload.grade_levels;
    if (payload.tags !== undefined) s.tags = (payload.tags ?? []).filter(Boolean);
    if (payload.is_active !== undefined) s.is_active = payload.is_active;
    if (payload.teacher_ids !== undefined) {
      s.teachers = payload.teacher_ids
        .map((tid) => DB().teachers.find((t) => t.id === tid))
        .filter(Boolean)
        .map((t) => ({ id: t.id, teacher_code: t.teacher_code, first_name: t.first_name, last_name: t.last_name }));
    }
    return ok({ subject: s });
  },

  // DELETE kru/subjects/{id} — soft delete
  async deleteSubject(id) {
    await DELAY();
    const s = DB().subjects.find((x) => x.id === id);
    if (s) s.is_active = false;
    return ok({ ok: true });
  },

  // POST kru/subjects/bulk — create subjects from import rows (contract v2.7)
  async bulkCreateSubjects(payload) {
    await DELAY();
    const { items = [] } = payload ?? {};
    const created = [], skipped = [], errors = [], warnings = [];
    items.forEach((it, i) => {
      const rowNum = i + 1;
      const name = norm(it.name);
      if (!name) { errors.push({ row: rowNum, message: "ไม่มีชื่อวิชา" }); return; }
      const code = norm(it.subject_code);
      const lvls = (it.grade_levels ?? []).slice().sort((a, b) => a - b);
      const dup = DB().subjects.find((x) =>
        (code && x.subject_code === code) ||
        (x.name === name && JSON.stringify([...(x.grade_levels ?? [])].sort()) === JSON.stringify(lvls)));
      if (dup) { skipped.push({ row: rowNum, name, reason: `มีวิชา "${name}" (${dup.subject_code}) อยู่แล้ว` }); return; }
      const teachers = (it.teacher_names ?? []).map((nm) => {
        const [first = "", last = ""] = nm.split(/\s+/);
        const t = findTeacherByName(first, last);
        if (!t) warnings.push({ row: rowNum, message: `ไม่พบครู "${nm}"` });
        return t;
      }).filter(Boolean).map((t) => ({ id: t.id, teacher_code: t.teacher_code, first_name: t.first_name, last_name: t.last_name }));
      const s = {
        id: DB().newSubjectId(), name,
        subject_code: code || DB().generateSubjectCode(),
        subject_area: it.subject_area ?? null,
        grade_levels: lvls,
        auto_created: true, is_active: true, card_count: 0, teachers,
      };
      DB().subjects.push(s);
      created.push({ row: rowNum, subject: s });
    });
    return ok({ created, skipped, errors, warnings });
  },

  // ════════════════════ room registry (contract v2 — NEW) ═══════════════════

  // GET kru/rooms — RoomListResponse
  async getRooms(params = {}) {
    await DELAY();
    let items = DB().rooms.slice();
    if (!params.include_inactive) items = items.filter((r) => r.is_active);
    if (params.room_type) items = items.filter((r) => r.room_type === params.room_type);
    const q = lower(params.q ?? "");
    if (q) {
      items = items.filter((r) =>
        lower(r.name).includes(q) || lower(r.room_code).includes(q) ||
        lower(r.building).includes(q) ||
        lower(window.KruData.ROOM_TYPE_LABELS[r.room_type]).includes(q) ||
        lower(window.KruData.GRADE_BAND_LABELS[r.band]).includes(q) ||
        (r.tags ?? []).some((t) => lower(t).includes(q)));
    }
    return ok({ items, total: items.length });
  },

  // POST kru/rooms — RoomSaveRequest
  async createRoom(payload) {
    await DELAY();
    const name = norm(payload.name);
    if (!name) throw { response: { data: { detail: "กรุณาระบุชื่อห้อง" } } };
    if (window.KruData.roomByName(name)) {
      throw { response: { data: { detail: `มีห้อง "${name}" อยู่ในทะเบียนแล้ว` } } };
    }
    const r = {
      id: DB().newRoomId(),
      ...window.KruData.roomFromRow({
        name, room_code: payload.room_code, room_type: payload.room_type,
        band: payload.band ?? undefined, grade_level: payload.grade_level ?? undefined,
        building: payload.building, floor: payload.floor, tags: payload.tags,
      }),
      auto_created: false, is_active: true, extra: payload.extra ?? {},
    };
    DB().rooms.push(r);
    return ok({ room: r });
  },

  // PATCH kru/rooms/{id}
  // v2.5: rename tracking — when `name` changes, the old name is pushed into
  // previous_names[] with changed_at + the year/term passed by the caller.
  async updateRoom(id, payload) {
    await DELAY();
    const r = DB().rooms.find((x) => x.id === id);
    if (!r) throw { response: { data: { detail: "ไม่พบห้อง" } } };
    if (payload.name !== undefined && payload.name && lower(payload.name) !== lower(r.name)
        && window.KruData.roomByName(payload.name)) {
      throw { response: { data: { detail: `มีห้อง "${norm(payload.name)}" อยู่ในทะเบียนแล้ว` } } };
    }
    if (payload.name !== undefined && norm(payload.name) && norm(payload.name) !== r.name) {
      r.previous_names = r.previous_names ?? [];
      r.previous_names.push({
        name: r.name, changed_at: new Date().toISOString(),
        academic_year: payload.academic_year ?? null, term: payload.term ?? null,
      });
      r.name = norm(payload.name);
    }
    ["room_code", "room_type", "band", "grade_level", "building", "floor",
     "is_active", "tags", "extra", "previous_names"]
      .forEach((k) => { if (payload[k] !== undefined) r[k] = payload[k]; });
    return ok({ room: r });
  },

  // POST kru/rooms/bulk — bulk import (v2.5 addition — backend must implement).
  // Duplicates are skipped (not rejected) so one bad row doesn't fail the batch.
  async bulkCreateRooms(payload) {
    await DELAY();
    const created = [], skipped = [], errors = [];
    (payload.items ?? []).forEach((it, i) => {
      const rowNum = i + 1;
      const name = norm(it.name);
      if (!name) { errors.push({ row: rowNum, message: "ไม่มีชื่อห้อง" }); return; }
      if (window.KruData.roomByName(name)) {
        skipped.push({ name, reason: `มีห้อง "${name}" อยู่ในทะเบียนแล้ว` });
        return;
      }
      const r = {
        id: DB().newRoomId(),
        ...window.KruData.roomFromRow(it),
        auto_created: false, is_active: true, extra: it.extra ?? {},
      };
      DB().rooms.push(r);
      created.push(r);
    });
    return ok({ created, skipped, errors });
  },

  // DELETE kru/rooms/{id} — soft delete; returns used_count for UI warning
  async deleteRoom(id) {
    await DELAY();
    const r = DB().rooms.find((x) => x.id === id);
    if (!r) throw { response: { data: { detail: "ไม่พบห้อง" } } };
    const used_count = countRoomUsage(id);
    r.is_active = false;
    return ok({ ok: true, used_count });
  },

  // ═════════════ special activities (contract v2 — NEW) ═════════════

  // GET kru/special-activities?academic_year&term
  async getSpecialActivities(params = {}) {
    await DELAY();
    let items = DB().activities.slice();
    if (params.academic_year) items = items.filter((a) => a.academic_year === params.academic_year);
    if (params.term) items = items.filter((a) => a.term === params.term);
    if (!params.include_inactive) items = items.filter((a) => a.is_active);
    const q = lower(params.q ?? "");
    if (q) {
      items = items.filter((a) => lower(a.name).includes(q));
    }
    return ok({ items });
  },

  // POST kru/special-activities (no id) or PATCH kru/special-activities/{id} (with id)
  async saveSpecialActivity(payload) {
    await DELAY();
    const name = norm(payload.name);
    if (!name) throw { response: { data: { detail: "กรุณาระบุชื่อกิจกรรม" } } };
    if (payload.id) {
      const a = DB().activities.find((x) => x.id === payload.id);
      if (!a) throw { response: { data: { detail: "ไม่พบกิจกรรม" } } };
      ["name", "band", "day", "periods", "periods_count", "teacher_ids",
       "fixed_periods", "auto_created", "is_active", "academic_year", "term", "tags"]
        .forEach((k) => { if (payload[k] !== undefined) a[k] = payload[k]; });
      return ok({ activity: a });
    }
    const a = {
      id: DB().newActivityId(), name,
      band: payload.band ?? null, day: payload.day ?? null,
      periods: payload.periods ?? [],
      periods_count: payload.periods_count ?? (payload.periods?.length ?? 0),
      teacher_ids: payload.teacher_ids ?? [],
      tags: (payload.tags ?? []).filter(Boolean),
      fixed_periods: !!payload.fixed_periods,
      auto_created: !!payload.auto_created,
      academic_year: payload.academic_year, term: payload.term, is_active: true,
    };
    DB().activities.push(a);
    return ok({ activity: a });
  },

  // POST kru/special-activities/bulk — activity-file import (ตัวอย่างคาบพิเศษ):
  // creates valid rows as auto_created, skips duplicates, reports errors +
  // unmatched teacher names without aborting the batch (mirrors bulkCreateRooms).
  async bulkCreateActivities(payload) {
    await DELAY();
    const { academic_year, term, items = [] } = payload;
    const created = [], skipped = [], errors = [], warnings = [];
    const termActs = () =>
      DB().activities.filter((a) => a.academic_year === academic_year && a.term === term && a.is_active);
    const sameAct = (it) => termActs().some((a) =>
      lower(a.name) === lower(it.name) && a.band === it.band && a.day === it.day &&
      (a.periods ?? []).join(",") === (it.periods ?? []).join(","));

    items.forEach((it, i) => {
      const rowNum = i + 1;
      const errs = [];
      if (!norm(it.name)) errs.push("ไม่มีชื่อกิจกรรม");
      if (!(it.day >= 1 && it.day <= 7)) errs.push("ไม่มี/ผิดรูปแบบวัน");
      if (!(it.periods ?? []).length) errs.push("ไม่มีคาบ");
      if (errs.length) { errors.push({ row: rowNum, message: errs.join(", "), raw: it }); return; }
      if (sameAct(it)) { skipped.push({ row: rowNum, reason: "ซ้ำกับกิจกรรมเดิมในเทอมนี้", raw: it }); return; }

      const teacher_ids = [], unresolved = [];
      (it.teacher_names ?? []).forEach((nm) => {
        const full = norm(nm);
        const parts = full.split(/\s+/);
        const t = findTeacherByName(parts[0] ?? "", parts.slice(1).join(" ") ?? "")
          ?? DB().teachers.find((x) => lower(x.full_name) === lower(full));
        if (t) { if (!teacher_ids.includes(t.id)) teacher_ids.push(t.id); }
        else unresolved.push(full);
      });
      if (unresolved.length)
        warnings.push({ row: rowNum, message: `ไม่พบครูในทะเบียน: ${unresolved.join(", ")}` });

      const a = {
        id: DB().newActivityId(), name: norm(it.name),
        band: it.band ?? null, day: it.day,
        periods: it.periods, periods_count: it.periods_count ?? it.periods.length,
        teacher_ids,
        fixed_periods: !!it.fixed_periods,
        auto_created: true,
        academic_year, term, is_active: true,
      };
      DB().activities.push(a);
      created.push(a);
    });
    return ok({ created, skipped, errors, warnings });
  },

  // DELETE kru/special-activities/{id} — soft delete
  async deleteSpecialActivity(id) {
    await DELAY();
    const a = DB().activities.find((x) => x.id === id);
    if (a) a.is_active = false;
    return ok({ ok: true });
  },

  // ── teacher duty roster (ตารางครูเวร — contract v6, ingestion only) ───────
  // GET kru/duties — term-scoped; items = active duties of that year/term
  async getDuties(params = {}) {
    await DELAY();
    const termId = params.academic_year && params.term
      ? `${params.academic_year}/${params.term}` : null;
    let items = DB().duties.filter((d) => d.is_active);
    if (termId) items = items.filter((d) => d.term_id === termId);
    const q = lower(params.q ?? "");
    if (q) {
      items = items.filter((d) =>
        lower(d.teacher_name).includes(q) || lower(d.teacher_code).includes(q) ||
        lower(d.location).includes(q));
    }
    return ok({ items, total: items.length });
  },

  // POST kru/duties (no id) or PATCH kru/duties/{id} (with id)
  async saveDuty(payload) {
    await DELAY();
    if (payload.id) {
      const d = DB().duties.find((x) => x.id === payload.id);
      if (!d) throw { response: { data: { detail: "ไม่พบเวร" } } };
      if (payload.location) resolveDutyLocationOrCreate(payload.location, payload.time_slot);
      ["teacher_code", "teacher_name", "location", "time_slot", "duty_date",
       "duty_type", "day", "notes", "is_active"]
        .forEach((k) => { if (payload[k] !== undefined) d[k] = payload[k]; });
      return ok({ duty: d });
    }
    if (!norm(payload.location)) throw { response: { data: { detail: "กรุณาระบุสถานที่" } } };
    if (!norm(payload.teacher_code) && !norm(payload.teacher_name))
      throw { response: { data: { detail: "กรุณาระบุครู" } } };
    resolveDutyLocationOrCreate(payload.location, payload.time_slot);
    const d = {
      id: DB().newDutyId(),
      term_id: payload.term_id
        ?? `${payload.academic_year ?? ""}/${payload.term ?? ""}`,
      teacher_code: norm(payload.teacher_code) || null,
      teacher_name: norm(payload.teacher_name) || null,
      location: norm(payload.location),
      time_slot: norm(payload.time_slot),
      duty_date: norm(payload.duty_date),
      day: payload.day ?? null,
      notes: norm(payload.notes),
      duty_type: payload.duty_type === "holiday" ? "holiday" : "regular",
      is_active: true,
    };
    DB().duties.push(d);
    return ok({ duty: d });
  },

  // POST kru/duties/bulk — Excel/TSV ingestion: creates valid rows, skips
  // duplicates (same teacher + location + slot + day in the term), reports
  // errors + unresolved-teacher warnings without aborting the batch.
  async bulkCreateDuties(payload) {
    await DELAY();
    const { academic_year, term, items = [] } = payload;
    const termId = `${academic_year}/${term}`;
    const created = [], skipped = [], errors = [], warnings = [];
    const termDuties = () =>
      DB().duties.filter((d) => d.term_id === termId && d.is_active);
    const sameDuty = (it) => termDuties().some((d) =>
      lower(d.teacher_code) === lower(it.teacher_code) &&
      lower(d.location) === lower(it.location) &&
      lower(d.time_slot) === lower(it.time_slot) &&
      d.day === it.day);

    items.forEach((it, i) => {
      const rowNum = i + 1;
      const errs = [];
      if (!norm(it.location)) errs.push("ไม่มีสถานที่");
      if (!norm(it.teacher_code) && !norm(it.teacher_name)) errs.push("ไม่มีครู");
      if (errs.length) { errors.push({ row: rowNum, message: errs.join(", "), raw: it }); return; }

      // resolve against the roster — the row must belong to a real teacher
      const t = norm(it.teacher_code)
        ? findTeacherByCode(it.teacher_code)
        : DB().teachers.find((x) => lower(x.full_name) === lower(it.teacher_name));
      if (!t) {
        errors.push({ row: rowNum, message: `ไม่พบครูในระบบ: ${it.teacher_code ?? it.teacher_name}`, raw: it });
        return;
      }
      if (sameDuty({ teacher_code: t.teacher_code, location: it.location, time_slot: it.time_slot, day: it.day })) {
        skipped.push({ row: rowNum, reason: "ซ้ำกับเวรเดิมในเทอมนี้", raw: it });
        return;
      }
      if (norm(it.teacher_name) && lower(t.full_name) !== lower(it.teacher_name)) {
        warnings.push({ row: rowNum,
          message: `ชื่อในชีต "${it.teacher_name}" ตรงกับครู ${t.full_name} — ใช้ชื่อในระบบ` });
      }
      resolveDutyLocationOrCreate(it.location, it.time_slot);
      const d = {
        id: DB().newDutyId(), term_id: termId,
        teacher_code: t.teacher_code, teacher_name: t.full_name,
        location: norm(it.location), time_slot: norm(it.time_slot),
        duty_date: norm(it.duty_date), day: it.day ?? null,
        notes: norm(it.notes), duty_type: it.duty_type === "holiday" ? "holiday" : "regular",
        is_active: true,
      };
      DB().duties.push(d);
      created.push(d);
    });
    return ok({ created, skipped, errors, warnings });
  },

  // DELETE kru/duties/{id} — soft delete
  async deleteDuty(id) {
    await DELAY();
    const d = DB().duties.find((x) => x.id === id);
    if (d) d.is_active = false;
    return ok({ ok: true });
  },

  // ── duty locations master (v6.2 — manage-locations modal + matrix add) ────
  async getDutyLocations(params = {}) {
    await DELAY();
    let items = (DB().duty_locations ?? []).slice();
    if (!params.include_inactive) items = items.filter((l) => l.is_active !== false);
    return ok({ items });
  },

  // POST/PATCH kru/duty-locations — create or update; rename migrates duties
  async saveDutyLocation(payload) {
    await DELAY();
    if (payload.id) {
      const l = (DB().duty_locations ?? []).find((x) => x.id === payload.id);
      if (!l) throw { response: { data: { detail: "ไม่พบจุดเวร" } } };
      const oldName = l.name;
      if (payload.name !== undefined) l.name = norm(payload.name);
      if (payload.default_time_slot !== undefined) l.default_time_slot = norm(payload.default_time_slot);
      if (payload.default_time_slots !== undefined) {
        l.default_time_slots = payload.default_time_slots.filter(Boolean);
        l.default_time_slot = l.default_time_slots[0] ?? "";
      }
      if (oldName && l.name !== oldName) {
        DB().duties.forEach((d) => { if (d.location === oldName) d.location = l.name; });
      }
      return ok({ location: l });
    }
    const name = norm(payload.name);
    if (!name) throw { response: { data: { detail: "กรุณาระบุชื่อจุดเวร" } } };
    const dup = (DB().duty_locations ?? []).find((x) => lower(x.name) === lower(name));
    if (dup) throw { response: { data: { detail: `จุดเวร "${name}" มีอยู่แล้ว` } } };
    const maxOrder = (DB().duty_locations ?? []).reduce((m, x) => Math.max(m, x.order ?? 0), 0);
    const l = {
      id: DB().newDutyLocationId(), name,
      default_time_slot: norm(payload.default_time_slot)
        || (payload.default_time_slots ?? [])[0] || "",
      default_time_slots: (payload.default_time_slots ?? []).filter(Boolean)
        .length ? payload.default_time_slots.filter(Boolean)
        : (norm(payload.default_time_slot) ? [norm(payload.default_time_slot)] : []),
      order: maxOrder + 1,
    };
    DB().duty_locations.push(l);
    return ok({ location: l });
  },

  // DELETE kru/duty-locations/{id} — blocked while duties reference it
  async deleteDutyLocation(id) {
    await DELAY();
    const l = (DB().duty_locations ?? []).find((x) => x.id === id);
    if (!l) throw { response: { data: { detail: "ไม่พบจุดเวร" } } };
    const used = DB().duties.filter((d) => d.is_active && d.location === l.name);
    if (used.length) {
      throw { response: { data: { detail: `ยังมีเวรผูกอยู่ ${used.length} รายการ — ลบเวรก่อน` } } };
    }
    DB().duty_locations.splice(DB().duty_locations.indexOf(l), 1);
    return ok({ ok: true });
  },
};

window.KruApi = KruApi;
})();
