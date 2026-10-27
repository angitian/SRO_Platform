/* ════════════════════════════════════════════════════════════════════════
 * app.js — Kru Studio prototype UI (Studio Workspace shell).
 *
 * IA: top bar (scope + actions) + left sidebar nav with 2 work groups —
 *   📂 ฐานข้อมูลโรงเรียน: rooms / subjects / activities
 *   👥 จัดสรรบุคลากร & ภาระงาน: roster / grid(+lens) / history
 *
 * Mirrors the production components 1:1 where they exist, plus contract-v2
 * additions (room registry, special activities, lab classroom column).
 * All data flows through window.KruApi (same signatures as kruApi).
 * ════════════════════════════════════════════════════════════════════════ */
(function () {
"use strict";

const D = window.KruData;
const api = window.KruApi;
const DB = () => window.MockDB;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
/** v4 a11y — search inputs are re-created by every re-render (innerHTML swap);
 *  restore focus + caret after the render so typing/editing isn't interrupted. */
function restoreSearchFocus(sel) {
  if (state.refocusSel !== sel) return;
  const inp = $(sel);
  if (!inp || typeof inp.focus !== "function") return;
  inp.focus();
  if (typeof inp.setSelectionRange === "function") inp.setSelectionRange(inp.value.length, inp.value.length);
  state.refocusSel = null;
}

// ── studio sections ────────────────────────────────────────────────────────
const SECTIONS = ["home", "rooms", "subjects", "activities", "roster", "grid", "history", "duty"];
const TERM_SCOPED = new Set(["roster", "grid", "history", "activities", "duty"]); // ปี/เทอม มีผลเฉพาะกลุ่มนี้

// ── global state ───────────────────────────────────────────────────────────
const state = {
  school_id: "sch-1",
  year: "2569",
  term: "1",
  section: "home",         // studio section (hash-routed)
  navCollapsed: false,
  revision: null,          // viewed revision_no (null = latest)
  revisionLabel: null,
  error: null,
  refocusSel: null,        // v4 a11y — search input to re-focus after a re-render
  // roster
  roster: [], rosterLoading: false, rosterQ: "",
  selected: new Set(), pendingDeactivate: null, pendingDelete: null,
  // grid
  rows: [], rowErrors: {}, serverWarnings: [], notice: null,
  gridLoading: false, viewMode: "teacher", gridErrorIdx: 0,  // table | teacher | department | band
  gridSearch: "", workloadPopover: false,  // v4 — toolbar search + workload summary popover
  pendingRowDelete: null,                  // v4 — 2-step inline confirm before dropping a grid row
  gridExcelMenuOpen: false,  // "นำเข้า/ส่งออก Excel ▾" dropdown (empty-term CTA only)
  gridManageMenuOpen: false, gridExportOpen: false,  // "＋ จัดการภาระงาน ▾" + export sub
  bootstrap: { staffRows: null, actRows: null, done: null, error: null },
  expandedGroups: {}, filters: { department: "", band: "", classroom: "", teacher: "", subject: "" },
  catalog: [],
  // history
  snapshots: [], historyLoading: false, expandedTermGroups: {},
  // overlays
  modal: null,   // { type, ... }
  drawer: null,  // { teacher, rows }
  // subjects view
  subjects: [], subjectsLoading: false, subjectSearch: "", subjectError: null,
  subjectTeachers: [], editingSubject: null,
  subjectAreaFilter: "", expandedSubjectAreas: {}, subjectAddMenuOpen: false,
  subjectExportOpen: false,
  // v3 — tag lens + tag dropdown
  subjectGroupBy: "area",   // "area" | "tag"
  subjectTagSel: [], subjectTagMenuOpen: false,
  // rooms view (contract v2)
  rooms: [], roomsLoading: false, roomSearch: "", roomTypeFilter: "", roomError: null,
  pendingRoomDelete: null, editingRoom: null,
  // v2.5 — grouping/import/guard state
  expandedRoomBands: {}, roomUsagePopover: null, roomAddMenuOpen: false, roomDeleteWarn: null,
  roomExportOpen: false,
  roomBandFilter: "",   // "" = all | band key | "facilities"
  // v3 — lens view + unified toolbar
  roomGroupBy: "band",    // "band" | "building" | "tag" | "flat"
  roomTagSel: [],         // multi-select special-program tags (OR filter)
  roomTagMenuOpen: false, // tag dropdown open/close
  roomSort: { key: null, dir: 1 }, // flat-table sort: "code" | "name" | "usage"
  // special activities view (contract v2)
  activities: [], activitiesLoading: false, activitySearch: "", activityError: null,
  editingActivity: null, expandedActivityBands: {}, activityAddMenuOpen: false,
  activityExportOpen: false,
  activityBandFilter: "", // "" = all | band key | "_none" (ทุกช่วงชั้น)
  // v3 — tag lens + tag dropdown
  activityGroupBy: "band",  // "band" | "tag"
  activityTagSel: [], activityTagMenuOpen: false,
  // duty roster view (ตารางครูเวร — contract v6)
  duties: [], dutiesLoading: false, dutyError: null, dutyNotice: null,
  dutyViewMode: "matrix",     // "matrix" | "teacher" | "table"
  dutyDayFilter: "",          // "" | "1".."7"
  dutyLocationFilter: "",     // "" | location string
  dutySearch: "",
  dutyTeacherFilter: "all",   // "all" | "none" | "multi"
  expandedDutyTeacher: null,  // teacher key with open detail row
  dutyCellPicker: null,       // { loc, day } | null — matrix cell "＋" dropdown
  dutyCellPickerQ: "",        // filter text inside the cell picker
  dutyMenuOpen: false, pendingDutyDelete: null, editingDuty: null,
  dutyLocQuickOpen: false, dutyLocQuickName: "",
  pendingDutyLocationDelete: null, expandedDutyLocation: null,
};

const App = { render: null };   // filled below; exposed for inline handlers
window.App = App;

// ── tiny DOM helpers ───────────────────────────────────────────────────────
function badge(text, cls = "badge-secondary") { return `<span class="${cls}">${esc(text)}</span>`; }
function statusBadge(t) {
  if (!t.is_active) return badge("ปิดใช้งาน", "badge-destructive");
  const labels = { active: "ปกติ", on_leave: "ลาศึกษาต่อ", seconded: "ช่วยราชการที่อื่น" };
  return t.status && t.status !== "active"
    ? badge(labels[t.status] ?? t.status, "badge-outline")
    : badge("ปกติ", "badge-success");
}
/* v4 — vibrant workload palette: rose(เกิน)/emerald(ปกติ)/slate(ว่าง) */
function workloadBadgeCls(status) {
  return { NORMAL: "badge-normal", OVERLOAD: "badge-overload", UNDERLOAD: "badge-underload" }[status] ?? "badge-secondary";
}
function workloadBadge(status) {
  return badge(D.WORKLOAD_LABELS[status] ?? status, workloadBadgeCls(status));
}
function thaiDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  const months = ["ม.ค.","ก.พ.","มี.ค.","เม.ย.","พ.ค.","มิ.ย.","ก.ค.","ส.ค.","ก.ย.","ต.ค.","พ.ย.","ธ.ค."];
  return `${d.getDate()} ${months[d.getMonth()]} ${d.getFullYear() + 543} ${String(d.getHours()).padStart(2,"0")}:${String(d.getMinutes()).padStart(2,"0")}`;
}
let fieldSeq = 0;
function field(label, inner, span2 = false) {
  // v4 a11y — programmatic label for every form field: reuse an existing id on
  // the first form control, or inject one (previously labels had no `for`/`id`
  // pair, so screen readers could not associate them with the inputs).
  const existing = inner.match(/<(?:input|select|textarea)\b[^>]*?\bid="([^"]+)"/)?.[1];
  const id = existing ?? `f-${++fieldSeq}`;
  const innerWithId = existing
    ? inner
    : inner.replace(/<(input|select|textarea)([^>]*?)(\/?>)/, (m, tag, attrs, close) =>
        `<${tag} id="${id}"${attrs}${close}`);
  return `<div class="${span2 ? "col-span-2" : ""}"><label for="${id}" class="mb-1 block text-xs font-medium">${label}</label>${innerWithId}</div>`;
}

// TagInput — vanilla mirror of components/ui/tag-input.tsx
function tagInputHtml(id, chips, placeholder = "พิมพ์แล้วกด Enter") {
  return `<div class="tag-input" data-taginput="${id}">
    ${chips.map((c, i) => `<span class="tag-chip">${esc(c)}
      <button type="button" aria-label="ลบ ${esc(c)}" onclick="App.tagRemove('${id}',${i})">×</button></span>`).join("")}
    <input data-taginput-input="${id}" placeholder="${esc(placeholder)}"
      onkeydown="App.tagKeydown(event,'${id}')"
      oninput="App.tagSuggest(event,'${id}')" list="tag-sug-${id}">
    <datalist id="tag-sug-${id}"></datalist>
  </div>`;
}
const tagState = {};   // id → { chips: [], suggestions: fn }
App.tagKeydown = function (e, id) {
  if (e.key !== "Enter") return;
  e.preventDefault();
  const v = e.target.value.trim();
  if (!v) return;
  tagState[id].chips.push(v);
  tagState[id].onChange?.(tagState[id].chips);
  renderOverlay();
};
App.tagRemove = function (id, i) {
  tagState[id].chips.splice(i, 1);
  tagState[id].onChange?.(tagState[id].chips);
  renderOverlay();
};
App.tagSuggest = function (e, id) {
  const list = $(`datalist#tag-sug-${id}`);
  if (!list || !tagState[id].suggestions) return;
  const q = e.target.value.trim().toLowerCase();
  list.innerHTML = (tagState[id].suggestions() ?? [])
    .filter((s) => !tagState[id].chips.includes(s) && (!q || s.toLowerCase().includes(q)))
    .slice(0, 12).map((s) => `<option value="${esc(s)}">`).join("");
};
function initTag(id, chips, suggestions, onChange) {
  tagState[id] = { chips: chips.slice(), suggestions, onChange };
}

// ── Combobox — vanilla searchable select (v5 SaaS grid) ────────────────────
// Replaces <datalist> in the compact grid: <datalist> can't group options or
// search code+name reliably. Same bind-after-render pattern as initTag:
// comboHtml() emits markup, initCombo() stores behavior in comboState, and the
// App.combo* handlers drive the popover via direct DOM (no grid re-render
// while typing — keeps input focus, fast on 100+ rows).
const comboState = {}; // id → { items|fn, filtered, hi, open, onSelect, onFree, allowFree, emptyText }

function comboHtml(id, { value = "", placeholder = "", ariaLabel = "", disabled = false, cls = "" } = {}) {
  return `<div class="combo" data-combo="${id}">
    <input class="cell-input ${cls}" data-combo-input="${id}" role="combobox"
      aria-expanded="false" aria-autocomplete="list" aria-label="${esc(ariaLabel)}"
      placeholder="${esc(placeholder)}" value="${esc(value)}" ${disabled ? "disabled" : ""}
      onfocus="App.comboInput(event,'${id}')" oninput="App.comboInput(event,'${id}')"
      onkeydown="App.comboKey(event,'${id}')" onblur="App.comboBlur(event,'${id}')">
    <div class="combo-pop hidden" data-combo-pop="${id}" role="listbox"></div>
  </div>`;
}
// multi-select variant: chips row acts as the input container (ครูร่วมสอน)
function comboMultiHtml(id, { chips = [], placeholder = "", ariaLabel = "", disabled = false } = {}) {
  return `<div class="combo" data-combo="${id}">
    <div class="combo-chips${disabled ? " combo-disabled" : ""}">
      ${chips.map((c, i) => `<span class="tag-chip">${esc(c.label)}
        <button type="button" aria-label="ลบ ${esc(c.label)}" ${disabled ? "disabled" : ""}
          onclick="App.comboChipRemove('${id}',${i})">×</button></span>`).join("")}
      <input data-combo-input="${id}" role="combobox"
        aria-expanded="false" aria-autocomplete="list" aria-label="${esc(ariaLabel)}"
        placeholder="${esc(chips.length ? "" : placeholder)}" ${disabled ? "disabled" : ""}
        onfocus="App.comboInput(event,'${id}')" oninput="App.comboInput(event,'${id}')"
        onkeydown="App.comboKey(event,'${id}')" onblur="App.comboBlur(event,'${id}')">
    </div>
    <div class="combo-pop hidden" data-combo-pop="${id}" role="listbox"></div>
  </div>`;
}
function initCombo(id, cfg) { comboState[id] = cfg; }
function comboPop(id) { return $(`[data-combo-pop="${id}"]`); }
function comboItems(id) {
  const c = comboState[id];
  return (typeof c?.items === "function" ? c.items() : c?.items) ?? [];
}
function comboRenderPop(id, q = "") {
  const c = comboState[id]; if (!c) return;
  const pop = comboPop(id); if (!pop) return;
  const query = q.trim().toLowerCase();
  const filtered = comboItems(id).filter((it) =>
    !query || (it.search ?? it.label).toLowerCase().includes(query));
  c.filtered = filtered;
  c.hi = filtered.length ? 0 : -1;
  let lastGroup = null;
  pop.innerHTML = filtered.length ? filtered.map((it, idx) => {
    const head = it.group && it.group !== lastGroup
      ? `<div class="combo-group">${esc(it.group)}</div>` : "";
    lastGroup = it.group ?? lastGroup;
    return `${head}<div class="combo-item${idx === c.hi ? " combo-hi" : ""}" role="option"
      aria-selected="${idx === c.hi}"
      onmousedown="event.preventDefault();App.comboPick('${id}',${idx})">
      <span class="combo-label">${esc(it.label)}</span>
      ${it.sub ? `<span class="combo-sub">${esc(it.sub)}</span>` : ""}</div>`;
  }).join("")
    : `<div class="combo-empty">${esc(c.emptyText ?? "ไม่พบรายการ — พิมพ์เพื่อเพิ่มใหม่")}</div>`;
  pop.classList.remove("hidden");
  // flip upward when there's no room below inside the scroll container —
  // overflow-x:auto forces overflow-y:auto, so bottom rows would clip.
  const anchor = $(`[data-combo-input="${id}"]`);
  const scroller = anchor?.closest?.(".grid-edit-table");
  if (anchor?.getBoundingClientRect && scroller?.getBoundingClientRect) {
    const below = scroller.getBoundingClientRect().bottom - anchor.getBoundingClientRect().bottom;
    pop.classList.toggle("combo-pop-up", below < 256);
  }
  $(`[data-combo-input="${id}"]`)?.setAttribute?.("aria-expanded", "true");
  c.open = true;
}
function comboRenderHi(id) {
  const c = comboState[id]; if (!c) return;
  const pop = comboPop(id); if (!pop) return;
  [...pop.querySelectorAll(".combo-item")].forEach((el, i) => {
    el.classList.toggle("combo-hi", i === c.hi);
    el.setAttribute("aria-selected", String(i === c.hi));
  });
  pop.querySelector(".combo-hi")?.scrollIntoView?.({ block: "nearest" });
}
function comboClose(id) {
  const c = comboState[id]; if (c) c.open = false;
  comboPop(id)?.classList?.add("hidden");
  $(`[data-combo-input="${id}"]`)?.setAttribute?.("aria-expanded", "false");
}
function comboCloseAll() { Object.keys(comboState).forEach(comboClose); }

App.comboInput = (e, id) => {
  if (!comboState[id]) return;
  // focus → full list (input may hold the committed label, not a query);
  // typing → filter live.
  comboRenderPop(id, e.type === "focus" ? "" : e.target.value ?? "");
};
App.comboKey = (e, id) => {
  const c = comboState[id]; if (!c) return;
  if (e.key === "Escape") { e.preventDefault(); comboClose(id); return; }
  if (!c.open && (e.key === "ArrowDown" || e.key === "Enter")) {
    comboRenderPop(id, e.target.value ?? ""); return;
  }
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    const n = c.filtered?.length ?? 0; if (!n) return;
    c.hi = ((c.hi ?? 0) + (e.key === "ArrowDown" ? 1 : -1) + n) % n;
    comboRenderHi(id);
  } else if (e.key === "Enter" && c.hi >= 0 && c.filtered?.[c.hi]) {
    e.preventDefault();
    App.comboPick(id, c.hi);
  }
};
App.comboPick = (id, idx) => {
  const c = comboState[id]; const it = c?.filtered?.[idx];
  if (c) c.picked = true;   // swallow the next blur — selection already committed
  comboClose(id);
  if (it) c.onSelect?.(it);
};
App.comboBlur = (e, id) => {
  comboClose(id);
  const c = comboState[id];
  if (!e.target.isConnected) return;   // stale blur after a re-render — ignore
  if (c?.allowFree && !c.picked) c.onFree?.(e.target.value ?? "");
};
App.comboChipRemove = (id, i) => {
  const c = comboState[id];
  c?.onChipRemove?.(i);
};

// ══════════════════════════ STUDIO SHELL ══════════════════════════════════
App.go = (s) => { location.hash = `#/${s}`; };

function route() {
  const h = location.hash || "#/";
  const name = h.replace(/^#\//, "").split("/")[0] || "home";
  state.section = SECTIONS.includes(name) ? name : "home";
  $$(".nav-item").forEach((a) => a.classList.toggle("nav-active", a.dataset.nav === state.section));
  SECTIONS.forEach((k) => {
    const el = $(`#view-${k}`);
    if (el) el.classList.toggle("hidden", k !== state.section);
  });
  $("#term-scope-hint").classList.toggle("hidden", !TERM_SCOPED.has(state.section));
  renderTopActions();
  if (state.section === "home") renderHome();
  if (state.section === "rooms") loadRooms();
  if (state.section === "subjects") loadSubjects();
  if (state.section === "activities") loadActivities();
  if (state.section === "roster") loadRoster();
  if (state.section === "grid") loadGrid();
  if (state.section === "history") loadHistory();
  if (state.section === "duty") loadDuties();
  // v4 a11y — move focus to the section heading on navigation (skip-link target)
  if (!state.modal && !state.drawer) {
    const view = $(`#view-${state.section}`);
    const h1 = view?.querySelector?.("h1");
    if (h1) { h1.tabIndex = -1; h1.focus?.({ preventScroll: true }); } // focus() missing in jsdom test env
  }
}
window.addEventListener("hashchange", route);

function renderTopActions() {
  // v2.9 — action dropdowns moved into each section's title row; roster keeps
  // its plain ＋ เพิ่มครู here (no import/export menu for roster yet).
  const A = {
    roster: `<button class="btn-primary h-8 text-xs" onclick="App.openProfile(null)">＋ เพิ่มครู</button>`,
  };
  $("#top-actions").innerHTML = A[state.section] ?? "";
}

/** term label for dropdowns — เทอม 3 = ภาคเรียนฤดูร้อน. */
function termLabel(t) {
  return t === "3" ? "เทอม 3 (ฤดูร้อน)" : `เทอม ${t}`;
}
/** year/term options derived from the terms registry (DB().terms) —
 *  the single source for every year/term dropdown in the app. */
function termScopeYears() {
  return [...new Set(DB().terms.map((t) => t.academic_year))].sort((a, b) => b.localeCompare(a));
}
function termScopeTermsOf(year) {
  return DB().terms.filter((t) => t.academic_year === year)
    .map((t) => t.term).sort((a, b) => a.localeCompare(b));
}

function renderShell() {
  $("#sel-school").innerHTML = DB().schools
    .map((s) => `<option value="${s.id}" ${s.id === state.school_id ? "selected" : ""}>${esc(s.name)}</option>`).join("");
  const years = termScopeYears();
  if (!years.includes(state.year)) state.year = years[0] ?? state.year;
  $("#sel-year").innerHTML = years
    .map((y) => `<option value="${y}" ${y === state.year ? "selected" : ""}>ปี ${y}</option>`).join("");
  const yearTerms = termScopeTermsOf(state.year);
  if (!yearTerms.includes(state.term)) state.term = yearTerms[0] ?? state.term;
  $("#sel-term").innerHTML = yearTerms
    .map((t) => `<option value="${t}" ${t === state.term ? "selected" : ""}>${termLabel(t)}</option>`).join("");
  $("#side-nav").classList.toggle("collapsed", state.navCollapsed);
  $$(".nav-item").forEach((a) => a.classList.toggle("nav-active", a.dataset.nav === state.section));
}

function showStaffError(msg) {
  const el = $("#staff-error");
  if (!msg) { el.classList.add("hidden"); return; }
  el.classList.remove("hidden"); el.classList.add("flex");
  $("#staff-error-text").textContent = msg;
}

// ── home view ──────────────────────────────────────────────────────────────
function renderHome() {
  const cards = [
    { s: "rooms", icon: "🚪", t: "ทะเบียนห้องเรียน", d: "ห้องเรียน · ห้องปฏิบัติการ · ห้องพิเศษ ทั้งโรงเรียน" },
    { s: "subjects", icon: "📖", t: "คลังวิชาเรียน", d: "วิชา × กลุ่มสาระ × ระดับชั้น" },
    { s: "activities", icon: "🎯", t: "กิจกรรมพิเศษ & คาบล็อก", d: "ลูกเสือ / ชุมนุม / โฮมรูม ตรึงคาบ" },
    { s: "roster", icon: "👤", t: "ทะเบียนครู & บทบาท", d: "ครูทั้งโรงเรียน + ห้องประจำชั้น" },
    { s: "grid", icon: "▦", t: "ตารางภาระงานสอน", d: "วาง/อัปโหลด Excel + Lens View" },
    { s: "duty", icon: "📌", t: "ตารางครูเวร", d: "นำเข้าเวรประจำวัน + กระดานรายสัปดาห์" },
    { s: "history", icon: "🕘", t: "ประวัติเวอร์ชัน", d: "snapshot รายเทอม + โคลนเทอม" },
  ];
  $("#view-home").innerHTML = `
    <div class="mx-auto max-w-4xl space-y-5">
      <div>
        <h1 class="text-xl font-semibold">Kru Studio — ฐานข้อมูลโรงเรียน &amp; ภาระงาน</h1>
        <p class="text-sm text-muted-foreground">ข้อมูลตั้งต้นที่ใช้ร่วมกับการจัดตารางสอนและฟังก์ชันอื่น ๆ ของแอป</p>
      </div>
      <p class="nav-group-label">📂 ฐานข้อมูลโรงเรียน</p>
      <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
        ${cards.slice(0, 3).map((c) => `<a class="home-card" href="#/${c.s}">
          <span class="text-2xl" aria-hidden="true">${c.icon}</span>
          <span class="font-medium">${c.t}</span>
          <span class="text-xs text-muted-foreground">${c.d}</span></a>`).join("")}
      </div>
      <p class="nav-group-label">👥 จัดสรรบุคลากร &amp; ภาระงาน <span class="normal-case">(เทอม ${state.term}/${state.year})</span></p>
      <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
        ${cards.slice(3).map((c) => `<a class="home-card" href="#/${c.s}">
          <span class="text-2xl" aria-hidden="true">${c.icon}</span>
          <span class="font-medium">${c.t}</span>
          <span class="text-xs text-muted-foreground">${c.d}</span></a>`).join("")}
      </div>
      ${termSetupCard()}
      ${bootstrapPanel()}
    </div>`;
}

// ── term setup card (v2.10) — prominent entry point to the unified term wizard ──
function termSetupCard() {
  const empty = (DB().assignments[`${state.year}-${state.term}`] ?? []).length === 0;
  return `
    <div class="rounded-lg border border-violet-200 bg-gradient-to-r from-violet-50 via-white to-white p-4">
      <div class="flex items-start gap-3">
        <span class="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-violet-100 text-xl">📅</span>
        <div class="min-w-0">
          <div class="text-sm font-semibold">สร้างภาคเรียนใหม่ / โคลนเทอมเดิม</div>
          <div class="text-xs text-muted-foreground">เตรียมข้อมูลสำหรับภาคเรียนใหม่โดยการโคลนจากเทอมก่อนหน้า หรือสร้างเทอมเปล่าเพื่อนำเข้าข้อมูลชุดใหม่</div>
        </div>
      </div>
      <div class="mt-3 flex flex-wrap items-center gap-2">
        <span class="badge-secondary">ภาคเรียนปัจจุบัน: ปีการศึกษา ${esc(state.year)} / ${esc(termLabel(state.term))}</span>
        ${empty ? `<span class="badge-amber">ยังไม่มีข้อมูลในเทอมนี้</span>` : ""}
        <button class="btn-cta ml-auto" onclick="App.openCreateTerm()">＋ สร้างภาคเรียนใหม่ / โคลนเทอมเดิม ⧉</button>
      </div>
    </div>`;
}

// ── bootstrap panel (นำเข้าข้อมูลเริ่มต้น จาก 2 ไฟล์) ────────────────────────
function bootstrapPanel() {
  const b = state.bootstrap;
  const fileRow = (kind, icon, title, desc, rows) => `
    <div class="flex flex-wrap items-center gap-2 rounded-md border px-3 py-2 text-xs">
      <span class="text-base">${icon}</span>
      <div class="min-w-0"><div class="font-medium">${title}</div>
        <div class="text-muted-foreground">${desc}</div></div>
      ${rows ? `<span class="badge-secondary">✓ ${rows.length} แถว</span>` : ""}
      <label class="btn-outline ml-auto h-7 cursor-pointer px-2 text-xs">${rows ? "เปลี่ยนไฟล์" : "เลือกไฟล์"}
        <input type="file" accept=".xlsx,.xls,.csv,.tsv,.txt" class="hidden" onchange="App.bootstrapFile('${kind}',event)"></label>
    </div>`;
  const ready = b.staffRows?.length || b.actRows?.length;
  return `
    <div id="bootstrap-panel" class="rounded-md border p-4">
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-base">🚀</span>
        <strong class="text-sm">นำเข้าข้อมูลเริ่มต้น (จาก 2 ไฟล์)</strong>
        <span class="text-xs text-muted-foreground">อัปโหลดทั้งสองไฟล์พร้อมกัน — ระบบจะสร้าง ครู/ห้อง/วิชา/ตารางสอน + กิจกรรมพิเศษ อัตโนมัติ</span>
      </div>
      <div class="mt-3 space-y-2">
        ${fileRow("staff", "📄", "ไฟล์ภาระงาน", "ตัวอย่างข้อมูลการเรียน.xlsx — ครู · ห้อง · วิชา · ตารางสอน (บันทึกเต็มรูปแบบ)", b.staffRows)}
        ${fileRow("act", "🎯", "ไฟล์คาบพิเศษ", "ตัวอย่างคาบพิเศษ.xlsx — ลูกเสือ/ชุมนุม/โฮมรูม ตรึงคาบ (✨ auto)", b.actRows)}
      </div>
      ${b.error ? `<div class="notice-err mt-2 text-xs">${esc(b.error)}</div>` : ""}
      ${b.done ? `<div class="notice-ok mt-2 text-xs">✓ ${b.done} —
        ไปที่ <a class="underline" href="#/rooms">ห้องเรียน</a> ·
        <a class="underline" href="#/subjects">คลังวิชา</a> ·
        <a class="underline" href="#/activities">กิจกรรมพิเศษ</a> ·
        <a class="underline" href="#/grid">ตารางภาระงาน</a></div>` : ""}
      <div class="mt-3 flex justify-end">
        <button class="btn-primary" ${!ready || b.working ? "disabled" : ""} onclick="App.bootstrapImport()">
          ${b.working ? "กำลังนำเข้า…" : "🚀 นำเข้าทั้งสองไฟล์"}</button>
      </div>
    </div>`;
}

App.bootstrapFile = async (kind, ev) => {
  const file = ev.target?.files?.[0];
  if (!file) return;
  try {
    const buf = await file.arrayBuffer();
    let rows;
    if (kind === "act") {
      const aoa = file.name.endsWith(".csv") || file.name.endsWith(".tsv") || file.name.endsWith(".txt")
        ? null
        : window.XLSX ? window.XLSX.utils.sheet_to_json(window.XLSX.read(buf, { type: "array" }).Sheets.Sheet1, { header: 1 }) : null;
      rows = aoa ? D.parseActivityAoa(aoa) : D.parseActivityCsv(new TextDecoder("utf-8").decode(buf));
    } else {
      const aoa = file.name.endsWith(".csv") || file.name.endsWith(".tsv") || file.name.endsWith(".txt")
        ? null
        : window.XLSX ? window.XLSX.utils.sheet_to_json(window.XLSX.read(buf, { type: "array" }).Sheets.Sheet1, { header: 1 }) : null;
      rows = aoa ? D.parseSheetAoa(aoa) : D.parseStaffTsv(new TextDecoder("utf-8").decode(buf));
    }
    state.bootstrap[kind === "act" ? "actRows" : "staffRows"] = rows;
    state.bootstrap.error = null; state.bootstrap.done = null;
  } catch (e) { state.bootstrap.error = `อ่านไฟล์ไม่สำเร็จ: ${e?.message ?? e}`; }
  renderHome();
};

App.bootstrapImport = async () => {
  const b = state.bootstrap;
  b.working = true; b.error = null; b.done = null; renderHome();
  try {
    const parts = [];
    if (b.staffRows?.length) {
      const res = await api.saveStaffBatch({
        academic_year: state.year, term: state.term, rows: b.staffRows,
        label: `เทอม ${state.term}-1 (เริ่มต้น)`, note: "นำเข้าข้อมูลเริ่มต้น (2 ไฟล์)",
      });
      const d = res.data;
      parts.push(`ภาระงาน: ${d.saved_teachers} ครู · ${d.saved_assignments} รายการสอน · ${d.created_subjects ?? 0} วิชา` +
        (d.errors?.length ? ` · ⚠ ${d.errors.length} แถวผิดพลาด` : ""));
    }
    if (b.actRows?.length) {
      const res = await api.bulkCreateActivities({
        academic_year: state.year, term: state.term, items: b.actRows });
      const d = res.data;
      parts.push(`กิจกรรม: สร้าง ${d.created.length} · ข้ามซ้ำ ${d.skipped.length}` +
        (d.errors?.length ? ` · ⚠ ${d.errors.length} ผิดพลาด` : ""));
    }
    b.done = parts.join(" · ");
    b.staffRows = null; b.actRows = null;
    loadRoster(); loadSubjects(); loadActivities(); loadRooms(); loadHistory();
  } catch (e) { b.error = e?.response?.data?.detail ?? e?.message ?? "นำเข้าไม่สำเร็จ"; }
  b.working = false; renderHome();
};

// ══════════════════════════ ROSTER SECTION ════════════════════════════════
async function loadRoster() {
  state.rosterLoading = true; renderRoster();
  loadDuties(); // keep the per-teacher duty widget fresh
  try {
    const res = await api.getStaffTeachers({ q: state.rosterQ });
    state.roster = state.school_id === "sch-1" ? res.data.items : []; // sch-2 = empty
    showStaffError(null);
  } catch (e) { showStaffError(e?.response?.data?.detail ?? "โหลดทะเบียนครูไม่สำเร็จ"); }
  state.rosterLoading = false; renderRoster();
}

function renderRoster() {
  const el = $("#view-roster");
  if (el.classList.contains("hidden")) return;
  const selBar = state.selected.size >= 2
    ? `<span class="text-sm">เลือก ${state.selected.size} คน</span>
       <button class="btn-kru-sm" onclick="App.openMerge()">⇄ รวมครูที่ซ้ำ (${state.selected.size})</button>
       <button class="btn-ghost text-muted-foreground" onclick="App.clearSelection()">ล้างที่เลือก</button>`
    : state.selected.size ? `<span class="text-xs text-muted-foreground">เลือก ${state.selected.size} คน — เลือกอีกคนเพื่อรวม</span>` : "";

  let body;
  if (state.rosterLoading) {
    body = `<tr><td colspan="10" class="py-12 text-center text-muted-foreground"><span class="spin"></span> กำลังโหลด...</td></tr>`;
  } else if (state.roster.length === 0) {
    body = `<tr><td colspan="10" class="py-16 text-center text-muted-foreground">
      ยังไม่มีครูในทะเบียน — ไปที่ <button class="underline" onclick="App.go('grid')">ตารางภาระงาน</button>
      เพื่อวางข้อมูล หรือกด <strong>[เพิ่มครู]</strong></td></tr>`;
  } else {
    body = state.roster.map((t) => {
      const sel = state.selected.has(t.id);
      const pd = state.pendingDeactivate === t.id, pl = state.pendingDelete === t.id;
      return `<tr class="${sel ? "bg-primary/5" : ""} border-b text-base">
        <td class="p-2"><input type="checkbox" aria-label="เลือก ${esc(t.full_name)}" ${sel ? "checked" : ""} onchange="App.toggleSelect('${t.id}')"></td>
        <td class="p-2 font-mono text-sm">${esc(t.teacher_code ?? "—")}</td>
        <td class="p-2"><div class="font-medium">${esc(t.full_name)}</div>
          <div class="text-sm text-muted-foreground">${esc(t.email ?? "")}</div>
          ${renderTeacherDutyWidget(t.teacher_code ?? t.full_name, { compact: true })}</td>
        <td class="p-2 text-sm">${esc(t.department ?? "—")}</td>
        <td class="p-2 text-sm">${esc(t.academic_rank ?? "—")}</td>
        <td class="p-2">${(t.academic_roles ?? []).map((r) => badge(r, "badge-outline")).join(" ") || "—"}</td>
        <td class="p-2">${(t.homeroom_classrooms ?? []).map((c) => badge(c, "badge-homeroom")).join(" ") || "—"}</td>
        <td class="p-2 text-sm">${esc(t.program_type ?? "—")}</td>
        <td class="p-2">${statusBadge(t)}</td>
        <td class="p-2 whitespace-nowrap">
          <button class="btn-kru-sm" onclick="App.openDrawer('${t.id}')">ภาระงาน</button>
          <button class="btn-ghost" onclick="App.openProfile('${t.id}')">✎ แก้ไข</button>
          ${t.is_active ? `<button class="btn-ghost ${pd ? "text-destructive font-semibold" : ""}"
            onclick="App.deactivate('${t.id}',event)">
            ${pd ? "⚠ ยืนยันปิด?" : "ปิดใช้งาน"}</button>` : ""}
          <button class="btn-ghost ${pl ? "text-destructive font-semibold" : "text-destructive"}"
            onclick="App.deleteTeacher('${t.id}',event)">
            ${pl ? "⚠ ยืนยันลบถาวร?" : "ลบถาวร"}</button>
        </td></tr>`;
    }).join("");
  }

  el.innerHTML = `
    <div class="flex flex-wrap items-center gap-3">
      <div>
        <h1 class="text-lg font-semibold">ทะเบียนครู &amp; บทบาท</h1>
        <p class="text-xs text-muted-foreground">เทอม ${state.term}/${state.year} · ครูทั้งโรงเรียน</p>
      </div>
      <div class="ml-auto flex items-center gap-2">${selBar}</div>
    </div>
    <div class="flex flex-wrap items-center gap-3">
      <input id="roster-search" class="rounded-md border bg-transparent px-3 py-1.5 text-sm w-64"
        aria-label="ค้นหาครู" placeholder="ค้นหา ชื่อ/รหัส/อีเมล/กลุ่มสาระ" value="${esc(state.rosterQ)}">
      ${badge(`${state.roster.length} คน`, "badge-secondary")}
    </div>
    <div class="overflow-x-auto rounded-md border">
      <table class="w-full min-w-[1100px] text-base">
        <thead><tr class="border-b bg-muted/50 text-left text-sm">
          <th class="p-2 w-8"><input type="checkbox" aria-label="เลือก/ยกเลิกทั้งหมด" ${state.roster.length && state.selected.size === state.roster.length ? "checked" : ""}
            onchange="App.toggleSelectAll(this.checked)"></th>
          <th class="p-2">รหัสครู</th><th class="p-2">ชื่อ-นามสกุล</th><th class="p-2">กลุ่มสาระ</th>
          <th class="p-2">ตำแหน่ง</th><th class="p-2">บทบาทพิเศษ</th><th class="p-2">ห้องประจำชั้น</th>
          <th class="p-2">แผนการเรียน</th><th class="p-2">สถานะ</th><th class="p-2">จัดการ</th></tr></thead>
        <tbody>${body}</tbody></table></div>`;
  const si = $("#roster-search");
  si.addEventListener("input", debounce(() => { state.rosterQ = si.value; state.refocusSel = "#roster-search"; loadRoster(); }, 300));
  if (!state.rosterLoading) restoreSearchFocus("#roster-search"); // async load renders twice (spinner → list); restore only on the final render
}

App.toggleSelect = (id) => {
  state.selected.has(id) ? state.selected.delete(id) : state.selected.add(id);
  renderRoster();
};
App.toggleSelectAll = (checked) => {
  state.selected = checked ? new Set(state.roster.map((t) => t.id)) : new Set();
  renderRoster();
};
App.clearSelection = () => { state.selected.clear(); renderRoster(); };

// 2-step inline confirm — first click arms it (stopPropagation so the
// document listener below doesn't instantly disarm); second click executes.
// Clicking anywhere else clears the armed state.
App.deactivate = async (id, e) => {
  e?.stopPropagation();
  if (state.pendingDeactivate !== id) { state.pendingDeactivate = id; renderRoster(); return; }
  state.pendingDeactivate = null;
  try { await api.deactivateStaffTeacher(id); await loadRoster(); }
  catch (e) { showStaffError(e?.response?.data?.detail ?? "ปิดใช้งานไม่สำเร็จ"); }
};
App.deleteTeacher = async (id, e) => {
  e?.stopPropagation();
  if (state.pendingDelete !== id) { state.pendingDelete = id; renderRoster(); return; }
  state.pendingDelete = null;
  try { await api.deleteStaffTeacher(id); await loadRoster(); }
  catch (e) { showStaffError(e?.response?.data?.detail ?? "ลบไม่สำเร็จ"); }
};
document.addEventListener("click", () => {
  if (state.pendingDeactivate || state.pendingDelete || state.pendingRoomDelete ||
      state.pendingRowDelete || state.roomDeleteWarn || state.roomUsagePopover || state.roomAddMenuOpen ||
      state.roomTagMenuOpen || state.subjectAddMenuOpen || state.activityAddMenuOpen ||
      state.subjectTagMenuOpen || state.activityTagMenuOpen || state.gridExcelMenuOpen ||
      state.gridManageMenuOpen || state.gridExportOpen || state.workloadPopover ||
      state.roomExportOpen || state.subjectExportOpen || state.activityExportOpen ||
      state.dutyMenuOpen || state.pendingDutyDelete != null || state.dutyCellPicker) {
    state.pendingDeactivate = null; state.pendingDelete = null; state.pendingRoomDelete = null;
    state.pendingRowDelete = null;
    state.roomDeleteWarn = null; state.roomUsagePopover = null; state.roomAddMenuOpen = false;
    state.roomTagMenuOpen = false;
    state.subjectTagMenuOpen = false; state.activityTagMenuOpen = false;
    state.subjectAddMenuOpen = false; state.activityAddMenuOpen = false;
    state.gridExcelMenuOpen = false; state.gridManageMenuOpen = false; state.gridExportOpen = false;
    state.workloadPopover = false;
    state.roomExportOpen = false; state.subjectExportOpen = false; state.activityExportOpen = false;
    state.dutyMenuOpen = false; state.pendingDutyDelete = null;
    state.dutyCellPicker = null; state.dutyCellPickerQ = "";
    if (state.section === "roster") renderRoster();
    if (state.section === "rooms") renderRooms();
    if (state.section === "subjects") renderSubjects();
    if (state.section === "activities") renderActivities();
    if (state.section === "grid") renderGrid();
    if (state.section === "duty") renderDutyView();
    renderTopActions();
  }
});

// ══════════════════════════ GRID SECTION ══════════════════════════════════
function emptyRow() {
  return { teacher_code: null, first_name: "", last_name: "", department: null,
    program_type: "regular", homeroom_classroom: null, subject_code: null,
    subject_name: null, classroom_name: null, periods_per_week: 0,
    is_double_period: false, secondary_teacher_code: null,
    secondary_teacher_codes: [],   // v5 contract — multi co-teacher
    email: null, lab_classroom_name: null };
}

/** assignments (TermAssignment[]) → flat StaffGridRow[] — mirrors gridToRows */
function assignmentsToRows(items) {
  const rows = [];
  for (const a of items) {
    const parts = D.splitThaiFullName(a.teacher_name);
    const home = (a.homeroom_assignments ?? []).map((h) => h.classroom_name)[0] ?? null;
    if (!(a.subject_assignments ?? []).length) {
      rows.push({ teacher_code: a.teacher_code, first_name: parts.first_name, last_name: parts.last_name,
        department: a.department, program_type: a.program_type, homeroom_classroom: home,
        subject_code: null, subject_name: null, classroom_name: null, periods_per_week: 0,
        is_double_period: false, secondary_teacher_code: null,
        secondary_teacher_codes: [], email: a.teacher_email,
        lab_classroom_name: null });
      continue;
    }
    for (const s of a.subject_assignments) {
      // v5 — co-teachers: array is canonical (new API field
      // secondary_teacher_names), single name kept as legacy fallback.
      const coNames = s.secondary_teacher_names ?? (s.secondary_teacher_name ? [s.secondary_teacher_name] : []);
      const coCodes = coNames.map(codeOf).filter(Boolean);
      rows.push({ teacher_code: a.teacher_code, first_name: parts.first_name, last_name: parts.last_name,
        department: a.department, program_type: a.program_type, homeroom_classroom: home,
        subject_code: s.subject_code, subject_name: s.subject_name, classroom_name: s.classroom_name,
        periods_per_week: s.periods_per_week, is_double_period: s.is_double_period,
        secondary_teacher_code: coCodes[0] ?? null,
        secondary_teacher_codes: coCodes,
        email: a.teacher_email, lab_classroom_name: s.lab_classroom_name ?? null });
    }
  }
  return rows;
}
function codeOf(name) { // map co-teacher name back to code for the grid
  const t = DB().teachers.find((x) => x.full_name === name);
  return t?.teacher_code ?? null;
}

async function loadGrid() {
  state.gridLoading = true; closeGridMenus(); state.notice = null; renderGrid();
  try {
    const [res, sub] = await Promise.all([
      api.getStaffAssignments({ academic_year: state.year, term: state.term, revision_no: state.revision }),
      api.getSubjects(),
    ]);
    state.catalog = state.school_id === "sch-1" ? sub.data.subjects : [];
    state.rows = state.school_id === "sch-1" ? assignmentsToRows(res.data.items) : [];
    state.rowErrors = {}; state.serverWarnings = [];
    showStaffError(null);
  } catch (e) { showStaffError(e?.response?.data?.detail ?? "โหลดภาระงานไม่สำเร็จ"); }
  state.gridLoading = false; renderGrid();
}

/** band of a classroom name — registry first, name-regex fallback. */
function bandOfClassroom(name) {
  const r = D.roomByName(name);
  return r ? D.bandOfRoom(r) : D.gradeBandFromClassroom(name);
}

function filteredRows() {
  const f = state.filters;
  const q = (state.gridSearch ?? "").trim().toLowerCase();
  return state.rows.filter((r) => {
    if (f.department && r.department !== f.department) return false;
    if (f.band && bandOfClassroom(r.classroom_name ?? r.homeroom_classroom) !== f.band) return false;
    if (f.classroom && r.classroom_name !== f.classroom) return false;
    if (f.teacher && (r.teacher_code ?? `${r.first_name} ${r.last_name}`) !== f.teacher) return false;
    if (f.subject && r.subject_name !== f.subject) return false;
    if (q && ![
        r.teacher_code, r.first_name, r.last_name, r.subject_code, r.subject_name,
        r.classroom_name, r.homeroom_classroom, r.lab_classroom_name,
      ].some((v) => (v ?? "").toLowerCase().includes(q))) return false;
    return true;
  });
}
function uniq(rows, k) { return [...new Set(rows.map((r) => r[k]).filter(Boolean))].sort(); }

/** pre-save identifier conflicts: same code/email on different names */
function identifierConflicts() {
  const byCode = new Map(), byMail = new Map();
  state.rows.forEach((r) => {
    const name = `${r.first_name} ${r.last_name}`.trim();
    if (r.teacher_code) {
      const set = byCode.get(r.teacher_code) ?? new Set();
      set.add(name); byCode.set(r.teacher_code, set);
    }
    if (r.email) {
      const set = byMail.get(r.email) ?? new Set();
      set.add(name); byMail.set(r.email, set);
    }
  });
  const out = [];
  for (const [v, names] of byCode) if (names.size > 1) out.push(`รหัสครู "${v}" ใช้กับ ${names.size} ชื่อ`);
  for (const [v, names] of byMail) if (names.size > 1) out.push(`อีเมล "${v}" ใช้กับ ${names.size} ชื่อ`);
  return out;
}

/** classroom names in the grid not present in the room registry (will auto-create). */
function unknownRooms() {
  const reg = new Set(DB().rooms.filter((r) => r.is_active).map((r) => r.name.trim().toLowerCase()));
  const bad = new Set();
  state.rows.forEach((r) => {
    [r.homeroom_classroom, r.classroom_name, r.lab_classroom_name].forEach((n) => {
      const v = (n ?? "").trim();
      if (v && !reg.has(v.toLowerCase())) bad.add(v);
    });
  });
  return [...bad];
}

// ── Lens views (department / grade-band pivots) ────────────────────────────
function departmentLens(rows) {
  const map = new Map();
  for (const r of rows) {
    const dept = (r.department ?? "").trim() || "อื่นๆ";
    if (!map.has(dept)) map.set(dept, { department: dept, teachers: new Map(), total: 0 });
    const g = map.get(dept);
    const key = D.teacherGroupKey(r);
    if (!g.teachers.has(key)) {
      g.teachers.set(key, { key, name: `${r.first_name} ${r.last_name}`.trim(),
        code: r.teacher_code, total: 0 });
    }
    if (r.subject_code || r.subject_name) {
      g.teachers.get(key).total += r.periods_per_week || 0;
      g.total += r.periods_per_week || 0;
    }
  }
  const order = D.SUBJECT_AREAS_TH;
  return [...map.values()].sort((a, b) => {
    const ia = order.indexOf(a.department), ib = order.indexOf(b.department);
    return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib) || a.department.localeCompare(b.department, "th");
  });
}

function bandLens(rows) {
  const map = new Map();
  const ensure = (b) => map.get(b) ?? map.set(b, {
    band: b, homerooms: new Map(), teachers: new Map(), subjects: new Map(), periods: 0 }).get(b);
  for (const r of rows) {
    const tKey = D.teacherGroupKey(r);
    const tName = `${r.first_name} ${r.last_name}`.trim();
    const hb = r.homeroom_classroom ? bandOfClassroom(r.homeroom_classroom) : null;
    const sb = r.classroom_name ? bandOfClassroom(r.classroom_name) : null;
    for (const b of new Set([hb, sb].filter(Boolean))) {
      const g = ensure(b);
      g.teachers.set(tKey, tName);
      if (hb === b) g.homerooms.set(tKey, { name: tName, room: r.homeroom_classroom });
      if (sb === b && (r.subject_name || r.subject_code)) {
        const k = r.subject_name ?? r.subject_code;
        const cur = g.subjects.get(k) ?? { count: 0, periods: 0 };
        cur.count += 1; cur.periods += r.periods_per_week || 0;
        g.subjects.set(k, cur);
        g.periods += r.periods_per_week || 0;
      }
    }
  }
  return [...D.BAND_ORDER.map((b) => map.get(b)).filter(Boolean),
    ...[...map.values()].filter((g) => !D.BAND_ORDER.includes(g.band))];
}

const VIEW_MODES = [
  ["table", "▦ ตาราง"],
  ["teacher", "👤 รายครู"],
  ["department", "🧪 กลุ่มสาระ"],
  ["band", "🏫 ช่วงชั้น"],
];

function renderGrid() {
  const el = $("#view-grid");
  if (el.classList.contains("hidden")) return;
  if (state.gridLoading) {
    el.innerHTML = `<div class="flex justify-center gap-2 py-20 text-muted-foreground"><span class="spin"></span> กำลังโหลดภาระงาน...</div>`;
    return;
  }
  const rows = filteredRows();
  const conflicts = identifierConflicts();
  const unknown = unknownRooms();
  const totals = D.computeWorkloadTotals(state.rows);
  const over = totals.filter((t) => t.over);
  const f = state.filters;
  const anyFilter = Object.values(f).some(Boolean) || !!(state.gridSearch ?? "").trim();
  const groups = D.groupRowsByTeacher(rows);
  const roomNames = D.roomSuggestions();

  const readOnly = state.revision != null;   // revision view = read-only (ADR-0020)
  const ro = readOnly ? " disabled" : "";
  // middle row stays lean everywhere: workload chips left, save/refresh right.
  // All data-entry actions live in the "＋ จัดการภาระงาน ▾" dropdown (title row).
  const excelMenu = (btnCls = "btn-outline") => `<div class="relative">
      <button class="${btnCls}" onclick="App.toggleGridExcelMenu(event)"${ro}>นำเข้า/ส่งออก Excel ▾</button>
      ${state.gridExcelMenuOpen && !readOnly ? `<div class="absolute right-0 top-9 z-40 w-72 rounded-md border bg-white p-1 shadow-lg">
        <button class="menu-item" onclick="event.stopPropagation();App.downloadTemplate()">⬇ ดาวน์โหลดเทมเพลต Excel</button>
        <button class="menu-item" onclick="event.stopPropagation();App.pickGridUploadFile(event)">⬆ อัปโหลดไฟล์ Excel</button>
      </div>` : ""}
    </div>`;
  // save/refresh buttons now live inside the unified toolbar (see ${toolbar}).
  // title-row action menu — single entry point for every add/import/export action
  const manageMenu = `<div class="relative">
      <button class="btn-primary" onclick="App.toggleGridManageMenu(event)"${ro}>＋ จัดการภาระงาน ▾</button>
      ${state.gridManageMenuOpen ? `<div class="absolute right-0 top-9 z-40 w-72 rounded-md border bg-white p-1 shadow-lg">
        <button class="menu-item" onclick="event.stopPropagation();App.addRow()">＋ เพิ่มแถวใหม่</button>
        <button class="menu-item" onclick="event.stopPropagation();App.pasteClipboard()">📋 วางข้อมูลจาก Clipboard</button>
        <button class="menu-item" onclick="event.stopPropagation();App.pickGridUploadFile(event)">📤 อัปโหลดไฟล์ Excel</button>
        <div class="my-1 border-t"></div>
        <button class="menu-item" onclick="event.stopPropagation();App.downloadTemplate()">📥 ดาวน์โหลดเทมเพลต Excel</button>
        <button class="menu-item" onclick="event.stopPropagation();App.toggleGridExportSub()">💾 ส่งออกไฟล์ Excel ${state.gridExportOpen ? "▾" : "▸"}</button>
        ${state.gridExportOpen ? `
          <button class="menu-item pl-8" onclick="event.stopPropagation();App.exportGrid('all')">ส่งออกทั้งหมด (${state.rows.length} แถว)</button>
          <button class="menu-item pl-8" onclick="event.stopPropagation();App.exportGrid('filtered')">ส่งออกเฉพาะที่แสดง (${rows.length} แถว)</button>` : ""}
      </div>` : ""}
    </div>`;
  // empty terms still need an entry point inside the card views
  const addCta = `<div class="rounded-md border py-12 text-center">
      <p class="text-sm font-medium">ยังไม่มีภาระงานสำหรับเทอมนี้</p>
      <p class="mt-1 text-xs text-muted-foreground">เริ่มต้นด้วยการเพิ่มแถว วางจาก Clipboard หรือนำเข้าไฟล์ Excel</p>
      <div class="mt-3 flex flex-wrap justify-center gap-2">
        <button class="btn-outline" onclick="App.addRow()"${ro}>＋ เพิ่มแถว</button>
        <button class="btn-outline" onclick="App.pasteClipboard()"${ro}>📋 วางจาก Clipboard</button>
        ${excelMenu()}
      </div>
    </div>`;
  const errIdxs = Object.keys(state.rowErrors).map(Number).sort((a, b) => a - b);
  const banner = (cls, html) => `<div class="${cls}" role="${cls.includes("err") || cls.includes("amber") ? "alert" : "status"}">${html}</div>`;
  const banners = [
    state.notice ? banner(state.notice.type === "ok" ? "notice-ok" : "notice-err",
      `${esc(state.notice.text)}
       <button class="ml-auto px-1 opacity-60 hover:opacity-100" onclick="App.dismissNotice()" title="ปิด">✕</button>`) : "",
    errIdxs.length ? banner("notice-err",
      `✖ <strong>พบข้อผิดพลาด ${errIdxs.length} แถว</strong>
       <button id="err-jump-btn" class="btn-outline ml-2 h-6 px-2 text-xs" onclick="App.jumpToGridError()">ข้ามไปยังแถวที่มีข้อผิดพลาด (1/${errIdxs.length})</button>`) : "",
    conflicts.length ? banner("notice-amber",
      `⚠ <strong>พบตัวระบุซ้ำกับคนละชื่อ (${conflicts.length} จุด)</strong> — ${conflicts.slice(0, 8).map(esc).join(" · ")}`) : "",
    unknown.length ? banner("notice-amber",
      `⚠ <strong>ห้องที่ยังไม่มีในทะเบียน (${unknown.length})</strong> — ${unknown.slice(0, 8).map(esc).join(" · ")}
       <br><span class="text-xs">บันทึกแล้วระบบจะสร้างห้องให้อัตโนมัติในทะเบียนห้อง (✨ สร้างจาก import)</span>`) : "",
    state.serverWarnings.length ? banner("notice-amber",
      `⚠ <strong>${state.serverWarnings.length} คำเตือนจากการบันทึก</strong><br>` +
      state.serverWarnings.slice(0, 8).map((w) => `แถว ${w.row}: ${esc(w.message)}`).join("<br>")) : "",
    readOnly ? banner("notice-amber",
      `ℹ กำลังดูเวอร์ชัน: <strong>${esc(state.revisionLabel)}</strong> — <strong>read-only</strong> · ต้องการแก้ไขให้กด [เพิ่ม/ลดครู] ในหน้าประวัติ (บันทึกจะสร้างเวอร์ชันใหม่ ไม่เขียนทับ)`) : "",
  ].join("");

  // v5 — exception-first workload metrics: only actionable anomalies render as
  // buttons (popover → jump straight to that teacher's rows); normal teachers
  // collapse into a passive count so management scans exceptions first.
  const under = totals.filter((t) => D.workloadStatusFor(t.total) === "UNDERLOAD");
  const normalCount = totals.length - over.length - under.length;
  const teacherNameOfKey = (k) => {
    const row = state.rows.find((r) => (r.teacher_code ?? `${r.first_name} ${r.last_name}`.trim()) === k);
    return (row ? `${row.first_name} ${row.last_name}`.trim() : "") || k;
  };
  const wlPopover = (list, title) => `<div class="absolute left-0 top-8 z-40 w-80 rounded-md border border-slate-200 bg-white p-2 shadow-lg" onclick="event.stopPropagation()">
      <p class="mb-1 px-1 text-xs font-semibold">${title} (${list.length} คน)</p>
      ${list.map((t) => `<div class="flex items-center gap-2 rounded px-1 py-0.5 text-xs hover:bg-muted/50">
          <button class="truncate text-left font-medium text-primary hover:underline"
            title="ข้ามไปแก้ไขแถวของครูคนนี้ในกริด" onclick="App.focusTeacher('${esc(t.teacher_key)}')">${esc(teacherNameOfKey(t.teacher_key))}</button>
          <span class="font-mono text-[10px] text-muted-foreground">${esc(t.teacher_key)}</span>
          <span class="ml-auto font-semibold text-rose-700">${t.total}/${t.max} คาบ</span></div>`).join("")}
    </div>`;
  const wlPop = state.workloadPopover === "over" && over.length ? wlPopover(over, "รายชื่อครูที่เกินภาระ")
    : state.workloadPopover === "under" && under.length ? wlPopover(under, "รายชื่อครูที่คาบยังไม่ครบ")
    : "";
  const summaryChips = totals.length ? `<div class="relative flex min-w-0 items-center gap-1.5">
      <span class="text-xs text-muted-foreground">ภาระรวมรายครู:</span>
      <span class="sr-only">สรุปภาระงานทั้งเทอม (ไม่ขึ้นกับตัวกรอง):</span>
      ${over.length ? `<button class="badge-overload cursor-pointer" title="คลิกดูรายชื่อครูที่เกินภาระ (ทั้งเทอม)" onclick="App.toggleWorkloadPopover(event,'over')">⚠️ เกินภาระ ${over.length} คน ▾</button>` : ""}
      ${under.length ? `<button class="badge-underload cursor-pointer" title="คลิกดูรายชื่อครูที่คาบยังไม่ครบ (ทั้งเทอม)" onclick="App.toggleWorkloadPopover(event,'under')">ℹ️ คาบยังไม่ครบ ${under.length} คน ▾</button>` : ""}
      ${normalCount ? `<span class="badge-normal" title="สรุปทั้งเทอม ไม่ขึ้นกับตัวกรอง">✓ ปกติ ${normalCount} คน</span>` : ""}
      ${wlPop}
    </div>` : "";
  // v4 — unified toolbar: row 1 = view seg | workload chips | search+actions;
  // row 2 = the 5-select filter bar — all inside one white container.
  const filterBar = `
    <div class="mt-2 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-2 text-xs">
      <span class="text-muted-foreground">กรอง:</span>
      <select class="rounded border bg-transparent px-2 py-1" aria-label="กรองกลุ่มสาระ" onchange="App.setFilter('department',this.value)">
        <option value="">กลุ่มสาระทั้งหมด</option>
        ${uniq(state.rows, "department").map((v) => `<option ${f.department === v ? "selected" : ""}>${esc(v)}</option>`).join("")}
      </select>
      <select class="rounded border bg-transparent px-2 py-1" aria-label="กรองช่วงชั้น" onchange="App.setFilter('band',this.value)">
        <option value="">ช่วงชั้นทั้งหมด</option>
        ${Object.entries(D.GRADE_BAND_LABELS).map(([k, v]) => `<option value="${k}" ${f.band === k ? "selected" : ""}>${v}</option>`).join("")}
      </select>
      <select class="rounded border bg-transparent px-2 py-1" aria-label="กรองห้อง/ชั้น" onchange="App.setFilter('classroom',this.value)">
        <option value="">ห้อง/ชั้นทั้งหมด</option>
        ${uniq(state.rows, "classroom_name").map((v) => `<option ${f.classroom === v ? "selected" : ""}>${esc(v)}</option>`).join("")}
      </select>
      <select class="rounded border bg-transparent px-2 py-1" aria-label="กรองครู" onchange="App.setFilter('teacher',this.value)">
        <option value="">ครูทั้งหมด</option>
        ${[...new Set(state.rows.map((r) =>
            (r.teacher_code ?? `${r.first_name} ${r.last_name}`).trim()).filter(Boolean))].sort()
          .map((v) => `<option ${f.teacher === v ? "selected" : ""}>${esc(v)}</option>`).join("")}
      </select>
      <select class="rounded border bg-transparent px-2 py-1" aria-label="กรองวิชา" onchange="App.setFilter('subject',this.value)">
        <option value="">วิชาทั้งหมด</option>
        ${uniq(state.rows, "subject_name").map((v) => `<option ${f.subject === v ? "selected" : ""}>${esc(v)}</option>`).join("")}
      </select>
      ${anyFilter ? `<span class="badge-outline">แสดง ${rows.length}/${state.rows.length} แถว</span>
        <button class="btn-ghost" onclick="App.clearFilters()">ล้างตัวกรอง</button>` : ""}
    </div>`;
  const toolbar = `<div class="mb-4 rounded-lg border border-slate-200 bg-white p-2.5">
    <div class="flex items-center justify-between gap-2">
      <div class="flex shrink-0 items-center gap-0.5 rounded-md bg-slate-100 p-0.5" title="เลือกมุมมองการจัดกลุ่ม">
        ${VIEW_MODES.map(([k, l]) => `<button class="seg ${state.viewMode === k ? "seg-active" : ""}" aria-pressed="${state.viewMode === k}" onclick="App.setViewMode('${k}')">${l}</button>`).join("")}
      </div>
      ${summaryChips}
      <div class="ml-auto flex shrink-0 items-center gap-1.5">
        <input id="grid-search" class="h-7 w-44 rounded-md border bg-transparent px-2 text-xs"
          aria-label="ค้นหาครู/วิชา/ห้อง" placeholder="🔍 ค้นหาครู/วิชา/ห้อง..." value="${esc(state.gridSearch)}">
        <button class="btn-primary h-7 px-2 text-xs" onclick="App.saveAll()"${ro}>💾 บันทึกทั้งหมด</button>
        <button class="btn-outline h-7 px-2 text-xs" onclick="App.refreshGrid()">↻ รีเฟรช</button>
      </div>
    </div>
    ${filterBar}
  </div>`;

  // ── v5 compact grid — combo item builders (shared across rows) ──────────
  // Master-data options drive the pickers; combos search code+name together.
  const teacherItems = DB().teachers
    .filter((t) => t.is_active)
    .map((t) => ({
      key: t.id, teacher: t,
      label: `${t.teacher_code ? `${t.teacher_code} · ` : ""}${t.full_name}`,
      sub: [t.department, (t.homeroom_classrooms ?? []).length ? `ประจำชั้น ${t.homeroom_classrooms.join(", ")}` : null]
        .filter(Boolean).join(" · "),
      search: `${t.teacher_code ?? ""} ${t.full_name} ${t.first_name ?? ""} ${t.last_name ?? ""} ${t.email ?? ""}`.toLowerCase(),
    }))
    .sort((a, b) => a.label.localeCompare(b.label, "th"));
  const subjectItems = (state.catalog ?? [])
    .filter((s) => s.is_active !== false)
    .map((s) => {
      const g = (s.grade_levels ?? []).map(D.gradeLevelLabel).join(", ");
      return {
        key: s.id, subject: s,
        label: `${s.subject_code ? `${s.subject_code} · ` : ""}${s.name}${g ? ` (${g})` : ""}`,
        sub: [s.subject_area, g].filter(Boolean).join(" · "),
        search: `${s.subject_code ?? ""} ${s.name} ${s.subject_area ?? ""} ${g}`.toLowerCase(),
      };
    })
    .sort((a, b) => a.label.localeCompare(b.label, "th"));
  const ROOM_GROUP_ORDER = { homeroom: 0, lab: 1, special: 2 };
  const ROOM_GROUP_LABELS = { homeroom: "ห้องเรียนทั่วไป", lab: "ห้องปฏิบัติการ/แล็บ", special: "ห้องพิเศษ" };
  const roomItems = DB().rooms
    .filter((x) => x.is_active)
    .map((x) => ({
      key: x.id, room: x,
      label: x.name,
      sub: [x.room_code, x.building, x.floor ? `ชั้น ${x.floor}` : null].filter(Boolean).join(" · "),
      search: `${x.name} ${x.room_code ?? ""} ${x.building ?? ""} ${(x.previous_names ?? []).map((p) => p.name).join(" ")}`.toLowerCase(),
      group: ROOM_GROUP_LABELS[x.room_type] ?? "ห้องพิเศษ",
      _ord: ROOM_GROUP_ORDER[x.room_type] ?? 2,
    }))
    .sort((a, b) => a._ord - b._ord || a.label.localeCompare(b.label, "th"));
  const teacherNameOfCode = (code) =>
    DB().teachers.find((t) => (t.teacher_code ?? "").toLowerCase() === (code ?? "").toLowerCase())?.full_name ?? code;
  const coCodesOf = (r) =>
    (r.secondary_teacher_codes?.length ? r.secondary_teacher_codes
      : (r.secondary_teacher_code ? [r.secondary_teacher_code] : []));
  const teacherDisplay = (r) => {
    const n = `${r.first_name} ${r.last_name}`.trim();
    return r.teacher_code ? (n ? `${r.teacher_code} · ${n}` : r.teacher_code) : n;
  };
  const subjectDisplay = (r) =>
    r.subject_code ? (r.subject_name ? `${r.subject_code} · ${r.subject_name}` : r.subject_code)
      : (r.subject_name ?? "");
  const gridComboInits = []; // [id, cfg] — bound after innerHTML (initTag pattern)

  const body = state.rows.length === 0
    ? `<tr><td colspan="7" class="py-16 text-center text-muted-foreground">
        ยังไม่มีภาระงานสำหรับเทอมนี้ — วางข้อมูลจาก Excel หรือกด <strong>[เพิ่มแถว]</strong> แล้วคัดลอกวาง</td></tr>`
    : rows.length === 0
      ? `<tr><td colspan="7" class="py-16 text-center text-muted-foreground">
          ไม่มีแถวตรงกับตัวกรอง — ล้างตัวกรองเพื่อดูทั้งหมด</td></tr>`
      : rows.map((r) => {
          const i = state.rows.indexOf(r);
          const err = state.rowErrors[i] ?? [];
          const errCls = err.length ? "cell-error" : "";
          const roomUnknown = r.classroom_name && !roomNames.includes(r.classroom_name.trim());
          gridComboInits.push(
            [`gt-${i}`, { items: () => teacherItems, allowFree: true,
              onSelect: (it) => App.setTeacher(i, it.teacher),
              onFree: (v) => App.setTeacherFree(i, v) }],
            [`gs-${i}`, { items: () => subjectItems, allowFree: true,
              onSelect: (it) => App.setSubjectSmart(i, it.subject),
              onFree: (v) => App.setSubjectFree(i, v) }],
            [`gr-${i}`, { items: () => roomItems, allowFree: true,
              onSelect: (it) => App.setRoom(i, it.room.name),
              onFree: (v) => App.setRoom(i, v) }],
            [`gc-${i}`, { items: () => teacherItems.filter((it) => it.teacher.teacher_code !== r.teacher_code),
              emptyText: "ไม่พบครูในทะเบียน",
              onSelect: (it) => App.addCoTeacher(i, it.teacher.teacher_code),
              onChipRemove: (j) => App.removeCoTeacher(i, j) }],
          );
          return `<tr id="grid-row-${i}" class="border-b ${err.length ? "bg-red-50" : ""}" ${err.length ? `title="${esc(err.join("\n"))}"` : ""}>
            <td class="p-1 align-top">
              ${comboHtml(`gt-${i}`, { value: teacherDisplay(r), placeholder: "รหัสหรือชื่อครู",
                ariaLabel: "ครูผู้สอน", disabled: readOnly, cls: errCls })}
              <div class="mt-0.5 flex flex-wrap gap-x-2 gap-y-0.5">
                ${r.department ? `<span class="combo-meta">${esc(r.department)}</span>` : ""}
                ${r.homeroom_classroom ? `<span class="combo-meta">ประจำชั้น ${esc(r.homeroom_classroom)}</span>` : ""}
                ${r.email ? `<span class="combo-meta">${esc(r.email)}</span>` : ""}
              </div></td>
            <td class="p-1 align-top">
              ${comboHtml(`gs-${i}`, { value: subjectDisplay(r), placeholder: "รหัสหรือชื่อวิชา",
                ariaLabel: "วิชาที่สอน", disabled: readOnly, cls: errCls })}</td>
            <td class="p-1 align-top">
              ${comboHtml(`gr-${i}`, { value: r.classroom_name ?? "", placeholder: "ห้องเรียน / แล็บ / พิเศษ",
                ariaLabel: "ห้องเรียนหรือสถานที่", disabled: readOnly,
                cls: `${roomUnknown ? "border-amber-400 bg-amber-50" : ""} ${errCls}` })}
              ${roomUnknown ? `<div class="combo-meta mt-0.5">ห้องใหม่ — สร้างอัตโนมัติตอนบันทึก</div>` : ""}
              ${r.lab_classroom_name ? `<div class="combo-meta mt-0.5" title="แก้ไขห้องแล็บได้ใน Drawer (ทะเบียนครู → ภาระงาน)">แล็บ: ${esc(r.lab_classroom_name)}</div>` : ""}</td>
            <td class="p-1 align-top"><select class="cell-input ${errCls}" aria-label="แผนการเรียน"
              onchange="App.setCell(${i},'program_type',this.value)"${ro}>
              ${D.PROGRAM_TYPES.map((p) => `<option value="${p}" ${(r.program_type ?? "regular") === p ? "selected" : ""}>${esc(D.PROGRAM_TYPE_LABELS[p] ?? p)}</option>`).join("")}
            </select></td>
            <td class="p-1 w-16 align-top"><input type="number" min="0" max="40" class="cell-input ${errCls}" value="${r.periods_per_week ?? 0}"
              onchange="App.setPeriods(${i},this.value)"${ro}></td>
            <td class="p-1 align-top">
              ${comboMultiHtml(`gc-${i}`, {
                chips: coCodesOf(r).map((c) => ({ code: c, label: teacherNameOfCode(c) })),
                placeholder: "เลือกครูร่วมสอน", ariaLabel: "ครูร่วมสอน", disabled: readOnly })}</td>
            <td class="p-1 whitespace-nowrap align-top">
              ${badge(D.GRADE_BAND_LABELS[bandOfClassroom(r.classroom_name)] ?? "", "badge-outline")}
              <button class="btn-ghost ${state.pendingRowDelete === i ? "text-destructive font-semibold" : ""}"
                onclick="App.deleteRow(${i},event)" title="${state.pendingRowDelete === i ? "คลิกอีกครั้งเพื่อยืนยันการลบ" : "ลบแถว"}"${ro}>
                ${state.pendingRowDelete === i ? "⚠ ยืนยันลบ?" : "🗑"}</button></td></tr>`;
        }).join("");

  const teacherLens = groups.map((g) => {
    const open = state.expandedGroups[g.key];
    const ws = D.workloadStatusFor(g.total_periods);
    return `<div class="rounded-md border">
      <button class="flex w-full items-center gap-2 px-3 py-2 text-left text-base hover:bg-muted/50"
        aria-expanded="${open ? "true" : "false"}"
        onclick="App.toggleGroup('${esc(g.key)}')">
        <span>${open ? "▾" : "▸"}</span>
        <strong>${esc(g.teacher_name)}</strong>
        ${g.teacher_code ? `<span class="font-mono text-sm text-muted-foreground">[${esc(g.teacher_code)}]</span>` : ""}
        ${g.department ? `<span class="text-sm text-muted-foreground">${esc(g.department)}</span>` : ""}
        ${g.homeroom_classrooms.map((h) => badge(`ประจำชั้น ${h}`, "badge-homeroom")).join("")}
        <span class="ml-auto">${badge(`${g.total_periods} คาบ`, "badge-outline")} ${workloadBadge(ws)}</span>
      </button>
      ${open ? `<div class="border-t px-3 py-2 text-sm">
        <table class="w-full"><thead><tr class="text-left text-muted-foreground">
          <th class="py-1">รหัสวิชา</th><th>วิชา</th><th>ห้อง/สถานที่</th><th>คาบ/สัปดาห์</th><th>ครูร่วมสอน</th><th>คาบคู่</th></tr></thead>
        <tbody>${g.subjects.map((s) => `<tr class="border-t">
          <td class="py-1 font-mono">${esc(s.subject_code ?? "—")}</td><td>${esc(s.subject_name ?? "—")}</td>
          <td>${esc(s.classroom_name ?? "—")}${s.lab_classroom_name ? ` <span class="combo-meta">แล็บ: ${esc(s.lab_classroom_name)}</span>` : ""}</td>
          <td>${s.periods_per_week}</td>
          <td>${coCodesOf(s).map((c) => esc(teacherNameOfCode(c))).join(", ") || "—"}</td>
          <td>${s.is_double_period ? "✓" : ""}</td></tr>`).join("")}</tbody></table>
      </div>` : ""}</div>`;
  }).join("");

  // dept lens: subjects listed in a row that has no teacher assigned
  const unstaffed = D.unstaffedSubjectsByDept(rows);

  const deptLens = departmentLens(rows).map((g) => {
    const wsFor = (total) => D.workloadStatusFor(total);
    const over = [...g.teachers.values()].filter((t) => wsFor(t.total) === "OVERLOAD").length;
    const under = [...g.teachers.values()].filter((t) => wsFor(t.total) === "UNDERLOAD").length;
    const un = unstaffed.get(g.department);
    return `<div class="lens-card">
      <div class="lens-head">
        <strong>${esc(g.department)}</strong>
        ${badge(`${g.teachers.size} ครู`, "badge-secondary")}
        ${badge(`${g.total} คาบ`, "badge-outline")}
        ${over ? badge(`${over} เกินภาระ`, workloadBadgeCls("OVERLOAD")) : ""}
        ${un?.size ? `<span class="badge-amber"
          title="ยังไม่มีผู้สอน: ${esc([...un].slice(0, 8).join(", "))}${un.size > 8 ? "…" : ""}">⚠ ${un.size} วิชายังไม่มีผู้สอน</span>` : ""}
        ${under ? badge(`${under} ว่าง`, workloadBadgeCls("UNDERLOAD")) : ""}
        <button class="btn-ghost ml-auto" onclick="App.toggleGroup('dept-${esc(g.department)}')">
          ${state.expandedGroups[`dept-${g.department}`] ? "▾" : "▸"}</button>
      </div>
      ${state.expandedGroups[`dept-${g.department}`] ? `<div class="px-3 py-2 text-sm">
        <table class="w-full"><thead><tr class="text-left text-muted-foreground">
          <th class="py-1">ครู</th><th>รหัส</th><th class="w-40">ภาระ</th><th>คาบ</th><th>สถานะ</th></tr></thead>
        <tbody>${[...g.teachers.values()].map((t) => {
          const ws = wsFor(t.total);
          const pct = Math.min(100, Math.round((t.total / D.DEFAULT_MAX_WEEKLY_PERIODS) * 100));
          return `<tr class="border-t"><td class="py-1">${esc(t.name)}</td>
            <td class="font-mono">${esc(t.code ?? "—")}</td>
            <td><span class="lens-bar inline-block w-24 align-middle"><i style="width:${pct}%;${ws === "OVERLOAD" ? "background:#ef4444" : ""}"></i></span></td>
            <td>${t.total}/${D.DEFAULT_MAX_WEEKLY_PERIODS}</td>
            <td>${workloadBadge(ws)}</td></tr>`; }).join("")}</tbody></table>
      </div>` : ""}</div>`;
  }).join("");

  const bandLensHtml = bandLens(rows).map((g) => {
    const open = state.expandedGroups[`band-${g.band}`];
    return `<div class="lens-card">
      <div class="lens-head">
        <strong>${D.GRADE_BAND_LABELS[g.band] ?? g.band}</strong>
        ${badge(`${g.teachers.size} ครู`, "badge-secondary")}
        ${badge(`${g.subjects.size} วิชา`, "badge-outline")}
        ${badge(`${g.periods} คาบ`, "badge-outline")}
        ${badge(`ครูประจำชั้น ${g.homerooms.size}`, "badge-homeroom")}
        <button class="btn-ghost ml-auto" onclick="App.toggleGroup('band-${g.band}')">${open ? "▾" : "▸"}</button>
      </div>
      ${open ? `<div class="grid grid-cols-1 gap-3 px-3 py-2 text-sm md:grid-cols-2">
        <div><p class="mb-1 font-medium text-muted-foreground">ครูประจำชั้นในสายนี้</p>
          <div class="flex flex-wrap gap-1">${[...g.homerooms.values()].map((h) =>
            badge(`${esc(h.name)} · ${esc(h.room)}`, "badge-homeroom")).join("") || "—"}</div></div>
        <div><p class="mb-1 font-medium text-muted-foreground">วิชาที่ลงสอนในสายนี้</p>
          <table class="w-full"><tbody>${[...g.subjects.entries()].map(([n, s]) =>
            `<tr class="border-t"><td class="py-1">${esc(n)}</td><td class="text-right">${s.count} ห้อง · ${s.periods} คาบ</td></tr>`).join("")}</tbody></table></div>
      </div>` : ""}</div>`;
  }).join("");

  const emptyLens = state.rows.length === 0
    ? addCta
    : rows.length === 0
      ? `<div class="rounded-md border py-16 text-center text-muted-foreground">ไม่มีแถวตรงกับตัวกรอง — ล้างตัวกรองเพื่อดูทั้งหมด</div>`
      : `<div class="rounded-md border py-16 text-center text-muted-foreground">ไม่มีข้อมูล</div>`;
  const lensBody = {
    // v5 — compact 7-column grid: no forced min-width (fits normal screens);
    // datalists replaced by searchable comboboxes bound after render.
    table: `<div class="overflow-x-auto rounded-md border grid-edit-table">
      <table class="w-full text-base">
        <thead><tr class="border-b bg-muted/50 text-left text-sm">
          ${D.STAFF_GRID_HEADERS_COMPACT.map((h) => `<th class="p-2">${h}</th>`).join("")}</tr></thead>
        <tbody>${body}</tbody></table>
    </div>`,
    teacher: `<div class="space-y-2">${teacherLens || emptyLens}</div>`,
    department: `<div class="space-y-2">${deptLens || emptyLens}</div>`,
    band: `<div class="space-y-2">${bandLensHtml || emptyLens}</div>`,
  };

  el.innerHTML = `
    <div class="flex flex-wrap items-center gap-2">
      <div>
        <h1 class="text-lg font-semibold">ตารางภาระงานสอน</h1>
        <p class="text-xs text-muted-foreground">เทอม ${state.term}/${state.year}${state.revision != null ? ` · เวอร์ชัน ${esc(state.revisionLabel)}` : ""}</p>
      </div>
      <div class="ml-auto flex items-center gap-2">
        ${manageMenu}
      </div>
    </div>
    ${banners}${toolbar}
    ${lensBody[state.viewMode]}`;
  const gsi = $("#grid-search");
  if (gsi) gsi.addEventListener("input", debounce((e) => { state.gridSearch = e.target.value; state.refocusSel = "#grid-search"; renderGrid(); }, 250));
  gridComboInits.forEach(([id, cfg]) => initCombo(id, cfg));
  restoreSearchFocus("#grid-search");
}

App.setFilter = (k, v) => { state.filters[k] = v; renderGrid(); };
App.clearFilters = () => {
  state.filters = { department: "", band: "", classroom: "", teacher: "", subject: "" };
  state.gridSearch = ""; renderGrid();
};
App.setGridSearch = (v) => { state.gridSearch = v; renderGrid(); };
App.toggleWorkloadPopover = (e, kind = "over") => {
  e?.stopPropagation();
  state.workloadPopover = state.workloadPopover === kind ? false : kind;
  renderGrid();
};
/** v5 — exception-first metric action: jump from a workload popover name to
 *  that teacher's rows (table view + search filter + scroll to first row). */
App.focusTeacher = (key) => {
  const row = state.rows.find((r) => (r.teacher_code ?? `${r.first_name} ${r.last_name}`.trim()) === key);
  state.gridSearch = row ? `${row.first_name} ${row.last_name}`.trim() : key;
  state.viewMode = "table";
  closeGridMenus();
  renderGrid();
  const first = filteredRows()[0];
  const idx = first ? state.rows.indexOf(first) : -1;
  if (idx >= 0) document.getElementById?.(`grid-row-${idx}`)?.scrollIntoView?.({ behavior: "smooth", block: "center" });
};
App.setViewMode = (m) => { state.viewMode = m; closeGridMenus(); renderGrid(); };
App.dismissNotice = () => { state.notice = null; renderGrid(); };
App.toggleGroup = (k) => { state.expandedGroups[k] = !state.expandedGroups[k]; renderGrid(); };
App.toggleGridExcelMenu = (e) => {
  e?.stopPropagation(); state.gridExcelMenuOpen = !state.gridExcelMenuOpen; renderGrid();
};
App.toggleGridManageMenu = (e) => {
  e?.stopPropagation(); state.gridManageMenuOpen = !state.gridManageMenuOpen; renderGrid();
};
App.toggleGridExportSub = (e) => {
  e?.stopPropagation(); state.gridExportOpen = !state.gridExportOpen; renderGrid();
};
/** open file picker via a detached input — survives the re-render that
 *  closes the dropdown (same pattern as App.pickRoomImportFile). */
App.pickGridUploadFile = (e) => {
  e?.stopPropagation();
  closeGridMenus(); renderGrid();
  const inp = document.createElement("input");
  inp.type = "file"; inp.accept = ".xlsx,.xls,.csv,.tsv,.txt";
  inp.onchange = (ev) => App.uploadFile({ target: { files: ev.target.files, value: "" } });
  inp.click();
};
/** export grid rows → xlsx (or TSV fallback) — same column order as template. */
App.exportGrid = (mode) => {
  closeGridMenus();
  const rows = mode === "filtered" ? filteredRows() : state.rows;
  const aoa = [D.STAFF_GRID_HEADERS, ...rows.map((r) => [
    r.teacher_code ?? "", `${r.first_name ?? ""} ${r.last_name ?? ""}`.trim(),
    r.department ?? "", r.program_type ?? "", r.homeroom_classroom ?? "",
    r.subject_code ?? "", r.subject_name ?? "", r.classroom_name ?? "",
    r.periods_per_week ?? 0,
    // v5 — all co-teacher codes (round-trips through the smart parser)
    (r.secondary_teacher_codes?.length ? r.secondary_teacher_codes
      : [r.secondary_teacher_code].filter(Boolean)).join(", "),
    r.email ?? "", r.lab_classroom_name ?? ""])];
  downloadAoa(aoa, `staff_grid_${state.year}_${state.term}.xlsx`);
  renderGrid();
};
App.setCell = (i, k, v) => { state.rows[i][k] = v || null; delete state.rowErrors[i]; };
App.setName = (i, v) => { const p = D.splitThaiFullName(v); state.rows[i].first_name = p.first_name; state.rows[i].last_name = p.last_name; delete state.rowErrors[i]; };
App.setPeriods = (i, v) => { state.rows[i].periods_per_week = parseInt(v, 10) || 0; delete state.rowErrors[i]; };
App.setSubject = (i, v) => {
  state.rows[i].subject_name = v || null;
  const match = state.catalog.filter((s) => s.name === v);
  if (match.length === 1) state.rows[i].subject_code = match[0].subject_code; // unique name → autofill
  delete state.rowErrors[i];
};

// ── v5 compact grid — smart pickers (auto-fill from master data) ───────────
/** teacher picker lookup — exact teacher_code → exact full_name →
 *  title-stripped name. Returns a roster teacher or null. */
function findTeacherByQuery(q) {
  const n = (q ?? "").trim().toLowerCase(); if (!n) return null;
  const act = DB().teachers.filter((t) => t.is_active);
  return act.find((t) => (t.teacher_code ?? "").toLowerCase() === n)
    ?? act.find((t) => (t.full_name ?? "").toLowerCase() === n)
    ?? act.find((t) => {
      const p = D.splitThaiFullName(t.full_name);
      return `${p.first_name} ${p.last_name}`.trim().toLowerCase() === n;
    }) ?? null;
}
/** subject picker lookup — exact subject_code → unique name in the catalog. */
function findSubjectByQuery(q) {
  const n = (q ?? "").trim().toLowerCase(); if (!n) return null;
  const cat = (state.catalog ?? []).filter((s) => s.is_active !== false);
  const byCode = cat.find((s) => (s.subject_code ?? "").toLowerCase() === n);
  if (byCode) return byCode;
  const hits = cat.filter((s) => (s.name ?? "").toLowerCase() === n);
  return hits.length === 1 ? hits[0] : null;
}
/** roster teacher selected → fill code/name/department/email/homeroom/program
 *  in one shot (master data is authoritative; row fields stay synced). */
App.setTeacher = (i, t) => {
  const r = state.rows[i]; if (!r || !t) return;
  const p = D.splitThaiFullName(t.full_name);
  r.teacher_code = t.teacher_code ?? null;
  r.first_name = p.first_name; r.last_name = p.last_name;
  r.department = t.department ?? r.department;
  r.email = t.email ?? r.email;
  r.homeroom_classroom = (t.homeroom_classrooms ?? [])[0] ?? r.homeroom_classroom;
  r.program_type = t.program_type ?? r.program_type;
  delete state.rowErrors[i];
  renderGrid();
};
/** typed text that isn't a roster match → treat as a new teacher name
 *  (save-time auto-create); a stale code would trip the identifier guard. */
App.setTeacherFree = (i, v) => {
  const t = findTeacherByQuery(v);
  if (t) { App.setTeacher(i, t); return; }
  const r = state.rows[i]; if (!r) return;
  const p = D.splitThaiFullName(v);
  r.first_name = p.first_name; r.last_name = p.last_name;
  r.teacher_code = null;
  delete state.rowErrors[i];
  renderGrid();
};
/** catalog subject selected → bind code+name as one object (no mismatch). */
App.setSubjectSmart = (i, s) => {
  const r = state.rows[i]; if (!r || !s) return;
  r.subject_code = s.subject_code ?? null;
  r.subject_name = s.name;
  delete state.rowErrors[i];
  renderGrid();
};
App.setSubjectFree = (i, v) => {
  const s = findSubjectByQuery(v);
  if (s) { App.setSubjectSmart(i, s); return; }
  const r = state.rows[i]; if (!r) return;
  r.subject_name = (v ?? "").trim() || null;
  r.subject_code = null;
  delete state.rowErrors[i];
  renderGrid();
};
App.setRoom = (i, v) => {
  const r = state.rows[i]; if (!r) return;
  r.classroom_name = (v ?? "").trim() || null;
  delete state.rowErrors[i];
  renderGrid();
};
/** multi co-teacher chips — array is canonical, single code stays in sync. */
App.addCoTeacher = (i, code) => {
  const r = state.rows[i]; if (!r || !code) return;
  if (!Array.isArray(r.secondary_teacher_codes)) r.secondary_teacher_codes = [];
  if (!r.secondary_teacher_codes.includes(code)) r.secondary_teacher_codes.push(code);
  r.secondary_teacher_code = r.secondary_teacher_codes[0] ?? null;
  delete state.rowErrors[i];
  renderGrid();
};
App.removeCoTeacher = (i, j) => {
  const r = state.rows[i]; if (!r) return;
  (r.secondary_teacher_codes ?? []).splice(j, 1);
  r.secondary_teacher_code = (r.secondary_teacher_codes ?? [])[0] ?? null;
  renderGrid();
};
App.addRow = () => { state.rows.push(emptyRow()); closeGridMenus(); renderGrid(); };
// v4 — 2-step inline confirm (same pattern as roster/rooms): first click arms,
// second click deletes; clicking anywhere else disarms via the document listener.
App.deleteRow = (i, e) => {
  e?.stopPropagation();
  if (state.pendingRowDelete !== i) { state.pendingRowDelete = i; renderGrid(); return; }
  state.pendingRowDelete = null;
  state.rows.splice(i, 1);
  const next = {};
  Object.entries(state.rowErrors).forEach(([k, v]) => { const n = +k; if (n < i) next[n] = v; else if (n > i) next[n - 1] = v; });
  state.rowErrors = next;
  renderGrid();
};
App.refreshGrid = () => loadGrid();

/** Cycle-focus the next grid row that has validation errors (banner button). */
App.jumpToGridError = () => {
  const errs = Object.keys(state.rowErrors).map(Number).sort((a, b) => a - b);
  if (!errs.length) return;
  const idx = errs[state.gridErrorIdx % errs.length];
  const pos = (state.gridErrorIdx % errs.length) + 1;
  state.gridErrorIdx = (state.gridErrorIdx + 1) % errs.length;
  const el = document.getElementById?.(`grid-row-${idx}`);
  el?.scrollIntoView?.({ behavior: "smooth", block: "center" });
  el?.classList?.add("row-error-focus");
  setTimeout(() => el?.classList?.remove("row-error-focus"), 1500);
  el?.querySelector?.("input.cell-input")?.focus?.();
  const btn = document.getElementById?.("err-jump-btn");
  if (btn) btn.textContent = `ข้ามไปยังแถวที่มีข้อผิดพลาด (${pos}/${errs.length})`;
};

/** close all grid dropdowns — called by every menu action + load/mode changes. */
function closeGridMenus() {
  state.gridExcelMenuOpen = false; state.gridManageMenuOpen = false; state.gridExportOpen = false;
  state.workloadPopover = false;
  comboCloseAll();
}
/** shared xlsx (or TSV fallback) download — used by all template/export buttons. */
function downloadAoa(aoa, filename) {
  if (window.XLSX) {
    const wb = XLSX.utils.aoa_to_workbook(aoa);
    XLSX.writeFile(wb, filename);
  } else {
    const tsv = aoa.map((r) => r.join("\t")).join("\n");
    const blob = new Blob(["﻿" + tsv], { type: "text/tab-separated-values;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = filename.replace(/\.xlsx$/, ".tsv"); a.click();
    URL.revokeObjectURL(a.href);
  }
}
App.downloadTemplate = () => {
  closeGridMenus(); renderGrid();
  downloadAoa(D.staffTemplateAoa(), "staff_template.xlsx");
};

App.uploadFile = async (e) => {
  const file = e.target.files?.[0];
  e.target.value = "";
  if (!file) return;
  let rows = [];
  try {
    if (/\.(xlsx|xls)$/i.test(file.name) && window.XLSX) {
      const wb = XLSX.read(await file.arrayBuffer(), { type: "array" });
      const ws = wb.Sheets[wb.SheetNames[0]];
      rows = D.parseSheetAoa(XLSX.utils.sheet_to_json(ws, { header: 1 }));
    } else {
      rows = D.parseStaffTsv(await file.text());
    }
  } catch { state.notice = { type: "err", text: "อ่านไฟล์ไม่สำเร็จ" }; renderGrid(); return; }
  if (!rows.length) { state.notice = { type: "err", text: "ไม่พบแถวข้อมูลในไฟล์" }; renderGrid(); return; }
  openPreview(rows);
};

App.pasteClipboard = async () => {
  closeGridMenus();
  let text = "";
  try { text = await navigator.clipboard.readText(); }
  catch { text = prompt("วางข้อมูล TSV ที่นี่ (คัดลอกจาก Excel):") ?? ""; }
  const rows = D.parseStaffTsv(text);
  if (!rows.length) { state.notice = { type: "err", text: "ไม่พบข้อมูลที่วาง — ต้องเป็นแถว TSV จาก Excel" }; renderGrid(); return; }
  openPreview(rows);
};

App.saveAll = async () => {
  state.rowErrors = {}; state.serverWarnings = [];
  const errs = {};
  state.rows.forEach((r, i) => {
    const e = D.validateStaffRow(r, i + 1);
    if (e.length) errs[i] = e;
  });
  if (Object.keys(errs).length) {
    state.rowErrors = errs;
    state.notice = { type: "err", text: `พบ ${Object.keys(errs).length} แถวที่ข้อมูลไม่ครบ — แก้แล้วบันทึกใหม่` };
    renderGrid(); return;
  }
  state.notice = { type: "ok", text: "กำลังบันทึก…" }; renderGrid();
  try {
    const res = await api.saveStaffBatch({ academic_year: state.year, term: state.term, rows: state.rows });
    const d = res.data;
    d.errors?.forEach((e) => { state.rowErrors[e.row - 1] = [e.message]; });
    state.serverWarnings = d.warnings ?? [];
    state.notice = {
      type: d.errors?.length ? "err" : "ok",
      text: `บันทึกแล้ว — ครู ${d.saved_teachers} คน · รายการสอน ${d.saved_assignments}` +
        (d.errors?.length ? ` (พบข้อผิดพลาด ${d.errors.length} แถว)` : ""),
    };
  } catch (e) { state.notice = { type: "err", text: e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ" }; }
  renderGrid();
};

// ══════════════════════════ HISTORY SECTION ═══════════════════════════════
async function loadHistory() {
  state.historyLoading = true; renderHistory();
  try {
    const res = await api.getStaffTerms();
    state.snapshots = state.school_id === "sch-1" ? res.data.items : [];
    showStaffError(null);
  } catch (e) { showStaffError(e?.response?.data?.detail ?? "โหลดประวัติไม่สำเร็จ"); }
  state.historyLoading = false; renderHistory();
}

function renderHistory() {
  const el = $("#view-history");
  if (el.classList.contains("hidden")) return;
  if (state.historyLoading) {
    el.innerHTML = `<div class="flex justify-center gap-2 py-12 text-muted-foreground"><span class="spin"></span> กำลังโหลด...</div>`;
    return;
  }
  const groups = new Map();
  state.snapshots.forEach((s) => {
    const k = `${s.academic_year}-${s.term}`;
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(s);
  });
  groups.forEach((list) => list.sort((a, b) => b.revision_no - a.revision_no));
  const keys = [...groups.keys()].sort((a, b) => b.localeCompare(a));

  el.innerHTML = `
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-lg font-semibold">ประวัติเวอร์ชัน &amp; โคลนเทอม</h1>
        <p class="text-xs text-muted-foreground">ทุกเวอร์ชันของแต่ละเทอม (การแก้ไขแต่ละครั้ง = เวอร์ชันใหม่) พร้อมวันที่และผู้แก้ไข</p>
      </div>
      <div class="flex gap-2">
        <button class="btn-outline" onclick="App.openClone()">⧉ โคลนเทอม</button>
        <button class="btn-primary" onclick="App.openSnapshot()">＋ สร้าง Snapshot ใหม่</button>
        <button class="btn-outline" onclick="loadHistory()">⟳ รีเฟรช</button>
      </div>
    </div>
    ${state.historyNotice ? `<div class="notice-ok" role="status">${esc(state.historyNotice)}</div>` : ""}
    ${keys.length === 0 ? `<div class="rounded-md border py-16 text-center text-sm text-muted-foreground">
        ยังไม่มี snapshot — บันทึกภาระงานเทอมแรกก่อน</div>`
    : keys.map((k) => {
        const list = groups.get(k);
        const [y, t] = k.split("-");
        const open = state.expandedTermGroups[k] !== false; // default open
        return `<div class="rounded-md border">
          <button class="flex w-full items-center gap-2 px-3 py-2 text-base font-medium hover:bg-muted/50"
            aria-expanded="${open ? "true" : "false"}"
            onclick="App.toggleTermGroup('${k}')">
            ${open ? "▾" : "▸"} ปี ${y} · เทอม ${t} ${badge(`${list.length} เวอร์ชัน`, "badge-outline")}
          </button>
          ${open ? `<div class="space-y-1 border-t p-2">
            ${list.map((s, i) => `<div class="flex flex-wrap items-center gap-2 rounded-md px-2 py-1.5 text-base hover:bg-muted/40">
              ${badge(s.label, i === 0 ? "badge-default" : "badge-outline")}
              ${i === 0 ? badge("ล่าสุด", "badge-secondary") : ""}
              <span class="text-sm">${s.teacher_count} คน</span>
              <span class="text-sm text-muted-foreground">${thaiDate(s.created_at)}</span>
              ${s.created_by_name ? `<span class="text-sm text-muted-foreground">โดย ${esc(s.created_by_name)}</span>` : ""}
              ${s.note ? `<span class="text-sm text-muted-foreground">· ${esc(s.note)}</span>` : ""}
              <span class="ml-auto flex gap-1">
                <button class="btn-kru-sm" onclick="App.openRevision('${y}','${t}',${s.revision_no},'${esc(s.label)}')">เปิดดูเวอร์ชันนี้</button>
                <button class="btn-outline h-7 px-2 text-xs" onclick="App.editTerm('${y}','${t}')">เพิ่ม/ลดครู</button>
              </span></div>`).join("")}
          </div>` : ""}</div>`;
      }).join("")}`;
}
App.toggleTermGroup = (k) => { state.expandedTermGroups[k] = state.expandedTermGroups[k] === false; renderHistory(); };
App.openRevision = (y, t, rev, label) => {
  state.year = y; state.term = t; state.revision = rev; state.revisionLabel = label;
  renderShell(); // keep top-bar year/term selects in sync
  App.go("grid"); loadGrid();
};
App.editTerm = (y, t) => {
  state.year = y; state.term = t; state.revision = null; state.revisionLabel = null;
  renderShell();
  App.go("grid"); loadGrid();
};

// ── manual snapshot modal (append-only — snapshots current term state) ─────
App.openSnapshot = () => {
  state.drawer = null;
  const revs = DB().snapshots.filter((s) => s.academic_year === state.year && s.term === state.term);
  const next = (revs.reduce((m, s) => Math.max(m, s.revision_no), 0)) + 1;
  state.modal = { type: "snapshot", year: state.year, term: state.term,
    label: `เทอม ${state.term}-${next}`, note: "", error: null, done: null, working: false };
  renderOverlay();
};

function renderSnapshotModal(m) {
  const md = state.modal;
  const rows = DB().assignments[`${md.year}-${md.term}`] ?? [];
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-md p-5 space-y-4">
      <h2 class="text-lg font-semibold">สร้าง Snapshot ใหม่</h2>
      <p class="text-xs text-muted-foreground">บันทึกสภาพปัจจุบันของตารางสอนเป็นเวอร์ชันใหม่ (append-only — ไม่เขียนทับเวอร์ชันเก่า)</p>
      <div class="grid grid-cols-2 gap-3">
        ${field("ปีการศึกษา", `<select id="sn-year" class="cell-input">
          ${termScopeYears().map((y) => `<option value="${y}" ${md.year === y ? "selected" : ""}>${y}</option>`).join("")}</select>`)}
        ${field("เทอม", `<select id="sn-term" class="cell-input">
          ${(() => { const yt = termScopeTermsOf(md.year);
            if (!yt.includes(md.term)) md.term = yt[0] ?? "1";
            return yt.map((t) => `<option value="${t}" ${md.term === t ? "selected" : ""}>${termLabel(t)}</option>`).join(""); })()}</select>`)}
      </div>
      ${field("ชื่อเวอร์ชัน", `<input id="sn-label" class="cell-input" value="${esc(md.label)}" placeholder="เทอม 1-1 (เริ่มต้น)">`)}
      ${field("หมายเหตุ (ไม่บังคับ)", `<input id="sn-note" class="cell-input" value="${esc(md.note)}" placeholder="เช่น ก่อนปรับตารางม.ต้น">`)}
      <p class="text-xs text-muted-foreground">จะ snapshot ตารางปัจจุบันของเทอม ${md.term}/${md.year} — ${rows.length} ครู</p>
      ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
      ${md.done ? `<div class="notice-ok" role="status">✓ สร้างเวอร์ชัน "${esc(md.done.label)}" แล้ว</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ปิด</button>
        <button class="btn-primary" ${md.working || md.done ? "disabled" : ""} onclick="App.createSnapshot()">
          ${md.working ? "กำลังสร้าง…" : "สร้าง Snapshot"}</button>
      </div></div></div>`;
  $("#sn-year", m).addEventListener("change", (e) => { md.year = e.target.value; renderOverlay(); });
  $("#sn-term", m).addEventListener("change", (e) => { md.term = e.target.value; renderOverlay(); });
  $("#sn-label", m).addEventListener("input", (e) => { md.label = e.target.value; });
  $("#sn-note", m).addEventListener("input", (e) => { md.note = e.target.value; });
}

App.createSnapshot = async () => {
  const md = state.modal;
  md.working = true; renderOverlay();
  try {
    const res = await api.createSnapshot({
      academic_year: md.year, term: md.term, label: md.label, note: md.note || null });
    md.working = false; md.done = res.data.snapshot; renderOverlay();
    state.historyNotice = `สร้างเวอร์ชัน "${md.done.label}" สำหรับเทอม ${md.term}/${md.year} แล้ว`;
    loadHistory();
  } catch (e) { md.working = false; md.error = e?.response?.data?.detail ?? "สร้างไม่สำเร็จ"; renderOverlay(); }
};

// ══════════════════════════ OVERLAYS ══════════════════════════════════════
let overlaySeq = 0;
/** v4 a11y — dialog semantics for every overlay (role/aria-modal/labelledby). */
function finalizeOverlay() {
  const box = $(".overlay-modal") || $(".overlay-drawer");
  if (!box || typeof box.setAttribute !== "function") return; // jsdom/test DOM may be bare objects
  box.setAttribute("role", "dialog");
  box.setAttribute("aria-modal", "true");
  const h = typeof box.querySelector === "function" ? box.querySelector("h2") : null;
  if (h) {
    if (!h.id) h.id = `ov-title-${++overlaySeq}`;
    box.setAttribute("aria-labelledby", h.id);
  }
}
function renderOverlay() {
  const m = $("#modal-root"), d = $("#drawer-root");
  const wasOpen = !!(state.modal || state.drawer);
  m.innerHTML = ""; d.innerHTML = "";
  if (state.drawer) { renderDrawer(d); }
  else if (state.modal) {
    const { type } = state.modal;
    if (type === "profile") renderProfileModal(m);
    else if (type === "clone") renderCloneModal(m);
    else if (type === "create-term") renderCreateTermModal(m);
    else if (type === "merge") renderMergeModal(m);
    else if (type === "preview") renderPreviewModal(m);
    else if (type === "subject") renderSubjectModal(m);
    else if (type === "room") renderRoomModal(m);
    else if (type === "room-import") renderRoomImportModal(m);
    else if (type === "activity") renderActivityModal(m);
    else if (type === "activity-import") renderActivityImportModal(m);
    else if (type === "subject-import") renderSubjectImportModal(m);
    else if (type === "duty-import") renderDutyImportModal(m);
    else if (type === "duty-edit") renderDutyEditModal(m);
    else if (type === "duty-add") renderDutyAddModal(m);
    else if (type === "duty-locations") renderDutyLocationsModal(m);
    else if (type === "snapshot") renderSnapshotModal(m);
  }
  if (state.modal || state.drawer) {
    finalizeOverlay();
    // remember what had focus before the overlay opened, so closing restores it
    if (!wasOpen && !state._lastFocus) state._lastFocus = document.activeElement;
  }
}
App.closeOverlay = () => {
  state.modal = null; state.drawer = null;
  renderOverlay();
  state._lastFocus?.focus?.(); state._lastFocus = null;
};
// v4 a11y — Escape closes the overlay; Tab is trapped inside it (dialog pattern)
document.addEventListener("keydown", (e) => {
  if (!(state.modal || state.drawer)) return;
  if (e.key === "Escape") { e.preventDefault(); App.closeOverlay(); return; }
  if (e.key !== "Tab") return;
  const box = $(".overlay-modal") || $(".overlay-drawer");
  if (!box) return;
  const focusables = [...box.querySelectorAll(
    'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),' +
    'textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')]
    .filter((el) => el.offsetParent !== null);
  if (!focusables.length) return;
  const first = focusables[0], last = focusables[focusables.length - 1];
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
});

// ── TeacherProfileModal (Step 1 — master profile + homeroom) ──────────────
App.openProfile = (id) => {
  const t = id ? state.roster.find((x) => x.id === id) : null;
  state.drawer = null;
  state.modal = { type: "profile", editing: !!t, form: t ? {
    teacher_code: t.teacher_code ?? "", employee_id: t.employee_id ?? "", title: t.title ?? "",
    full_name: t.full_name, email: t.email ?? "", department: t.department ?? "",
    program_type: t.program_type ?? "regular", academic_rank: t.academic_rank ?? "",
    status: t.status ?? "active", academic_roles: t.academic_roles ?? [],
    homeroom_classrooms: t.homeroom_classrooms ?? [],
  } : { teacher_code: "", employee_id: "", title: "", full_name: "", email: "",
        department: "", program_type: "regular", academic_rank: "", status: "active",
        academic_roles: [], homeroom_classrooms: [] },
    error: null, saved: false, saving: false };
  initTag("pm-roles", state.modal.form.academic_roles, () => D.ROLE_SUGGESTIONS,
    (v) => (state.modal.form.academic_roles = v));
  // homeroom chips — suggestions come from the room registry (homeroom type)
  initTag("pm-homeroom", state.modal.form.homeroom_classrooms,
    () => D.roomSuggestions("homeroom"),
    (v) => (state.modal.form.homeroom_classrooms = v));
  renderOverlay();
};

function renderProfileModal(m) {
  const { form, editing, error, saved, saving } = state.modal;
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-lg p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">${editing ? "แก้ไขข้อมูลครู" : "เพิ่มครู"} (เทอม ${state.term}/${state.year})</h2>
        <p class="text-xs text-muted-foreground">ขั้นตอนที่ 1 — ข้อมูลพื้นฐานและห้องประจำชั้น (ภาระงานแก้ที่ลิ้นชัก 'ภาระงาน')</p></div>
      <div class="grid grid-cols-2 gap-3">
        ${field("รหัสครู", `<input name="teacher_code" class="cell-input" value="${esc(form.teacher_code)}" placeholder="K001 (ว่าง = สร้าง T###)">`)}
        ${field("รหัสพนักงาน", `<input name="employee_id" class="cell-input" value="${esc(form.employee_id)}">`)}
        ${field("คำนำหน้า", `<input name="title" class="cell-input" list="title-opt" value="${esc(form.title)}">
          <datalist id="title-opt">${D.TITLE_OPTIONS.map((o) => `<option value="${o}">`).join("")}</datalist>`)}
        ${field("ชื่อ-นามสกุล *", `<input name="full_name" class="cell-input" value="${esc(form.full_name)}" autofocus>`)}
        ${field("อีเมล", `<input name="email" class="cell-input col-span-2" value="${esc(form.email)}">`, true)}
        ${field("กลุ่มสาระ", `<input name="department" class="cell-input" list="area-opt" value="${esc(form.department)}">
          <datalist id="area-opt">${D.SUBJECT_AREAS_TH.map((o) => `<option value="${o}">`).join("")}</datalist>`)}
        ${field("แผนการเรียน", `<select name="program_type" class="cell-input">
          ${D.PROGRAM_TYPES.map((p) => `<option value="${p}" ${form.program_type === p ? "selected" : ""}>${D.PROGRAM_TYPE_LABELS[p] ?? p}</option>`).join("")}</select>`)}
        ${field("ตำแหน่ง/วิทยฐานะ", `<input name="academic_rank" class="cell-input" list="rank-opt" value="${esc(form.academic_rank)}">
          <datalist id="rank-opt">${D.RANK_SUGGESTIONS.map((o) => `<option value="${o}">`).join("")}</datalist>`)}
        ${field("สถานะ", `<select name="status" class="cell-input">
          ${D.STATUS_OPTIONS.map((o) => `<option value="${o.value}" ${form.status === o.value ? "selected" : ""}>${o.label}</option>`).join("")}</select>`)}
      </div>
      ${field("บทบาทพิเศษ", tagInputHtml("pm-roles", form.academic_roles))}
      ${field("ห้องประจำชั้น (เลือกจากทะเบียนห้อง)", tagInputHtml("pm-homeroom", form.homeroom_classrooms, "เช่น ป.4/1"))}
      ${error ? `<div class="notice-err" role="alert">${esc(error)}</div>` : ""}
      ${saved ? `<div class="notice-ok" role="status">✓ บันทึกข้อมูลครูเรียบร้อย</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-outline" ${saving || saved ? "disabled" : ""} onclick="App.saveProfile()">
          ${saving ? "กำลังบันทึก…" : "💾 บันทึกข้อมูล"}</button>
        <button class="btn-primary" ${saving || saved ? "disabled" : ""} onclick="App.saveProfileAndAssign()"
          title="บันทึกแล้วเปิดลิ้นชักจัดภาระงานต่อทันที">
          ${saving ? "กำลังบันทึก…" : "💾 บันทึก &amp; จัดภาระงานสอนต่อ ➔"}</button>
      </div></div></div>`;
  $$("input[name],select[name]", m).forEach((el) =>
    el.addEventListener("change", () => { form[el.name] = el.value; }));
}

/** shared save — returns teacher_id or null (sets modal.error on failure) */
async function doSaveProfile() {
  const { form } = state.modal;
  const full = (form.full_name ?? "").trim();
  if (full.length < 3) { state.modal.error = "กรุณาระบุชื่อ-นามสกุล (อย่างน้อย 3 ตัวอักษร)"; renderOverlay(); return null; }
  if (form.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
    state.modal.error = "รูปแบบอีเมลไม่ถูกต้อง"; renderOverlay(); return null;
  }
  const { first_name, last_name } = D.splitThaiFullName(full);
  state.modal.saving = true; state.modal.error = null; renderOverlay();
  try {
    const res = await api.saveStaffProfile({
      academic_year: state.year, term: state.term,
      teacher: {
        teacher_code: form.teacher_code || null, employee_id: form.employee_id || null,
        title: form.title || null, first_name, last_name,
        email: form.email || null, department: form.department || null,
        program_type: form.program_type, academic_rank: form.academic_rank || null,
        academic_roles: form.academic_roles, status: form.status,
      },
      homeroom_classrooms: form.homeroom_classrooms,
    });
    return res.data.teacher_id;
  } catch (e) {
    state.modal.saving = false;
    state.modal.error = e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ — ลองอีกครั้ง";
    renderOverlay();
    return null;
  }
}

App.saveProfile = async () => {
  const id = await doSaveProfile();
  if (!id) return;
  state.modal.saved = true; renderOverlay();
  setTimeout(() => { App.closeOverlay(); loadRoster(); loadGrid(); }, 500);
};

// Chained two-tier flow: save profile → auto-open the assignment drawer for
// that teacher (no hunting through the roster to find them).
App.saveProfileAndAssign = async () => {
  const id = await doSaveProfile();
  if (!id) return;
  state.modal = null;
  loadRoster(); loadGrid();
  App.openDrawer(id);
};

// ── TeacherAssignmentDrawer (Step 2 — term workload) ──────────────────────
App.openDrawer = async (teacherId) => {
  const t = state.roster.find((x) => x.id === teacherId)
    ?? DB().teachers.find((x) => x.id === teacherId);
  if (!t) return;
  state.modal = null; // drawer and modal never stack
  state.drawer = { teacher: t, rows: [emptyDraft()], error: null, saved: false, saving: false };
  renderOverlay();
  loadDuties(); // refresh the duty widget inside the drawer
  try {
    const res = await api.getStaffAssignments({ academic_year: state.year, term: state.term });
    const a = res.data.items.find((x) => x.teacher_id === teacherId);
    if (a) state.drawer.rows = collapseToDraft(a);
    renderOverlay();
  } catch { /* keep blank row */ }
};
function emptyDraft() {
  return { subject_code: "", subject_name: "", classrooms: [], periods_per_week: 3,
    is_double_period: false, secondary_teacher_code: "", lab_classroom_name: "" };
}
/** saved flat subjects → one draft row per (subject_code,name,periods,dbl,co,lab) */
function collapseToDraft(a) {
  const map = new Map();
  for (const s of a.subject_assignments ?? []) {
    const secCode = s.secondary_teacher_name ? codeOf(s.secondary_teacher_name) : "";
    const k = `${s.subject_code}|${s.subject_name}|${s.periods_per_week}|${s.is_double_period}|${s.secondary_teacher_id ?? ""}|${s.lab_classroom_name ?? ""}`;
    if (!map.has(k)) map.set(k, { subject_code: s.subject_code ?? "", subject_name: s.subject_name ?? "",
      classrooms: [], periods_per_week: s.periods_per_week, is_double_period: s.is_double_period,
      secondary_teacher_code: secCode ?? "", lab_classroom_name: s.lab_classroom_name ?? "" });
    if (s.classroom_name) map.get(k).classrooms.push(s.classroom_name);
  }
  const rows = [...map.values()];
  return rows.length ? rows : [emptyDraft()];
}

/** classroom suggestions for a draft row — homeroom rooms, narrowed by the
 *  selected subject's grade_levels when it has any (per-grade catalog). */
function roomSuggestionsForDraft(r) {
  const subj = state.catalog.find((s) => s.name === r.subject_name?.trim());
  const levels = subj?.grade_levels ?? [];
  let list = DB().rooms.filter((x) => x.is_active && x.room_type === "homeroom");
  if (levels.length) list = list.filter((x) => x.grade_level == null || levels.includes(x.grade_level));
  return list.map((x) => x.name).sort((a, b) => a.localeCompare(b, "th"));
}

function renderDrawer(d) {
  const dr = state.drawer, t = dr.teacher;
  const total = D.computeDraftTotal(dr.rows);
  const ws = D.workloadStatusFor(total);
  d.innerHTML = `<div class="overlay-drawer-backdrop">
    <div class="overlay-drawer p-5 space-y-4">
      <div class="flex items-start justify-between">
        <div>
          <h2 class="text-lg font-semibold">${esc(t.full_name)} <span class="font-mono text-sm text-muted-foreground">[${esc(t.teacher_code ?? "—")}]</span></h2>
          <p class="text-xs text-muted-foreground">${esc(t.department ?? "")} · เทอม ${state.term}/${state.year}
            ${(t.homeroom_classrooms ?? []).map((h) => ` · ประจำชั้น ${esc(h)}`).join("")}</p>
        </div>
        <button class="btn-ghost text-lg" aria-label="ปิด" onclick="App.closeOverlay()">×</button>
      </div>
      <div>${badge(`${total}/20 คาบ/สัปดาห์ — ${D.WORKLOAD_LABELS[ws]}`, workloadBadgeCls(ws))}</div>
      ${renderTeacherDutyWidget(t.teacher_code ?? t.full_name)}
      <div class="space-y-3">
        ${dr.rows.map((r, i) => `
          <div class="rounded-md border p-3 space-y-2">
            <div class="flex gap-2">
              <input class="cell-input w-24" placeholder="รหัสวิชา" value="${esc(r.subject_code)}"
                onchange="App.draftSet(${i},'subject_code',this.value)">
              <input class="cell-input flex-1" placeholder="ชื่อวิชา *" list="drawer-subjects" value="${esc(r.subject_name)}"
                onchange="App.draftSubject(${i},this.value)">
              <input type="number" min="1" class="cell-input w-16" value="${r.periods_per_week}"
                onchange="App.draftSet(${i},'periods_per_week',this.value)">
              <button class="btn-ghost" title="คัดลอกแถว" onclick="App.draftCopy(${i})">⧉</button>
              <button class="btn-ghost" title="ลบแถว" onclick="App.draftDelete(${i})" ${dr.rows.length === 1 ? "disabled" : ""}>🗑</button>
            </div>
            ${tagInputHtml(`dr-rooms-${i}`, r.classrooms, "ห้องเรียน เช่น ป.4/1")}
            <div class="flex items-center gap-2 text-xs">
              <input class="cell-input w-40" placeholder="ห้องปฏิบัติการ (ถ้ามี)" list="drawer-labs"
                value="${esc(r.lab_classroom_name)}"
                onchange="App.draftSet(${i},'lab_classroom_name',this.value)">
              <input class="cell-input w-32" placeholder="รหัสครูร่วม" list="drawer-teachers" value="${esc(r.secondary_teacher_code)}"
                onchange="App.draftSet(${i},'secondary_teacher_code',this.value)">
              <span class="text-muted-foreground">ครูผู้สอนร่วม</span>
              <label class="ml-auto flex items-center gap-1"><input type="checkbox" ${r.is_double_period ? "checked" : ""}
                onchange="App.draftSet(${i},'is_double_period',this.checked)"> คาบคู่</label>
            </div>
          </div>`).join("")}
        <datalist id="drawer-subjects">
          ${state.catalog.map((s) => `<option value="${esc(subjectOptionLabel(s))}">`).join("")}
        </datalist>
        <datalist id="drawer-labs">
          ${D.roomSuggestions("lab").map((n) => `<option value="${esc(n)}">`).join("")}
        </datalist>
        <datalist id="drawer-teachers">
          ${DB().teachers.filter((x) => x.teacher_code && x.id !== t.id)
            .map((x) => `<option value="${esc(x.teacher_code)}">`).join("")}
        </datalist>
        <button class="btn-outline w-full border-dashed" onclick="App.draftAdd()">＋ เพิ่มวิชาที่สอน</button>
      </div>
      ${dr.error ? `<div class="notice-err" role="alert">${esc(dr.error)}</div>` : ""}
      ${dr.saved ? `<div class="notice-ok" role="status">✓ บันทึก ${dr.saved} รายการสอนเรียบร้อย</div>` : ""}
      <div class="mt-auto flex justify-end gap-2 border-t pt-3">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-primary" ${dr.saving ? "disabled" : ""} onclick="App.saveDrawer()">
          ${dr.saving ? "กำลังบันทึก…" : `💾 บันทึกภาระงาน (${total} คาบ)`}</button>
      </div>
    </div></div>`;
  // rebind tag inputs per row — suggestions filtered by the row's subject grades
  dr.rows.forEach((r, i) => initTag(`dr-rooms-${i}`, r.classrooms, () => roomSuggestionsForDraft(r),
    (v) => { r.classrooms = v; }));
  finalizeOverlay(); // drawer re-renders directly (not via renderOverlay) — keep dialog a11y
}
function subjectOptionLabel(s) {
  const g = (s.grade_levels ?? []).map(D.gradeLevelLabel);
  return g.length ? `${s.name} (${g.join(", ")})` : s.name;
}
App.draftSet = (i, k, v) => {
  const r = state.drawer.rows[i];
  if (k === "periods_per_week") r[k] = parseInt(v, 10) || 1;
  else if (k === "is_double_period") r[k] = !!v;
  else r[k] = v;
};
App.draftSubject = (i, v) => {
  const r = state.drawer.rows[i];
  const name = v.replace(/\s*\([^)]*\)\s*$/, "").trim(); // strip "(ป.1)" suffix
  r.subject_name = name;
  const match = state.catalog.filter((s) => subjectOptionLabel(s) === v || s.name === name);
  if (match.length === 1) r.subject_code = match[0].subject_code ?? "";
  renderDrawer($("#drawer-root"));
};
App.draftAdd = () => { state.drawer.rows.push(emptyDraft()); renderDrawer($("#drawer-root")); };
App.draftCopy = (i) => { state.drawer.rows.splice(i + 1, 0, { ...state.drawer.rows[i], classrooms: [...state.drawer.rows[i].classrooms] }); renderDrawer($("#drawer-root")); };
App.draftDelete = (i) => { state.drawer.rows.splice(i, 1); renderDrawer($("#drawer-root")); };

App.saveDrawer = async () => {
  const dr = state.drawer;
  const rows = dr.rows.filter((r) => !D.draftRowIsEmpty(r));
  const incomplete = rows.filter((r) => !D.draftRowIsComplete(r));
  if (incomplete.length) { dr.error = "แถวที่ยังไม่สมบูรณ์ — ต้องมีชื่อวิชาและอย่างน้อย 1 ห้อง"; renderDrawer($("#drawer-root")); return; }
  dr.saving = true; dr.error = null; renderDrawer($("#drawer-root"));
  try {
    const res = await api.saveTeacherAssignments(dr.teacher.id, {
      academic_year: state.year, term: state.term,
      subjects: rows.map((r) => ({
        subject_code: r.subject_code.trim() || null, subject_name: r.subject_name.trim(),
        classrooms: r.classrooms.map((c) => c.trim()).filter(Boolean),
        periods_per_week: r.periods_per_week || 1,
        is_double_period: r.is_double_period,
        secondary_teacher_code: r.secondary_teacher_code.trim() || null,
        lab_classroom_name: r.lab_classroom_name.trim() || null,
      })),
    });
    dr.saving = false; dr.saved = res.data.saved_subjects; renderDrawer($("#drawer-root"));
    setTimeout(() => { App.closeOverlay(); loadGrid(); loadRoster(); }, 600);
  } catch (e) {
    dr.saving = false; dr.error = e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ"; renderDrawer($("#drawer-root"));
  }
};

// ── PastePreviewModal ─────────────────────────────────────────────────────
function openPreview(parsed) {
  // v5 — map pasted/imported columns onto master data before validating, so
  // the preview already shows normalized values (roster teacher profile,
  // catalog subject code+name, co-teacher list).
  D.enrichRowsFromMaster(parsed);
  const invalid = [], accepted = [];
  const existingKeys = new Set(state.rows.map((r) => `${r.teacher_code}|${r.subject_code}`));
  const dups = [];
  parsed.forEach((r) => {
    const errs = D.validateStaffRow(r, 0).map((e) => e.replace(/^แถว \d+: /, ""));
    if (errs.length) { invalid.push({ row: r, errs }); return; }
    if (r.teacher_code && r.subject_code && existingKeys.has(`${r.teacher_code}|${r.subject_code}`)) {
      dups.push(r); return;
    }
    accepted.push(r);
  });
  state.drawer = null;
  state.modal = { type: "preview", parsed, accepted, invalid, dups };
  renderOverlay();
}

function renderPreviewModal(m) {
  const { accepted, invalid, dups } = state.modal;
  const groups = D.groupRowsByTeacher(accepted);
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-2xl p-5 space-y-4">
      <h2 class="text-lg font-semibold">ตรวจสอบข้อมูลก่อนเพิ่ม</h2>
      <div class="grid grid-cols-4 gap-2 text-center text-sm">
        <div class="rounded-md border p-2"><div class="text-xl font-bold text-green-700">${accepted.length}</div>จะเพิ่ม</div>
        <div class="rounded-md border p-2"><div class="text-xl font-bold text-red-600">${invalid.length}</div>ข้อมูลไม่ครบ</div>
        <div class="rounded-md border p-2"><div class="text-xl font-bold text-amber-700">${dups.length}</div>ซ้ำในตาราง</div>
        <div class="rounded-md border p-2"><div class="text-xl font-bold">${state.rows.length}</div>ตารางปัจจุบัน</div>
      </div>
      ${accepted.length === 0 ? `<div class="notice-amber" role="alert">ไม่มีแถวที่เพิ่มได้</div>` : `
      <div class="max-h-64 space-y-1 overflow-y-auto text-xs">
        ${groups.map((g) => `<details class="rounded-md border px-3 py-2">
          <summary class="cursor-pointer font-medium">${esc(g.teacher_name)}
            ${g.teacher_code ? `<span class="font-mono">[${esc(g.teacher_code)}]</span>` : ""} — ${g.subjects.length} แถว</summary>
          <div class="mt-1 space-y-0.5 pl-4 text-muted-foreground">
            ${g.subjects.map((s) => `<div>· ${esc(s.subject_name ?? "—")} ${esc(s.classroom_name ?? "")} ${s.periods_per_week} คาบ${s.lab_classroom_name ? ` · แล็บ ${esc(s.lab_classroom_name)}` : ""}${(s.secondary_teacher_codes ?? []).length ? ` · ร่วม ${esc(s.secondary_teacher_codes.join(", "))}` : ""}</div>`).join("")}
          </div></details>`).join("")}</div>`}
      ${invalid.length ? `<div class="notice-err text-xs">
        ${invalid.slice(0, 4).map((x) => `${esc(x.row.first_name || "?")}: ${esc(x.errs.join(", "))}`).join("<br>")}
        ${invalid.length > 4 ? `<br>…และอีก ${invalid.length - 4} แถว` : ""}</div>` : ""}
      ${dups.length ? `<div class="notice-amber text-xs">ข้าม ${dups.length} แถวที่ซ้ำในตาราง (รหัสครู+รหัสวิชา เหมือนกัน)</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-primary" ${accepted.length === 0 ? "disabled" : ""} onclick="App.confirmPreview()">
          เพิ่ม ${accepted.length} แถว</button>
      </div></div></div>`;
}
App.confirmPreview = () => {
  state.rows = state.rows.concat(state.modal.accepted);
  state.notice = { type: "ok", text: `เพิ่ม ${state.modal.accepted.length} แถวลงตาราง — ตรวจแล้วกด บันทึกทั้งหมด` };
  state.modal = null; renderOverlay(); renderGrid();
};

// ── TermCloneModal ────────────────────────────────────────────────────────
App.openClone = () => {
  state.drawer = null;
  state.modal = { type: "clone", source: "", targetYear: state.year, targetTerm: state.term === "1" ? "2" : "1",
    error: null, done: null, working: false };
  renderOverlay();
};
function renderCloneModal(m) {
  const md = state.modal;
  const terms = DB().snapshots.map((s) => `${s.academic_year}-${s.term}`);
  const uniqTerms = [...new Set(terms)].sort().reverse();
  const [sy, st] = md.source ? md.source.split("-") : ["", ""];
  const same = sy === md.targetYear && st === md.targetTerm;
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-md p-5 space-y-4">
      <h2 class="text-lg font-semibold">โคลนภาระงานข้ามเทอม</h2>
      <p class="text-xs text-muted-foreground">คัดลอกภาระงานครูทั้งหมดจากเทอมที่มีข้อมูลแล้วไปยังเทอมเป้าหมาย</p>
      ${field("เทอมต้นทาง", `<select id="clone-source" class="cell-input">
        <option value="">— เลือกเทอมที่มีข้อมูล —</option>
        ${uniqTerms.map((k) => `<option value="${k}" ${md.source === k ? "selected" : ""}>ปี ${k.split("-")[0]} · เทอม ${k.split("-")[1]}</option>`).join("")}
      </select>`)}
      <div class="grid grid-cols-2 gap-3">
        ${field("ปีปลายทาง", `<select id="clone-year" class="cell-input">
          ${termScopeYears().map((y) => `<option value="${y}" ${md.targetYear === y ? "selected" : ""}>${y}</option>`).join("")}</select>`)}
        ${field("เทอมปลายทาง", `<select id="clone-term" class="cell-input">
          ${(() => { const yt = termScopeTermsOf(md.targetYear);
            if (!yt.includes(md.targetTerm)) md.targetTerm = yt[0] ?? "1";
            return yt.map((t) => `<option value="${t}" ${md.targetTerm === t ? "selected" : ""}>${termLabel(t)}</option>`).join(""); })()}</select>`)}
      </div>
      ${md.source ? `<div class="${same ? "notice-err" : "notice-ok"} text-xs">
        ${same ? "⚠ ปลายทางซ้ำกับต้นทาง — เลือกเทอมอื่น" : `จะโคลนจาก ปี ${sy} เทอม ${st} → ปี ${md.targetYear} เทอม ${md.targetTerm}`}</div>` : ""}
      ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
      ${md.done ? `<div class="notice-ok" role="status">✓ คัดลอกสำเร็จ — ${md.done.cloned_teachers} ครู · ${md.done.cloned_assignments} รายการสอน</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ปิด</button>
        <button class="btn-primary" ${!md.source || same || md.working || md.done ? "disabled" : ""} onclick="App.confirmClone()">
          ${md.working ? "กำลังโคลน…" : "ยืนยันการโคลน"}</button>
      </div></div></div>`;
  $("#clone-source", m).addEventListener("change", (e) => { md.source = e.target.value; renderOverlay(); });
  $("#clone-year", m).addEventListener("change", (e) => { md.targetYear = e.target.value; renderOverlay(); });
  $("#clone-term", m).addEventListener("change", (e) => { md.targetTerm = e.target.value; renderOverlay(); });
}
App.confirmClone = async () => {
  const md = state.modal;
  const [sy, st] = md.source.split("-");
  md.working = true; renderOverlay();
  try {
    const res = await api.cloneStaffTerm({
      source_year: sy, source_term: st, target_year: md.targetYear, target_term: md.targetTerm });
    md.working = false; md.done = res.data; renderOverlay();
  } catch (e) { md.working = false; md.error = e?.response?.data?.detail ?? "โคลนไม่สำเร็จ"; renderOverlay(); }
};

// ── CreateTermModal (v2.8 — new term + clone/clean initialization) ─────────
App.openCreateTerm = () => {
  state.drawer = null;
  // auto-suggest the first unused term of next year; bump year if it's full
  let guessYear = String((Number(state.year) || 2569) + 1);
  const termFree = (y, t) => !DB().terms.some((x) => x.academic_year === y && x.term === t);
  if (["1", "2", "3"].every((t) => !termFree(guessYear, t))) {
    guessYear = String(Number(guessYear) + 1);
  }
  const guessTerm = ["1", "2", "3"].find((t) => termFree(guessYear, t)) ?? "1";
  state.modal = { type: "create-term", form: {
    academic_year: guessYear, term: guessTerm,
    strategy: "clone",
    source: "",   // "year-term" key of the clone source
    clone_options: { staff_roles: true, homeroom: true, teaching_load: true, special_activities: true },
  }, error: null, working: false, done: null };
  renderOverlay();
};

function renderCreateTermModal(m) {
  const md = state.modal;
  const f = md.form;
  const TERMS = [["1", "ภาคเรียนที่ 1"], ["2", "ภาคเรียนที่ 2"], ["3", "ภาคเรียนฤดูร้อน"]];
  const CLONE_OPTS = [
    ["staff_roles", "ครูและบทบาท (Staff & Roles)"],
    ["homeroom", "ห้องเรียนและครูประจำชั้น (Homeroom Assignments)"],
    ["teaching_load", "โครงสร้างภาระงานสอน (Teaching Load)"],
    ["special_activities", "กิจกรรมพิเศษ (Special Activities)"],
  ];
  const dup = DB().terms.some((t) => t.academic_year === f.academic_year && t.term === f.term);
  const sources = DB().terms
    .filter((t) => !(t.academic_year === f.academic_year && t.term === f.term))
    .slice().sort((a, b) => `${b.academic_year}-${b.term}`.localeCompare(`${a.academic_year}-${a.term}`));
  const hasData = (t) => (DB().assignments[`${t.academic_year}-${t.term}`] ?? []).length > 0;
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-md p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">สร้างภาคเรียนใหม่ / โคลนเทอมเดิม</h2>
        <p class="text-xs text-muted-foreground">สร้างเทอมใหม่แล้วสลับ scope ไปทำงานต่อทันที — เลือกโคลนข้อมูลเทอมเดิม หรือเริ่มจากว่าง</p></div>
      <div class="grid grid-cols-2 gap-3">
        ${field("ปีการศึกษา *", `<input id="ct-year" class="cell-input" inputmode="numeric" maxlength="4"
            value="${esc(f.academic_year)}" placeholder="เช่น 2570">
          <p class="mt-1 text-[10px] text-muted-foreground">แนะนำอัตโนมัติจาก scope ปัจจุบัน — แก้ไขได้</p>`)}
        ${field("ภาคเรียน *", `<div class="space-y-1 pt-1">
          ${TERMS.map(([v, label]) => `<label class="flex items-center gap-2 text-xs">
            <input type="radio" name="ct-term" value="${v}" ${f.term === v ? "checked" : ""}> ${label}</label>`).join("")}
        </div>`)}
      </div>
      <div class="space-y-2">
        <p class="text-xs font-medium">กลยุทธ์การตั้งต้นข้อมูล</p>
        <label class="flex items-start gap-2 rounded-md border px-3 py-2 text-sm ${f.strategy === "clone" ? "border-primary bg-primary/5" : ""}">
          <input type="radio" name="ct-strategy" value="clone" ${f.strategy === "clone" ? "checked" : ""} class="mt-0.5">
          <span><span class="font-medium">โคลนข้อมูลจากภาคเรียนเดิม</span> <span class="text-[10px] text-muted-foreground">(แนะนำ)</span>
            <br><span class="text-xs text-muted-foreground">คัดลอกข้อมูลเทอมเดิมมาเป็นจุดเริ่มต้น — เลือกได้ว่าจะนำอะไรมาบ้าง</span></span>
        </label>
        ${f.strategy === "clone" ? `<div class="ml-5 space-y-2 border-l-2 border-primary/20 pl-3">
          ${field("เทอมต้นทาง", `<select id="ct-source" class="cell-input">
            <option value="">— เลือกเทอมที่มีข้อมูล —</option>
            ${sources.map((t) => { const k = `${t.academic_year}-${t.term}`;
              return `<option value="${k}" ${f.source === k ? "selected" : ""}>ปี ${t.academic_year} · ${termLabel(t.term)}${hasData(t) ? " (มีข้อมูล)" : ""}</option>`; }).join("")}
          </select>`)}
          <div class="space-y-1">
            ${CLONE_OPTS.map(([k, label]) => `<label class="flex items-center gap-2 text-xs">
              <input type="checkbox" data-ct-opt="${k}" ${f.clone_options[k] ? "checked" : ""}> ${label}</label>`).join("")}
          </div>
        </div>` : ""}
        <label class="flex items-start gap-2 rounded-md border px-3 py-2 text-sm ${f.strategy === "clean" ? "border-primary bg-primary/5" : ""}">
          <input type="radio" name="ct-strategy" value="clean" ${f.strategy === "clean" ? "checked" : ""} class="mt-0.5">
          <span><span class="font-medium">สร้างภาคเรียนเปล่า</span>
            <br><span class="text-xs text-muted-foreground">ใช้ทะเบียนห้องและคลังวิชากลางร่วมกัน แต่ยังไม่มีการจัดสรรภาระงาน</span></span>
        </label>
      </div>
      ${dup ? `<div class="notice-err" role="alert">⚠ มีปี ${esc(f.academic_year)} ${esc(termLabel(f.term))} อยู่ในระบบแล้ว — เลือกปี/เทอมอื่น</div>` : ""}
      ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
      ${md.done ? `<div class="notice-ok" role="status">✓ สร้างเทอม ${esc(md.done.term.term)}/${esc(md.done.term.academic_year)} แล้ว${md.done.cloned_teachers ? ` — โคลนครู ${md.done.cloned_teachers} คน` : ""}${md.done.cloned_activities ? ` · กิจกรรม ${md.done.cloned_activities} รายการ` : ""}</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-primary" ${dup || md.working || md.done || (f.strategy === "clone" && !f.source) ? "disabled" : ""} onclick="App.submitCreateTerm()">
          ${md.working ? "กำลังสร้าง…" : f.strategy === "clone" ? "⧉ ยืนยันและโคลนข้อมูลเข้าเทอมใหม่" : "＋ สร้างเทอมเปล่าและไปที่การนำเข้าไฟล์"}</button>
      </div></div></div>`;
  $("#ct-year", m).addEventListener("input", (e) => { f.academic_year = e.target.value; });
  $("#ct-year", m).addEventListener("change", () => renderOverlay()); // dup-check after blur
  $$("input[name='ct-term']", m).forEach((el) =>
    el.addEventListener("change", (e) => { f.term = e.target.value; renderOverlay(); }));
  $$("input[name='ct-strategy']", m).forEach((el) =>
    el.addEventListener("change", (e) => { f.strategy = e.target.value; renderOverlay(); }));
  $("#ct-source", m)?.addEventListener("change", (e) => { f.source = e.target.value; renderOverlay(); });
  $$("input[data-ct-opt]", m).forEach((el) =>
    el.addEventListener("change", (e) => { f.clone_options[e.target.dataset.ctOpt] = e.target.checked; }));
}
// strategy switcher — mirrors the radio change handlers so tests can flip it
App.setCreateTermStrategy = (v) => {
  if (state.modal?.type !== "create-term") return;
  state.modal.form.strategy = v; renderOverlay();
};
App.submitCreateTerm = async () => {
  const md = state.modal;
  const f = md.form;
  const ay = (f.academic_year ?? "").trim();
  if (!/^\d{4}$/.test(ay)) {
    md.error = "ปีการศึกษาต้องเป็นตัวเลข 4 หลัก (เช่น 2569)"; renderOverlay(); return;
  }
  if (f.strategy === "clone" && !f.source) {
    md.error = "ต้องเลือกเทอมต้นทางสำหรับการโคลน"; renderOverlay(); return;
  }
  md.working = true; md.error = null; renderOverlay();
  try {
    const [sy, st] = (f.source || "-").split("-");
    const res = await api.createTerm({
      academic_year: ay, term: f.term, strategy: f.strategy,
      source_year: sy, source_term: st, clone_options: f.clone_options,
    });
    md.working = false; md.done = res.data; renderOverlay();
    // switch the top-bar scope to the newly created term + refresh all dropdowns
    state.year = ay; state.term = f.term;
    renderShell();
    resetRevision();
    setTimeout(() => {
      App.closeOverlay();
      if (f.strategy === "clean") focusBootstrapPanel();
    }, 900);
  } catch (e) {
    md.working = false; md.error = e?.response?.data?.detail ?? "สร้างเทอมไม่สำเร็จ — ลองอีกครั้ง"; renderOverlay();
  }
};

// clean-slate flow (v2.10): scroll down to the bootstrap import panel so the
// user can upload the 2 files right away — navigate home first if needed.
function focusBootstrapPanel() {
  if (state.section !== "home") App.go("");
  setTimeout(() => {
    const panel = $("#bootstrap-panel");
    if (!panel || typeof panel.scrollIntoView !== "function") return;
    panel.scrollIntoView({ behavior: "smooth", block: "center" });
    panel.classList.add("bootstrap-highlight");
    setTimeout(() => panel.classList.remove("bootstrap-highlight"), 2200);
  }, 80);
}

// ── TeacherMergeModal ─────────────────────────────────────────────────────
App.openMerge = () => {
  state.drawer = null;
  const sel = [...state.selected];
  const ts = state.roster.filter((t) => sel.includes(t.id));
  state.modal = { type: "merge", teachers: ts, target: ts[0]?.id ?? null,
    error: null, result: null, working: false };
  renderOverlay();
};
function renderMergeModal(m) {
  const md = state.modal;
  const sources = md.teachers.filter((t) => t.id !== md.target);
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-md p-5 space-y-4">
      <h2 class="text-lg font-semibold">รวมครูที่ซ้ำ (${md.teachers.length} คน)</h2>
      <p class="text-xs text-muted-foreground">เลือกครู "เป้าหมาย" — ข้อมูลภาระงาน/ห้องประจำชั้นของคนอื่นจะย้ายไปรวม และคนที่เหลือจะถูกปิดใช้งาน</p>
      <div class="space-y-1 text-sm">
        ${md.teachers.map((t) => `<label class="flex items-center gap-2 rounded-md border px-3 py-2 ${md.target === t.id ? "border-primary bg-primary/5" : ""}">
          <input type="radio" name="merge-target" ${md.target === t.id ? "checked" : ""}
            onchange="App.setMergeTarget('${t.id}')">
          <span>${esc(t.full_name)}</span>
          <span class="font-mono text-xs text-muted-foreground">[${esc(t.teacher_code ?? "—")}]</span>
          ${md.target === t.id ? badge("เป้าหมาย", "badge-default") : ""}
        </label>`).join("")}
      </div>
      ${sources.length ? `<p class="text-xs text-muted-foreground">แหล่งที่จะถูกย้าย: ${sources.map((t) => esc(t.full_name)).join(", ")}</p>` : ""}
      ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
      ${md.result ? `<div class="notice-ok text-xs">✓ รวมสำเร็จ: ย้ายรายการสอน ${md.result.merged_children} · ปิดใช้งานต้นทาง ${md.result.deleted_sources} คน</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-destructive" ${!md.target || sources.length === 0 || md.working || md.result ? "disabled" : ""}
          onclick="App.confirmMerge()">${md.working ? "กำลังรวม…" : "ยืนยันการรวม"}</button>
      </div></div></div>`;
}
App.setMergeTarget = (id) => { state.modal.target = id; renderOverlay(); };
App.confirmMerge = async () => {
  const md = state.modal;
  md.working = true; renderOverlay();
  try {
    const res = await api.mergeStaffTeachers({
      target_teacher_id: md.target,
      source_teacher_ids: md.teachers.filter((t) => t.id !== md.target).map((t) => t.id),
    });
    md.working = false; md.result = res.data; renderOverlay();
    state.selected.clear();
    setTimeout(loadRoster, 800);
  } catch (e) { md.working = false; md.error = e?.response?.data?.detail ?? "รวมไม่สำเร็จ"; renderOverlay(); }
};

// ══════════════════════════ ROOMS SECTION (contract v2) ═══════════════════
async function loadRooms() {
  state.roomsLoading = true; renderRooms();
  try {
    const res = await api.getRooms({ include_inactive: true });
    state.rooms = state.school_id === "sch-1" ? res.data.items : [];
    state.roomError = null;
  } catch (e) { state.roomError = e?.response?.data?.detail ?? "โหลดทะเบียนห้องไม่สำเร็จ"; }
  state.roomsLoading = false; renderRooms();
}

/** how many assignment references point at this room in the VIEWED term
 *  (year/term from the header scope) — drives the delete guard + usage link. */
function roomUsage(roomId, year = state.year, term = state.term) {
  const items = DB().assignments[`${year}-${term}`] ?? [];
  let n = 0;
  items.forEach((a) => {
    (a.homeroom_assignments ?? []).forEach((h) => { if (h.classroom_id === roomId) n++; });
    (a.subject_assignments ?? []).forEach((s) => {
      if (s.classroom_id === roomId) n++;
      if (s.lab_classroom_id === roomId) n++;
    });
  });
  return n;
}

/** references to a room in the viewed term — for the "ใช้ใน n รายการ" popover. */
function roomUsageDetail(roomId) {
  const items = DB().assignments[`${state.year}-${state.term}`] ?? [];
  const out = [];
  items.forEach((a) => {
    (a.homeroom_assignments ?? []).forEach((h) => {
      if (h.classroom_id === roomId)
        out.push({ icon: "🏠", label: `ห้องประจำชั้น ${h.classroom_name}`, teacher: a.teacher_name, periods: null });
    });
    (a.subject_assignments ?? []).forEach((s) => {
      if (s.classroom_id === roomId)
        out.push({ icon: "📚", label: `${s.subject_name ?? "วิชา"} · ${s.classroom_name}`, teacher: a.teacher_name, periods: s.periods_per_week });
      if (s.lab_classroom_id === roomId)
        out.push({ icon: "🧪", label: `แล็บ ${s.lab_classroom_name}`, teacher: a.teacher_name, periods: s.periods_per_week });
    });
  });
  return out;
}

/** numeric-aware Thai sort — "อาคาร 2" < "อาคาร 10" (building lens order). */
const numAware = (a, b) => String(a ?? "").localeCompare(String(b ?? ""), "th", { numeric: true });

/** compact band pill labels — shared by rooms + activities toolbars. */
const BAND_PILL_LABELS = {
  early_childhood: "ปฐมวัย", primary_low: "ประถมต้น", primary_high: "ประถมปลาย",
  lower_secondary: "มัธยมต้น", upper_secondary: "มัธยมปลาย",
};

/** short pill labels for the subject areas — accordion headings keep the
 *  full official names; pills use these to fit on a single row (v3.2). */
const SUBJECT_AREA_SHORT = {
  "ภาษาไทย": "ไทย",
  "คณิตศาสตร์": "คณิต",
  "วิทยาศาสตร์และเทคโนโลยี": "วิทย์ฯ",
  "สังคมศึกษา ศาสนา และวัฒนธรรม": "สังคมฯ",
  "สุขศึกษาและพลศึกษา": "สุข/พละ",
  "ภาษาต่างประเทศ": "ตปท.",
  "ศิลปะ": "ศิลปะ",
  "การงานอาชีพ": "การงานฯ",
  "กิจกรรมพัฒนาผู้เรียน": "กิจกรรมฯ",
};

/** tag lens grouping (v3) — shared by rooms/subjects/activities: items with
 *  multiple tags appear in EVERY matching group; untagged → the none group.
 *  returns [{key:"tag-"+tag, label, badge, rooms[]}] */
function tagGroupsOf(items, tagsOf, prefix, noneLabel) {
  const byTag = new Map();
  items.forEach((r) => {
    const tags = (tagsOf(r) ?? []).filter(Boolean);
    (tags.length ? tags : ["__none"]).forEach((t) =>
      byTag.set(t, [...(byTag.get(t) ?? []), r]));
  });
  const keys = [...byTag.keys()].sort((a, b) =>
    a === "__none" ? 1 : b === "__none" ? -1 : a.localeCompare(b, "th"));
  return keys.map((k) => ({
    key: `tag-${k}`, badge: k === "__none" ? "badge-secondary" : "badge-tag",
    label: k === "__none" ? noneLabel : `${prefix} ${k}`,
    rooms: byTag.get(k),
  }));
}

/** lens grouping (v3) — mode-aware group list for the rooms registry:
 *   band     → homerooms by grade band + lab/special facility groups (2 sections)
 *   building → accordion per building; rooms sorted by floor 1→2→3 inside
 *   tag      → accordion per special-program tag (multi-tag rooms in every group)
 *   flat     → [] (single un-grouped sortable table)
 * returns [{key, label, badge, sec?, rooms[]}] */
function roomGroupsFor(mode, rooms) {
  if (mode === "building") {
    const byB = new Map();
    rooms.forEach((r) => {
      const k = (r.building ?? "").trim() || "__none";
      byB.set(k, [...(byB.get(k) ?? []), r]);
    });
    const keys = [...byB.keys()].sort((a, b) =>
      a === "__none" ? 1 : b === "__none" ? -1 : numAware(a, b));
    return keys.map((k) => ({
      key: `bld-${k}`, label: k === "__none" ? "ไม่ระบุอาคาร" : k, badge: "badge-secondary",
      rooms: byB.get(k).slice().sort((a, b) =>
        (parseInt(a.floor, 10) || 0) - (parseInt(b.floor, 10) || 0) ||
        a.name.localeCompare(b.name, "th")),
    }));
  }
  if (mode === "tag") return tagGroupsOf(rooms, (r) => r.tags, "กลุ่มห้อง", "ห้องเรียนปกติ (ไม่มีแท็ก)");
  // "band" — default lens: homerooms by band, then lab/special groups
  const homerooms = rooms.filter((r) => r.room_type === "homeroom");
  const byBand = new Map();
  homerooms.forEach((r) => {
    const k = D.bandOfRoom(r) ?? "_none";
    byBand.set(k, [...(byBand.get(k) ?? []), r]);
  });
  const bandKeys = [...D.BAND_ORDER.filter((b) => byBand.has(b)),
    ...[...byBand.keys()].filter((k) => !D.BAND_ORDER.includes(k))];
  const groups = bandKeys.map((b) => ({
    key: b, sec: "homeroom", badge: "badge-secondary",
    label: D.GRADE_BAND_FULL_LABELS[b] ?? (b === "_none" ? "ไม่ได้ระบุช่วงชั้น" : b),
    rooms: byBand.get(b),
  }));
  ["lab", "special"].forEach((t) => {
    const list = rooms.filter((r) => r.room_type === t);
    if (!list.length) return;
    groups.push({
      key: `fac-${t}`, sec: "fac",
      badge: t === "lab" ? "badge-info" : "badge-muted",
      label: t === "lab" ? "ห้องปฏิบัติการ" : "ห้องพิเศษ/ส่วนกลาง",
      rooms: list,
    });
  });
  return groups;
}

const ROOM_TYPE_BADGE = { homeroom: "badge-homeroom", lab: "badge-info", special: "badge-muted" };

/** shared filtered-rooms list — used by renderRooms + export "เฉพาะที่แสดง". */
function filteredRooms() {
  const q = state.roomSearch.trim().toLowerCase();
  const bf = state.roomBandFilter;   // "" = all | "facilities" | band key
  return state.rooms.filter((r) =>
    (!state.roomTypeFilter || r.room_type === state.roomTypeFilter) &&
    (!state.roomTagSel.length || (r.tags ?? []).some((t) => state.roomTagSel.includes(t))) &&
    (!bf || (bf === "facilities" ? r.room_type !== "homeroom" : D.bandOfRoom(r) === bf)) &&
    (!q || r.name.toLowerCase().includes(q) || (r.room_code ?? "").toLowerCase().includes(q) ||
      (r.building ?? "").toLowerCase().includes(q) ||
      (r.tags ?? []).some((t) => t.toLowerCase().includes(q))));
}

function renderRooms() {
  const el = $("#view-rooms");
  if (el.classList.contains("hidden")) return;
  const q = state.roomSearch.trim().toLowerCase();
  const bf = state.roomBandFilter;   // "" = all | "facilities" | band key
  const filtered = filteredRooms();

  if (state.roomsLoading) {
    el.innerHTML = `<div class="flex justify-center gap-2 py-20 text-muted-foreground"><span class="spin"></span> กำลังโหลดทะเบียนห้อง…</div>`;
    return;
  }

  // ── compact row (v2.6) — one line per room, ~40px high ─────────────────
  const row = (r) => {
    const used = roomUsage(r.id);
    const pd = state.pendingRoomDelete === r.id;
    const prev = (r.previous_names ?? []).length
      ? `<span class="cursor-help text-muted-foreground" title="ชื่อเดิม: ${esc(r.previous_names.map((p) =>
          `${p.name}${p.academic_year ? ` (เปลี่ยนในปี ${p.academic_year}/${p.term})` : ""}`).join(", "))}">🕒</span>` : "";
    const band = D.bandOfRoom(r);
    const gradeTxt = r.room_type === "homeroom"
      ? r.grade_level
        ? `${D.gradeLevelLabel(r.grade_level)}${band ? ` (${D.GRADE_BAND_LABELS[band] ?? band})` : ""}`
        : band ? (D.GRADE_BAND_LABELS[band] ?? band) : "—"
      : "—";
    const pop = state.roomUsagePopover === r.id
      ? `<div class="room-popover room-popover-right" onclick="event.stopPropagation()">
          <p class="mb-1 font-semibold text-[11px]">ภาระงานที่ผูกกับห้องนี้ (เทอม ${state.term}/${state.year})</p>
          ${roomUsageDetail(r.id).map((u) => `<div class="flex items-baseline gap-1.5 py-0.5 text-[11px]">
            <span>${u.icon}</span><span class="min-w-0">${esc(u.label)}</span>
            <span class="ml-auto shrink-0 text-muted-foreground">${esc(u.teacher)}${u.periods ? ` · ${u.periods} คาบ` : ""}</span>
          </div>`).join("") || `<p class="text-[11px] text-muted-foreground">ไม่มีรายละเอียด</p>`}
        </div>` : "";
    return `<div class="room-row room-row-grid ${r.is_active ? "" : "opacity-60"}">
      <span>${r.room_code ? `<span class="code-chip">${esc(r.room_code)}</span>` : ""}</span>
      <span class="flex min-w-0 flex-wrap items-center gap-1.5">
        <span class="truncate font-medium">${esc(r.name)}</span>${prev}
        ${r.auto_created ? `<span class="badge-amber" title="สร้างอัตโนมัติจากการนำเข้า — ตรวจสอบ/แก้ไขให้สมบูรณ์">✨</span>` : ""}
        ${(r.tags ?? []).map((t) => `<span class="badge-tag">🏷️ ${esc(t)}</span>`).join("")}
        ${r.is_active ? "" : badge("ปิดใช้งาน", "badge-destructive")}
      </span>
      <span>${badge(D.ROOM_TYPE_LABELS[r.room_type] ?? r.room_type, ROOM_TYPE_BADGE[r.room_type] ?? "badge-outline")}</span>
      <span class="text-sm">${esc(gradeTxt)}</span>
      <span class="truncate text-sm text-muted-foreground">
        ${r.building || r.floor ? `🏢 ${esc(r.building ?? "—")} · ชั้น ${esc(r.floor ?? "—")}` : `-`}</span>
      <span class="relative">
        ${used > 0
          ? `<button class="usage-chip" onclick="App.toggleRoomUsage('${r.id}',event)">🔗 ${used} รายการ</button>`
          : `<span class="text-[11px] text-muted-foreground">ยังไม่มีการใช้งาน</span>`}
        ${pop}
      </span>
      <span class="flex items-center justify-end gap-1">
        <button class="btn-ghost" title="แก้ไขห้อง" onclick="App.openRoom('${r.id}')">✎</button>
        ${used > 0
          ? `<button class="btn-ghost text-destructive" disabled
              title="ไม่สามารถลบได้เนื่องจากมีภาระงานสอนผูกอยู่ ${used} รายการ">🗑</button>`
          : `<button class="btn-ghost ${pd ? "text-destructive font-semibold" : "text-destructive"}"
              title="ลบ (soft-delete)" onclick="App.deleteRoom('${r.id}',event)">
              ${pd ? "⚠ ยืนยันลบ?" : "🗑"}</button>`}
      </span>
    </div>`;
  };

  const headRow = `<div class="room-row-head room-row-grid">
    <span>รหัสห้อง</span><span>ชื่อห้อง</span><span>ประเภท</span><span>ระดับชั้น/ช่วงชั้น</span>
    <span>สถานที่</span><span>สถานะการใช้งาน</span><span class="text-right">จัดการ</span>
  </div>`;

  // ── flat lens (v3): sortable header + sorter ────────────────────────────
  const sortGlyph = (k) => state.roomSort.key === k ? (state.roomSort.dir === 1 ? "▲" : "▼") : "";
  const thSort = (k, label) =>
    `<button class="th-sort ${state.roomSort.key === k ? "th-sort-active" : ""}"
      onclick="App.sortRooms('${k}')">${label} ${sortGlyph(k)}</button>`;
  const flatHeadRow = `<div class="room-row-head room-row-grid">
    <span>${thSort("code", "รหัสห้อง")}</span><span>${thSort("name", "ชื่อห้อง")}</span>
    <span>ประเภท</span><span>ระดับชั้น/ช่วงชั้น</span><span>สถานที่</span>
    <span>${thSort("usage", "สถานะการใช้งาน")}</span><span class="text-right">จัดการ</span>
  </div>`;
  const sortFlat = (list) => {
    const { key, dir } = state.roomSort;
    if (!key) return list;
    const cmp = key === "code"
      ? (a, b) => numAware(a.room_code ?? "￿", b.room_code ?? "￿") || a.name.localeCompare(b.name, "th")
      : key === "name"
        ? (a, b) => a.name.localeCompare(b.name, "th")
        : (a, b) => (roomUsage(b.id) - roomUsage(a.id)) || a.name.localeCompare(b.name, "th");
    return list.slice().sort((a, b) => dir * cmp(a, b));
  };

  // ── accordion groups by lens (v3) — auto-expand while search/filter on ──
  const mode = state.roomGroupBy;
  const filtering = !!q || !!state.roomTypeFilter || !!bf || state.roomTagSel.length > 0;
  const groupShell = (key, label, countBadge, body) => {
    const open = filtering ? true : state.expandedRoomBands[key] !== false;
    return `<div class="rounded-md border bg-card">
      <button class="flex w-full items-center gap-2 px-3 py-2 text-base font-medium hover:bg-muted/50"
        aria-expanded="${open ? "true" : "false"}"
        onclick="App.toggleRoomBand('${key}')">
        ${open ? "▾" : "▸"} ${esc(label)} ${badge(`${body.length} ห้อง`, countBadge)}
      </button>
      ${open ? `<div class="room-table-wrap border-t">${headRow}${body.map(row).join("")}</div>` : ""}
    </div>`;
  };

  const groups = mode === "flat" ? [] : roomGroupsFor(mode, filtered);
  const homerooms = filtered.filter((r) => r.room_type === "homeroom");
  const facilities = filtered.filter((r) => r.room_type !== "homeroom");
  let sectionsHtml;
  if (mode === "flat") {
    sectionsHtml = filtered.length
      ? `<div class="room-table-wrap rounded-md border bg-card">${flatHeadRow}${sortFlat(filtered).map(row).join("")}</div>`
      : "";
  } else if (mode === "band") {
    const secHome = groups.filter((g) => g.sec !== "fac");
    const secFac = groups.filter((g) => g.sec === "fac");
    const section1 = secHome.length ? `
      <div class="space-y-2">
        <div class="flex flex-wrap items-center gap-2">
          <p class="text-sm font-semibold">🏫 ห้องเรียนประจำชั้น</p>
          ${badge(`${homerooms.length} ห้อง`, "badge-secondary")}
          <span class="text-xs text-muted-foreground">จัดกลุ่มตามช่วงชั้น — พับ/กางแต่ละกลุ่มได้</span>
        </div>
        <div class="space-y-2">${secHome.map((g) => groupShell(g.key, g.label, g.badge, g.rooms)).join("")}</div>
      </div>` : "";
    const section2 = secFac.length ? `
      <div class="space-y-2">
        <div class="flex flex-wrap items-center gap-2">
          <p class="text-sm font-semibold">🧪 ห้องปฏิบัติการ &amp; ห้องพิเศษ</p>
          ${badge(`${facilities.length} ห้อง`, "badge-secondary")}
          <span class="text-xs text-muted-foreground">ห้องที่ไม่ผูกระดับชั้นตายตัว — ใช้ร่วมกันทั้งโรงเรียน</span>
        </div>
        <div class="space-y-2">${secFac.map((g) => groupShell(g.key, g.label, g.badge, g.rooms)).join("")}</div>
      </div>` : "";
    sectionsHtml = `${section1}${section2}`;
  } else {
    sectionsHtml = groups.length
      ? `<div class="space-y-2">${groups.map((g) => groupShell(g.key, g.label, g.badge ?? "badge-secondary", g.rooms)).join("")}</div>`
      : "";
  }

  // ── unified toolbar (v3) — single row: lens | pills + tag dd | search+actions ──
  const bandCount = {};
  let facCount = 0;
  state.rooms.forEach((r) => {
    if (r.room_type !== "homeroom") { facCount++; return; }
    const b = D.bandOfRoom(r);
    if (b) bandCount[b] = (bandCount[b] ?? 0) + 1;
  });
  const pill = (key, label, n) =>
    `<button class="pill-sm ${bf === key ? "pill-active" : ""}"
      onclick="App.setRoomBandFilter('${key}')">${esc(label)} <span class="pill-count">${n}</span></button>`;

  // tag multi-checkbox dropdown (OR filter — replaces the old pill row)
  const tagCount = {};
  state.rooms.forEach((r) => (r.tags ?? []).forEach((t) => { tagCount[t] = (tagCount[t] ?? 0) + 1; }));
  const viewTags = Object.keys(tagCount).sort((a, b) => a.localeCompare(b, "th"));
  const sel = state.roomTagSel;
  const selMatch = sel.length
    ? state.rooms.filter((r) => (r.tags ?? []).some((t) => sel.includes(t))).length : 0;
  const tagDd = viewTags.length ? `<div class="relative flex items-center gap-0.5">
      <button class="pill-sm ${sel.length ? "pill-active" : ""}"
        title="กรองตามแท็กโครงการพิเศษ" onclick="App.toggleRoomTagMenu(event)">
        🏷️ ${sel.length ? `โครงการ: ${esc(sel.join(", "))}` : "โครงการพิเศษ"} ▾
        ${sel.length ? `<span class="pill-count">${selMatch} ห้อง</span>` : ""}
      </button>
      ${sel.length ? `<button class="pill-clear" title="เคลียร์ตัวกรองโครงการ"
        onclick="App.clearRoomTags(event)">✕</button>` : ""}
      ${state.roomTagMenuOpen ? `<div class="tag-dd" onclick="event.stopPropagation()">
        ${viewTags.map((t) => `<label class="tag-dd-item">
          <input type="checkbox" data-tag="${esc(t)}" ${sel.includes(t) ? "checked" : ""}
            onchange="App.toggleRoomTag(this.dataset.tag)">
          <span class="truncate">${esc(t)}</span>
          <span class="ml-auto text-[10px] text-muted-foreground">${tagCount[t]}</span>
        </label>`).join("")}
      </div>` : ""}
    </div>` : "";

  const GROUP_MODES = [
    ["band", "ระดับชั้น", "จัดกลุ่มตามช่วงชั้น"],
    ["building", "อาคาร", "จัดกลุ่มตามอาคาร — เรียงชั้นล่างไปบน"],
    ["tag", "โครงการ", "จัดกลุ่มตามแท็กโครงการพิเศษ (ห้องหลายแท็กแสดงทุกกลุ่ม)"],
    ["flat", "รวมทั้งหมด", "ตารางรวมไม่จัดกลุ่ม — คลิกหัวคอลัมน์เพื่อเรียง"],
  ];
  const allGroupsOpen = mode !== "flat" &&
    roomGroupsFor(mode, state.rooms).every((g) => state.expandedRoomBands[g.key] !== false);
  const toolbar = `<div class="mb-3 flex items-center gap-2 rounded-lg border border-slate-200 bg-white p-2.5">
    <div class="flex shrink-0 items-center gap-0.5 rounded-md bg-slate-100 p-0.5" title="เลือกมุมมองการจัดกลุ่ม">
      ${GROUP_MODES.map(([v, l, t]) =>
        `<button class="seg ${mode === v ? "seg-active" : ""}" aria-pressed="${mode === v}" title="${esc(t)}"
          onclick="App.setRoomGroupBy('${v}')">${l}</button>`).join("")}
    </div>
    <div class="flex min-w-0 flex-1 items-center gap-1.5 overflow-x-auto">
      ${pill("", "ทั้งหมด", state.rooms.length)}
      ${D.BAND_ORDER.filter((b) => (bandCount[b] ?? 0) > 0)
        .map((b) => pill(b, BAND_PILL_LABELS[b] ?? b, bandCount[b])).join("")}
      ${facCount ? pill("facilities", "ห้องแล็บ/พิเศษ", facCount) : ""}
    </div>
    ${tagDd}
    <div class="ml-auto flex shrink-0 items-center gap-1.5">
      <input id="room-search" class="h-7 w-52 rounded-md border bg-transparent px-2 text-xs"
        aria-label="ค้นหาห้อง/รหัสห้อง/อาคาร" placeholder="ค้นหาห้อง/รหัสห้อง/อาคาร" value="${esc(state.roomSearch)}">
      <select class="h-7 rounded border bg-transparent px-1.5 text-xs" onchange="App.setRoomFilter(this.value)">
        <option value="">ทุกประเภท</option>
        ${D.ROOM_TYPES.map((t) => `<option value="${t}" ${state.roomTypeFilter === t ? "selected" : ""}>${D.ROOM_TYPE_LABELS[t]}</option>`).join("")}
      </select>
      ${mode !== "flat" ? `<button class="pill-sm" onclick="App.toggleAllRoomBands()"
        title="พับ/กางกลุ่มทั้งหมดพร้อมกัน">${allGroupsOpen ? "⇅ พับทั้งหมด" : "⇅ กางทั้งหมด"}</button>` : ""}
      ${badge(`${filtered.length}/${state.rooms.length} ห้อง`, "badge-secondary")}
    </div>
  </div>`;

  el.innerHTML = `
    <div class="flex flex-wrap items-center gap-3">
      <div>
        <h1 class="text-lg font-semibold">ทะเบียนห้องเรียน &amp; ห้องปฏิบัติการ</h1>
        <p class="text-xs text-muted-foreground">ห้องทั้งโรงเรียน — ใช้อ้างอิงในห้องประจำชั้น · ห้องที่สอน · ห้องแล็บ · ตารางสอน (สถานะการใช้งานอ้างอิงเทอม ${state.term}/${state.year})</p>
      </div>
      <div class="relative ml-auto">
        <button class="btn-primary" onclick="App.toggleRoomAddMenu(event)">＋ เพิ่มห้อง ▾</button>
        ${state.roomAddMenuOpen ? `<div class="absolute right-0 top-9 z-40 w-72 rounded-md border bg-white p-1 shadow-lg">
          <button class="menu-item" onclick="event.stopPropagation();App.closeRoomMenu();App.openRoom(null)">＋ เพิ่มห้องใหม่</button>
          <button class="menu-item" onclick="event.stopPropagation();App.closeRoomMenu();App.openRoomPaste()">📋 วางข้อมูลจาก Clipboard</button>
          <button class="menu-item" onclick="event.stopPropagation();App.closeRoomMenu();App.pickRoomImportFile(event)">📤 อัปโหลดไฟล์ Excel</button>
          <div class="my-1 border-t"></div>
          <button class="menu-item" onclick="event.stopPropagation();App.closeRoomMenu();App.downloadRoomTemplate()">📥 ดาวน์โหลดเทมเพลต Excel</button>
          <button class="menu-item" onclick="event.stopPropagation();App.toggleRoomExportSub(event)">💾 ส่งออกไฟล์ Excel ${state.roomExportOpen ? "▾" : "▸"}</button>
          ${state.roomExportOpen ? `
            <button class="menu-item pl-8" onclick="event.stopPropagation();App.exportRooms('all')">ส่งออกทั้งหมด (${state.rooms.length} รายการ)</button>
            <button class="menu-item pl-8" onclick="event.stopPropagation();App.exportRooms('filtered')">ส่งออกเฉพาะที่แสดง (${filtered.length} รายการ)</button>` : ""}
        </div>` : ""}
      </div>
    </div>
    ${toolbar}
    ${state.roomError ? `<div class="notice-err" role="alert">⚠ ${esc(state.roomError)}</div>` : ""}
    ${state.roomNotice ? `<div class="notice-ok" role="status">${esc(state.roomNotice)}</div>` : ""}
    ${!filtered.length || !sectionsHtml.trim() ? `<div class="rounded-md border bg-card py-16 text-center">
      <div class="text-3xl">🚪</div>
      <p class="mt-2 text-sm text-muted-foreground">${q || state.roomTypeFilter || bf || sel.length
        ? "ไม่พบห้องที่ตรงกับตัวกรอง" : "ยังไม่มีห้องในทะเบียน — เพิ่มเอง หรือระบบจะสร้างอัตโนมัติจากการนำเข้าภาระงาน"}</p></div>`
    : sectionsHtml}`;
  const si = $("#room-search");
  if (si) si.addEventListener("input", debounce((e) => { state.roomSearch = e.target.value; state.refocusSel = "#room-search"; renderRooms(); }, 250));
  restoreSearchFocus("#room-search");
}
App.setRoomFilter = (v) => { state.roomTypeFilter = v; renderRooms(); };
App.setRoomBandFilter = (v) => {
  state.roomBandFilter = v;
  state.roomUsagePopover = null; state.pendingRoomDelete = null;
  renderRooms();
};
// v3 — lens view + unified toolbar handlers
App.setRoomGroupBy = (v) => {
  state.roomGroupBy = v;
  state.roomUsagePopover = null; state.pendingRoomDelete = null; state.roomTagMenuOpen = false;
  renderRooms();
};
App.toggleRoomTagMenu = (e) => {
  e?.stopPropagation();
  state.roomTagMenuOpen = !state.roomTagMenuOpen;
  renderRooms();
};
App.toggleRoomTag = (tag) => {
  const i = state.roomTagSel.indexOf(tag);
  if (i >= 0) state.roomTagSel.splice(i, 1); else state.roomTagSel.push(tag);
  state.roomUsagePopover = null; state.pendingRoomDelete = null;
  renderRooms();
};
App.clearRoomTags = (e) => {
  e?.stopPropagation();
  state.roomTagSel = [];
  state.roomUsagePopover = null; state.pendingRoomDelete = null;
  renderRooms();
};
// compat — old single-tag pill API (still used by _smoke.js): maps to roomTagSel
App.setRoomTagFilter = (v) => {
  state.roomTagSel = v ? [v] : [];
  state.roomUsagePopover = null; state.pendingRoomDelete = null;
  renderRooms();
};
App.sortRooms = (key) => {
  const cur = state.roomSort;
  if (cur.key === key) cur.dir = -cur.dir;
  else state.roomSort = { key, dir: key === "usage" ? -1 : 1 };
  renderRooms();
};
App.toggleRoomBand = (k) => { state.expandedRoomBands[k] = state.expandedRoomBands[k] === false; renderRooms(); };
// collapse/expand-all — works on the CURRENT lens' group keys (building/tag keys
// prefixed bld-/tag-); always include the possible none-groups so collapsing
// under a filter still catches groups that reappear after the filter clears.
const allGroupKeys = () => [
  ...roomGroupsFor(state.roomGroupBy === "flat" ? "band" : state.roomGroupBy, state.rooms)
    .map((g) => g.key),
  "_none", "fac-lab", "fac-special", "bld-__none", "tag-__none",
];
App.setAllRoomBands = (open) => {
  allGroupKeys().forEach((k) => { state.expandedRoomBands[k] = open; });
  renderRooms();
};
App.toggleAllRoomBands = () => {
  const keys = allGroupKeys();
  const allOpen = keys.length ? keys.every((k) => state.expandedRoomBands[k] !== false) : false;
  App.setAllRoomBands(!allOpen);
};
App.toggleRoomUsage = (id, e) => {
  e?.stopPropagation();
  state.roomUsagePopover = state.roomUsagePopover === id ? null : id;
  renderRooms();
};

// Delete guard (v2.5): rooms referenced in the viewed term can't be deleted —
// clicking 🗑 shows an orange warning instead of the 2-step confirm.
App.deleteRoom = async (id, e) => {
  e?.stopPropagation();
  const used = roomUsage(id);
  if (used > 0) {
    state.roomDeleteWarn = id; state.pendingRoomDelete = null; renderRooms(); return;
  }
  if (state.pendingRoomDelete !== id) { state.pendingRoomDelete = id; state.roomDeleteWarn = null; renderRooms(); return; }
  state.pendingRoomDelete = null; state.roomDeleteWarn = null;
  try {
    const res = await api.deleteRoom(id);
    state.roomNotice = res.data.used_count
      ? `ปิดใช้งานห้องแล้ว — ห้องยังถูกอ้างอิงใน ${res.data.used_count} รายการภาระงาน (ทุกเทอม)`
      : "ลบห้องออกจากทะเบียนแล้ว";
    await loadRooms();
  } catch (e) { state.roomError = e?.response?.data?.detail ?? "ลบห้องไม่สำเร็จ"; renderRooms(); }
};

// ── RoomModal ─────────────────────────────────────────────────────────────
App.openRoom = (id) => {
  const r = id ? DB().rooms.find((x) => x.id === id) : null;
  state.drawer = null;
  state.roomAddMenuOpen = false;
  state.editingRoom = r ?? null;
  state.modal = { type: "room", editing: !!r, form: {
    name: r?.name ?? "", room_code: r?.room_code ?? "",
    room_type: r?.room_type ?? "homeroom",
    band: r?.band ?? "", grade_level: r?.grade_level ?? "",
    building: r?.building ?? "", floor: r?.floor ?? "",
    tags: r?.tags ?? [],
    is_active: r?.is_active ?? true,
  }, error: null, saved: false, saving: false };
  // tag chips — suggestions come from all existing room tags in the registry
  initTag("rm-tags", state.modal.form.tags, () => D.allRoomTags(),
    (v) => (state.modal.form.tags = v));
  renderOverlay();
};

function renderRoomModal(m) {
  const md = state.modal;
  const r = state.editingRoom;
  const guessLevel = D.gradeLevelFromRoomName(md.form.name);
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-md p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">${md.editing ? "แก้ไขห้อง" : "เพิ่มห้องใหม่"}</h2>
        <p class="text-xs text-muted-foreground">ห้องในทะเบียนห้องของโรงเรียน — homeroom จะคำนวณชั้น/ช่วงชั้นจากชื่อให้อัตโนมัติ</p></div>
      ${field("ชื่อห้อง *", `<input id="rm-name" class="cell-input" value="${esc(md.form.name)}" placeholder="เช่น ป.4/1 หรือ ห้องปฏิบัติการชีวะ" autofocus>
        ${guessLevel && md.form.room_type === "homeroom" ? `<p class="mt-1 text-[10px] text-muted-foreground">ตรวจพบ: ${D.gradeLevelLabel(guessLevel)} · ${D.GRADE_BAND_LABELS[D.gradeBandFromClassroom(md.form.name)] ?? ""}</p>` : ""}
        ${md.editing ? `<p class="mt-1 text-[10px] text-amber-700">💡 การเปลี่ยนชื่อจะบันทึกชื่อเดิมไว้ในประวัติอัตโนมัติ</p>` : ""}`)}
      <div class="grid grid-cols-2 gap-3">
        ${field("รหัสห้อง", `<input id="rm-code" class="cell-input" value="${esc(md.form.room_code)}" placeholder="เช่น R-101">`)}
        ${field("ประเภท", `<select id="rm-type" class="cell-input">
          ${D.ROOM_TYPES.map((t) => `<option value="${t}" ${md.form.room_type === t ? "selected" : ""}>${D.ROOM_TYPE_LABELS[t]}</option>`).join("")}</select>`)}
        ${field("อาคาร (ไม่บังคับ)", `<input id="rm-building" class="cell-input" value="${esc(md.form.building)}" placeholder="เช่น อาคาร 1">`)}
        ${field("ชั้น (ไม่บังคับ)", `<input id="rm-floor" class="cell-input" value="${esc(md.form.floor)}" placeholder="เช่น 2">`)}
        ${field("ช่วงชั้น", `<select id="rm-band" class="cell-input">
          <option value="">— ไม่ระบุ —</option>
          ${Object.entries(D.GRADE_BAND_LABELS).map(([k, v]) => `<option value="${k}" ${md.form.band === k ? "selected" : ""}>${v}</option>`).join("")}</select>`)}
        ${field("ระดับชั้น", `<select id="rm-level" class="cell-input">
          <option value="">— ไม่ระบุ —</option>
          ${D.GRADE_LEVEL_OPTIONS.map((o) => `<option value="${o.level}" ${md.form.grade_level === o.level ? "selected" : ""}>${o.label}</option>`).join("")}</select>`)}
      </div>
      ${field("ป้ายกำกับ / โครงการพิเศษ (Tags)", tagInputHtml("rm-tags", md.form.tags, "พิมพ์แล้วกด Enter — เช่น MEP, EP, Gifted"))}
      ${md.editing ? `<label class="flex items-center gap-2 text-xs"><input type="checkbox" id="rm-active" ${md.form.is_active ? "checked" : ""}> ใช้งานอยู่</label>` : ""}
      ${md.editing && (r?.previous_names?.length) ? `<div class="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] text-amber-800">
        🕒 ชื่อเดิม: ${r.previous_names.map((p) => `${esc(p.name)}${p.academic_year ? ` (เปลี่ยนในปี ${p.academic_year}/${p.term})` : ""}`).join(" · ")}</div>` : ""}
      ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
      ${md.saved ? `<div class="notice-ok" role="status">✓ บันทึกแล้ว</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-primary" ${md.saving || md.saved ? "disabled" : ""} onclick="App.saveRoom()">
          ${md.saving ? "กำลังบันทึก…" : md.editing ? "💾 บันทึก" : "เพิ่มห้อง"}</button>
      </div></div></div>`;
  $("#rm-name", m).addEventListener("input", (e) => {
    md.form.name = e.target.value;
    const lv = D.gradeLevelFromRoomName(md.form.name);
    if (lv && md.form.room_type === "homeroom") {
      md.form.grade_level = lv; md.form.band = D.gradeBandFromClassroom(md.form.name);
    }
  });
  $("#rm-code", m).addEventListener("input", (e) => (md.form.room_code = e.target.value));
  $("#rm-type", m).addEventListener("change", (e) => (md.form.room_type = e.target.value));
  $("#rm-building", m).addEventListener("input", (e) => (md.form.building = e.target.value));
  $("#rm-floor", m).addEventListener("input", (e) => (md.form.floor = e.target.value));
  $("#rm-band", m).addEventListener("change", (e) => (md.form.band = e.target.value || null));
  $("#rm-level", m).addEventListener("change", (e) => (md.form.grade_level = e.target.value ? +e.target.value : null));
  $("#rm-active", m)?.addEventListener("change", (e) => (md.form.is_active = e.target.checked));
}
App.saveRoom = async () => {
  const md = state.modal;
  const name = md.form.name.trim();
  if (!name) { md.error = "กรุณาระบุชื่อห้อง"; renderOverlay(); return; }
  md.saving = true; md.error = null; renderOverlay();
  const payload = {
    name, room_code: md.form.room_code.trim() || null, room_type: md.form.room_type,
    band: md.form.band || null,
    grade_level: md.form.grade_level || null,
    building: md.form.building.trim() || null,
    floor: md.form.floor.trim() || null,
    tags: (md.form.tags ?? []).filter(Boolean),
    is_active: md.form.is_active,
    academic_year: state.year, term: state.term,
  };
  try {
    if (md.editing) await api.updateRoom(state.editingRoom.id, payload);
    else await api.createRoom(payload);
    md.saving = false; md.saved = true; renderOverlay();
    setTimeout(() => { App.closeOverlay(); loadRooms(); }, 400);
  } catch (e) {
    md.saving = false; md.error = e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ — ลองอีกครั้ง"; renderOverlay();
  }
};

// ── Room bulk import (v2.5 — Excel file / quick text paste) ──────────────
App.toggleRoomAddMenu = (e) => {
  e?.stopPropagation();
  state.roomAddMenuOpen = !state.roomAddMenuOpen;
  renderRooms();
};
App.toggleRoomExportSub = (e) => {
  e?.stopPropagation(); state.roomExportOpen = !state.roomExportOpen; renderRooms();
};
App.closeRoomMenu = () => {
  state.roomAddMenuOpen = false; state.roomExportOpen = false; renderRooms();
};
App.exportRooms = (mode) => {
  App.closeRoomMenu();
  const list = mode === "filtered" ? filteredRooms() : state.rooms;
  const aoa = [["ชื่อห้อง", "รหัสห้อง", "ประเภท", "อาคาร", "ชั้น"],
    ...list.map((r) => [r.name, r.room_code ?? "",
      D.ROOM_TYPE_LABELS[r.room_type] ?? r.room_type, r.building ?? "", r.floor ?? ""])];
  downloadAoa(aoa, "rooms_export.xlsx");
};

/** split parsed room rows → accepted / invalid / duplicates (registry + in-file). */
function splitRoomRows(rows) {
  const accepted = [], invalid = [], dups = [];
  rows.forEach((r) => {
    if (!r.name) { invalid.push({ row: r, errs: ["ไม่มีชื่อห้อง"] }); r._bad = true; return; }
    if (D.roomByName(r.name)) { r._dup = "ซ้ำในทะเบียน"; dups.push(r); return; }
    if (accepted.some((a) => a.name.trim().toLowerCase() === r.name.trim().toLowerCase())) {
      r._dup = "ซ้ำในรายการ"; dups.push(r); return;
    }
    accepted.push(r);
  });
  return { accepted, invalid, dups };
}

function openRoomImport(rows, source) {
  const { accepted, invalid, dups } = splitRoomRows(rows);
  state.drawer = null;
  state.modal = { type: "room-import", source, parsed: rows, accepted, invalid, dups,
    text: "", working: false, done: null, error: null };
  renderOverlay();
}

App.openRoomPaste = () => {
  state.drawer = null;
  state.roomAddMenuOpen = false;
  state.modal = { type: "room-import", source: "paste", parsed: [], accepted: [],
    invalid: [], dups: [], text: "", working: false, done: null, error: null };
  renderOverlay();
};

App.pickRoomImportFile = (e) => {
  e?.stopPropagation();
  state.roomAddMenuOpen = false; renderRooms();
  const inp = document.createElement("input");
  inp.type = "file"; inp.accept = ".xlsx,.xls,.csv,.tsv,.txt";
  inp.onchange = async (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    let rows = [];
    try {
      if (/\.(xlsx|xls)$/i.test(file.name) && window.XLSX) {
        const wb = XLSX.read(await file.arrayBuffer(), { type: "array" });
        const ws = wb.Sheets[wb.SheetNames[0]];
        rows = D.parseRoomAoa(XLSX.utils.sheet_to_json(ws, { header: 1 }));
      } else {
        rows = D.parseRoomCsv(await file.text());
      }
    } catch { state.roomError = "อ่านไฟล์ไม่สำเร็จ"; renderRooms(); return; }
    if (!rows.length) {
      state.roomError = "ไม่พบแถวข้อมูลห้องในไฟล์ — ดาวน์โหลดเทมเพลตเพื่อดูหัวตารางที่ถูกต้อง";
      renderRooms(); return;
    }
    openRoomImport(rows, "file");
  };
  inp.click();
};

App.downloadRoomTemplate = () => {
  if (window.XLSX) {
    const wb = XLSX.utils.aoa_to_workbook(D.roomTemplateAoa());
    XLSX.writeFile(wb, "room_template.xlsx");
  } else {
    const tsv = D.roomTemplateAoa().map((r) => r.join("\t")).join("\n");
    const blob = new Blob(["﻿" + tsv], { type: "text/tab-separated-values;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "room_template.tsv"; a.click();
    URL.revokeObjectURL(a.href);
  }
};

App.roomPasteInput = (e) => {
  const md = state.modal;
  md.text = e.target.value;
  const rows = D.parseRoomCsv(md.text);
  const { accepted, invalid, dups } = splitRoomRows(rows);
  md.parsed = rows; md.accepted = accepted; md.invalid = invalid; md.dups = dups;
  const pv = $("#ri-preview");
  if (pv) pv.innerHTML = roomImportPreviewHtml(md);
};

/** summary + row list + actions for the import modal (re-rendered on paste). */
function roomImportPreviewHtml(md) {
  return `
    <div class="grid grid-cols-4 gap-2 text-center text-sm">
      <div class="rounded-md border p-2"><div class="text-xl font-bold text-green-700">${md.accepted.length}</div>จะเพิ่ม</div>
      <div class="rounded-md border p-2"><div class="text-xl font-bold text-red-600">${md.invalid.length}</div>ไม่มีชื่อ</div>
      <div class="rounded-md border p-2"><div class="text-xl font-bold text-amber-700">${md.dups.length}</div>ซ้ำ</div>
      <div class="rounded-md border p-2"><div class="text-xl font-bold">${state.rooms.length}</div>ในทะเบียน</div>
    </div>
    ${md.parsed.length ? `<div class="max-h-56 space-y-1 overflow-y-auto text-xs">
      ${md.parsed.map((r) => `<div class="flex flex-wrap items-center gap-1.5 rounded-md border px-3 py-1.5 ${r._bad ? "border-red-200 bg-red-50" : r._dup ? "border-amber-200 bg-amber-50" : ""}">
        <span class="font-medium">${esc(r.name || "(ไม่มีชื่อ)")}</span>
        ${r.room_code ? `<span class="font-mono text-[10px] text-muted-foreground">${esc(r.room_code)}</span>` : ""}
        ${r.room_type ? badge(D.ROOM_TYPE_LABELS[r.room_type] ?? r.room_type, ROOM_TYPE_BADGE[r.room_type] ?? "badge-outline") : ""}
        ${r.band ? badge(D.GRADE_BAND_LABELS[r.band], "badge-outline") : ""}
        ${r.grade_level ? badge(D.gradeLevelLabel(r.grade_level), "badge-outline") : ""}
        ${(r.building || r.floor) ? `<span class="text-muted-foreground">🏢 ${esc(r.building ?? "—")} · ชั้น ${esc(r.floor ?? "—")}</span>` : ""}
        ${r._dup ? `<span class="badge-amber">${esc(r._dup)}</span>` : ""}
      </div>`).join("")}
    </div>` : `<p class="text-xs text-muted-foreground">ยังไม่มีข้อมูล — วางรายชื่อห้อง หรือเลือกไฟล์จากเมนูด้านบน</p>`}
    ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
    ${md.done ? `<div class="notice-ok text-xs">✓ นำเข้าแล้ว — เพิ่ม ${md.done.created.length} ห้อง${md.done.skipped.length ? ` · ข้าม ${md.done.skipped.length} ห้องซ้ำ` : ""}${md.done.errors.length ? ` · ${md.done.errors.length} แถวผิดพลาด` : ""}</div>` : ""}
    <div class="flex justify-end gap-2">
      <button class="btn-outline" onclick="App.closeOverlay()">ปิด</button>
      <button class="btn-primary" ${!md.accepted.length || md.working || md.done ? "disabled" : ""} onclick="App.confirmRoomImport()">
        ${md.working ? "กำลังนำเข้า…" : `เพิ่ม ${md.accepted.length} ห้อง`}</button>
    </div>`;
}

function renderRoomImportModal(m) {
  const md = state.modal;
  const isPaste = md.source === "paste";
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-xl p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">นำเข้าห้องเป็นกลุ่ม</h2>
        <p class="text-xs text-muted-foreground">ระบบแปลงชื่อห้องอัตโนมัติ (เช่น ป.4/1 → ห้องเรียนประจำชั้น · ป.4 · ประถมศึกษาตอนปลาย) — ตรวจผลพรีวิวก่อนยืนยัน</p></div>
      ${isPaste ? `
        <div>
          <label class="mb-1 block text-xs font-medium">วางรายชื่อห้อง — ทีละบรรทัด (รูปแบบ: ชื่อห้อง[, อาคาร, ชั้น] หรือตามเทมเพลต)</label>
          <textarea id="ri-text" class="cell-input h-36 font-mono text-xs" placeholder="ป.1/1, อาคาร 1, ชั้น 1&#10;ป.1/2, อาคาร 1, ชั้น 1&#10;ห้องคอมพิวเตอร์ 1, อาคาร 2, ชั้น 3">${esc(md.text)}</textarea>
        </div>` : ""}
      <div class="flex items-center gap-2">
        <button class="btn-outline h-7 px-2 text-xs" onclick="App.downloadRoomTemplate()">⬇ ดาวน์โหลดเทมเพลต</button>
        <span class="text-[10px] text-muted-foreground">หัวตาราง: ชื่อห้อง · รหัสห้อง · ประเภท · อาคาร · ชั้น</span>
      </div>
      <div id="ri-preview" class="space-y-3">${roomImportPreviewHtml(md)}</div>
    </div></div>`;
  if (isPaste) {
    const ta = $("#ri-text", m);
    ta?.addEventListener("input", App.roomPasteInput);
    ta?.focus?.();
  }
}

App.confirmRoomImport = async () => {
  const md = state.modal;
  md.working = true; md.error = null;
  const pv = $("#ri-preview"); if (pv) pv.innerHTML = roomImportPreviewHtml(md);
  try {
    const res = await api.bulkCreateRooms({ items: md.accepted.map((r) => ({
      name: r.name, room_code: r.room_code, room_type: r.room_type,
      band: r.band, grade_level: r.grade_level, building: r.building, floor: r.floor,
    })) });
    md.working = false; md.done = res.data;
    const pv2 = $("#ri-preview"); if (pv2) pv2.innerHTML = roomImportPreviewHtml(md);
    state.roomNotice = `นำเข้าแล้ว — เพิ่ม ${md.done.created.length} ห้อง` +
      (md.done.skipped.length ? ` · ข้าม ${md.done.skipped.length} ห้องซ้ำ` : "") +
      (md.done.errors.length ? ` · ${md.done.errors.length} แถวผิดพลาด` : "");
    loadRooms();
    setTimeout(() => { if (state.modal?.type === "room-import") App.closeOverlay(); }, 1200);
  } catch (e) {
    md.working = false; md.error = e?.response?.data?.detail ?? "นำเข้าไม่สำเร็จ";
    const pv2 = $("#ri-preview"); if (pv2) pv2.innerHTML = roomImportPreviewHtml(md);
  }
};

// ── add-menu toggles (subjects / activities — rooms already has one) ──────
App.toggleSubjectAddMenu = (e) => {
  e?.stopPropagation(); state.subjectAddMenuOpen = !state.subjectAddMenuOpen; renderSubjects();
};
App.toggleSubjectExportSub = (e) => {
  e?.stopPropagation(); state.subjectExportOpen = !state.subjectExportOpen; renderSubjects();
};
App.closeSubjectMenu = () => {
  state.subjectAddMenuOpen = false; state.subjectExportOpen = false; renderSubjects();
};
App.exportSubjects = (mode) => {
  App.closeSubjectMenu();
  const list = mode === "filtered" ? filteredSubjects() : state.subjects;
  const aoa = [["ชื่อวิชา", "รหัสวิชา", "กลุ่มสาระ", "ระดับชั้น", "ครูผู้สอน"],
    ...list.map((s) => [s.name, s.subject_code ?? "", s.subject_area ?? "",
      (s.grade_levels ?? []).map(D.gradeLevelLabel).join(","), (s.teachers ?? []).join(",")])];
  downloadAoa(aoa, "subjects_export.xlsx");
};
App.toggleActivityAddMenu = (e) => {
  e?.stopPropagation(); state.activityAddMenuOpen = !state.activityAddMenuOpen; renderActivities();
};
App.toggleActivityExportSub = (e) => {
  e?.stopPropagation(); state.activityExportOpen = !state.activityExportOpen; renderActivities();
};
App.closeActivityMenu = () => {
  state.activityAddMenuOpen = false; state.activityExportOpen = false; renderActivities();
};
App.exportActivities = (mode) => {
  App.closeActivityMenu();
  const list = mode === "filtered" ? filteredActivities() : state.activities;
  const teacherName = (id) => DB().teachers.find((t) => t.id === id)?.full_name ?? id;
  const aoa = [["ชื่อกิจกรรม", "ช่วงชั้น/ห้อง", "วัน", "คาบ", "จำนวนคาบ", "ครูผู้สอน (คั่นด้วยเครื่องหมายจุลภาค)", "ตรึงคาบ"],
    ...list.map((a) => [a.name, D.GRADE_BAND_FULL_LABELS[a.band] ?? "", D.dayLabel(a.day),
      (a.periods ?? []).join(","), a.periods_count ?? (a.periods ?? []).length,
      (a.teacher_ids ?? []).map(teacherName).join(","), a.fixed_periods ? "True" : "False"])];
  downloadAoa(aoa, "activities_export.xlsx");
};

// ── subject bulk import (subject-import modal — mirrors room import) ──────
function splitSubjectRows(rows) {
  const accepted = [], invalid = [], dups = [];
  const key = (name, lvls) => `${name.trim().toLowerCase()}|${[...(lvls ?? [])].sort((a, b) => a - b).join(",")}`;
  const existing = new Set(state.subjects.map((s) => key(s.name, s.grade_levels)));
  const existingCodes = new Set(state.subjects.map((s) => (s.subject_code ?? "").toLowerCase()).filter(Boolean));
  const seen = new Set();
  rows.forEach((r) => {
    if (!r.name?.trim()) { r._bad = "ไม่มีชื่อวิชา"; invalid.push(r); return; }
    const k = key(r.name, r.grade_levels);
    if (seen.has(k)) { r._dup = "ซ้ำในไฟล์"; dups.push(r); return; }
    seen.add(k);
    if ((r.subject_code && existingCodes.has(r.subject_code.toLowerCase())) || existing.has(k)) {
      r._dup = "ซ้ำในทะเบียน"; dups.push(r); return;
    }
    accepted.push(r);
  });
  return { accepted, invalid, dups };
}

function openSubjectImport(rows, source) {
  const { accepted, invalid, dups } = splitSubjectRows(rows);
  state.modal = { type: "subject-import", source, parsed: rows, accepted,
    invalid, dups, text: "", working: false, done: null, error: null };
  renderOverlay();
}

App.openSubjectPaste = () => {
  state.drawer = null; state.subjectAddMenuOpen = false;
  openSubjectImport([], "paste");
};

App.pickSubjectFile = (e) => {
  e?.stopPropagation();
  state.subjectAddMenuOpen = false; renderSubjects();
  const inp = document.createElement("input");
  inp.type = "file"; inp.accept = ".xlsx,.xls,.csv,.tsv,.txt";
  inp.onchange = async (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    let rows = [];
    try {
      if (/\.(xlsx|xls)$/i.test(file.name) && window.XLSX) {
        const wb = XLSX.read(await file.arrayBuffer(), { type: "array" });
        const ws = wb.Sheets[wb.SheetNames[0]];
        rows = D.parseSubjectAoa(XLSX.utils.sheet_to_json(ws, { header: 1 }));
      } else {
        rows = D.parseSubjectCsv(await file.text());
      }
    } catch { state.subjectError = "อ่านไฟล์ไม่สำเร็จ"; renderSubjects(); return; }
    if (!rows.length) { state.subjectError = "ไม่พบแถวข้อมูลวิชาในไฟล์ — ดาวน์โหลดเทมเพลตเพื่อดูหัวตารางที่ถูกต้อง"; renderSubjects(); return; }
    openSubjectImport(rows, "file");
  };
  inp.click();
};

App.downloadSubjectTemplate = () => {
  if (window.XLSX) {
    const wb = XLSX.utils.aoa_to_workbook(D.subjectTemplateAoa());
    XLSX.writeFile(wb, "subject_template.xlsx");
  } else {
    const tsv = D.subjectTemplateAoa().map((r) => r.join("\t")).join("\n");
    const blob = new Blob(["﻿" + tsv], { type: "text/tab-separated-values;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "subject_template.tsv"; a.click();
    URL.revokeObjectURL(a.href);
  }
};

App.subjectPasteInput = (e) => {
  const md = state.modal;
  md.text = e.target.value;
  const rows = D.parseSubjectCsv(md.text);
  const { accepted, invalid, dups } = splitSubjectRows(rows);
  md.parsed = rows; md.accepted = accepted; md.invalid = invalid; md.dups = dups;
  const pv = $("#si-preview");
  if (pv) pv.innerHTML = subjectImportPreviewHtml(md);
};

function subjectImportPreviewHtml(md) {
  return `
    <div class="grid grid-cols-4 gap-2 text-center text-sm">
      <div class="rounded-md border p-2"><div class="text-xl font-bold text-green-700">${md.accepted.length}</div>จะเพิ่ม</div>
      <div class="rounded-md border p-2"><div class="text-xl font-bold text-red-600">${md.invalid.length}</div>ไม่มีชื่อ</div>
      <div class="rounded-md border p-2"><div class="text-xl font-bold text-amber-700">${md.dups.length}</div>ซ้ำ</div>
      <div class="rounded-md border p-2"><div class="text-xl font-bold">${state.subjects.length}</div>ในคลัง</div>
    </div>
    ${md.parsed.length ? `<div class="max-h-56 space-y-1 overflow-y-auto text-xs">
      ${md.parsed.map((r) => `<div class="flex flex-wrap items-center gap-1.5 rounded-md border px-3 py-1.5 ${r._bad ? "border-red-200 bg-red-50" : r._dup ? "border-amber-200 bg-amber-50" : ""}">
        <span class="font-medium">${esc(r.name || "(ไม่มีชื่อ)")}</span>
        ${r.subject_code ? `<span class="code-chip">${esc(r.subject_code)}</span>` : ""}
        ${r.subject_area ? badge(r.subject_area, "badge-outline") : ""}
        ${(r.grade_levels ?? []).length ? badge((r.grade_levels).map(D.gradeLevelLabel).join(", "), "badge-outline") : ""}
        ${(r.teacher_names ?? []).length ? `<span class="text-muted-foreground">${r.teacher_names.length} ครู</span>` : ""}
        ${r._dup ? `<span class="badge-amber">${esc(r._dup)}</span>` : ""}
      </div>`).join("")}
    </div>` : `<p class="text-xs text-muted-foreground">ยังไม่มีข้อมูล — วางรายการวิชา หรือเลือกไฟล์จากเมนูด้านบน</p>`}
    ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
    ${md.done ? `<div class="notice-ok text-xs">✓ นำเข้าแล้ว — เพิ่ม ${md.done.created.length} วิชา${md.done.skipped.length ? ` · ข้าม ${md.done.skipped.length} ซ้ำ` : ""}${md.done.errors.length ? ` · ${md.done.errors.length} แถวผิดพลาด` : ""}${md.done.warnings?.length ? ` · ${md.done.warnings.length} คำเตือน (ครูไม่พบในทะเบียน)` : ""}</div>` : ""}
    <div class="flex justify-end gap-2">
      <button class="btn-outline" onclick="App.closeOverlay()">ปิด</button>
      <button class="btn-primary" ${!md.accepted.length || md.working || md.done ? "disabled" : ""} onclick="App.confirmSubjectImport()">
        ${md.working ? "กำลังนำเข้า…" : `เพิ่ม ${md.accepted.length} วิชา`}</button>
    </div>`;
}

function renderSubjectImportModal(m) {
  const md = state.modal;
  const isPaste = md.source === "paste";
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-xl p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">นำเข้าวิชาเป็นกลุ่ม</h2>
        <p class="text-xs text-muted-foreground">ระบบแปลง ระดับชั้น/กลุ่มสาระ/ครูผู้สอน อัตโนมัติ — ตรวจผลพรีวิวก่อนยืนยัน</p></div>
      ${isPaste ? `
        <div>
          <label class="mb-1 block text-xs font-medium">วางรายการวิชา — ทีละบรรทัด (รูปแบบ: ชื่อวิชา[, รหัสวิชา, กลุ่มสาระ, ระดับชั้น, ครูผู้สอน] หรือตามเทมเพลต)</label>
          <textarea id="si-text" class="cell-input h-36 font-mono text-xs" placeholder="คณิตศาสตร์, ค11101, คณิตศาสตร์, ป.1, อ.สมชาย ใจดี&#10;วิทยาศาสตร์, ว11101, วิทยาศาสตร์และเทคโนโลยี, ป.1-3, อ.มาลี บุญชู">${esc(md.text)}</textarea>
        </div>` : ""}
      <div class="flex items-center gap-2">
        <button class="btn-outline h-7 px-2 text-xs" onclick="App.downloadSubjectTemplate()">⬇ ดาวน์โหลดเทมเพลต</button>
        <span class="text-[10px] text-muted-foreground">หัวตาราง: ชื่อวิชา · รหัสวิชา · กลุ่มสาระ · ระดับชั้น · ครูผู้สอน</span>
      </div>
      <div id="si-preview" class="space-y-3">${subjectImportPreviewHtml(md)}</div>
    </div></div>`;
  if (isPaste) {
    const ta = $("#si-text", m);
    ta?.addEventListener("input", App.subjectPasteInput);
    ta?.focus?.();
  }
}

App.confirmSubjectImport = async () => {
  const md = state.modal;
  md.working = true; md.error = null;
  const pv = $("#si-preview"); if (pv) pv.innerHTML = subjectImportPreviewHtml(md);
  try {
    const res = await api.bulkCreateSubjects({ items: md.accepted.map((r) => ({
      name: r.name, subject_code: r.subject_code, subject_area: r.subject_area,
      grade_levels: r.grade_levels, teacher_names: r.teacher_names,
    })) });
    md.working = false; md.done = res.data;
    const pv2 = $("#si-preview"); if (pv2) pv2.innerHTML = subjectImportPreviewHtml(md);
    state.subjectNotice = `นำเข้าแล้ว — เพิ่ม ${md.done.created.length} วิชา` +
      (md.done.skipped.length ? ` · ข้าม ${md.done.skipped.length} ซ้ำ` : "") +
      (md.done.errors.length ? ` · ${md.done.errors.length} แถวผิดพลาด` : "");
    loadSubjects();
    setTimeout(() => { if (state.modal?.type === "subject-import") App.closeOverlay(); }, 1200);
  } catch (e) {
    md.working = false; md.error = e?.response?.data?.detail ?? "นำเข้าไม่สำเร็จ";
    const pv2 = $("#si-preview"); if (pv2) pv2.innerHTML = subjectImportPreviewHtml(md);
  }
};

// ══════════════════════════ SUBJECTS SECTION ══════════════════════════════
async function loadSubjects() {
  state.subjectsLoading = true; renderSubjects();
  try {
    const [sub, tr] = await Promise.all([api.getSubjects(), api.getStaffTeachers({})]);
    state.subjects = state.school_id === "sch-1" ? sub.data.subjects : [];
    state.subjectTeachers = state.school_id === "sch-1" ? tr.data.items.filter((t) => t.is_active) : [];
    state.subjectError = null;
  } catch (e) { state.subjectError = e?.response?.data?.detail ?? "โหลดทะเบียนวิชาไม่สำเร็จ"; }
  state.subjectsLoading = false; renderSubjects();
}

/** band chips derived from a subject's grade_levels (ป.1-3→ต้น, ป.4-6→ปลาย…). */
function bandsOfSubject(s) {
  const bands = new Set((s.grade_levels ?? []).map((lv) =>
    lv >= 1 && lv <= 3 ? "primary_low" : lv >= 4 && lv <= 6 ? "primary_high"
    : lv >= 7 && lv <= 9 ? "lower_secondary" : lv >= 10 && lv <= 12 ? "upper_secondary" : null)
    .filter(Boolean));
  return [...bands];
}

/** shared filtered-subjects list — used by renderSubjects + export "เฉพาะที่แสดง". */
function filteredSubjects() {
  const q = state.subjectSearch.trim().toLowerCase();
  return state.subjects.filter((s) =>
    (!state.subjectTagSel.length || (s.tags ?? []).some((t) => state.subjectTagSel.includes(t))) &&
    (!q || s.name.toLowerCase().includes(q) || (s.subject_code ?? "").toLowerCase().includes(q) ||
      (s.subject_area ?? "").toLowerCase().includes(q) ||
      (s.tags ?? []).some((t) => t.toLowerCase().includes(q))));
}

function renderSubjects() {
  const el = $("#view-subjects");
  if (el.classList.contains("hidden")) return;
  const q = state.subjectSearch.trim().toLowerCase();
  const filtered = filteredSubjects();

  // ── area pills — counts from the full registry ──────────────────────────
  const AREAS = [...D.SUBJECT_AREAS_TH, "กิจกรรมพัฒนาผู้เรียน"];
  const areaOf = (s) => AREAS.includes(s.subject_area) ? s.subject_area : "อื่นๆ";
  const areaCount = {};
  state.subjects.forEach((s) => { const a = areaOf(s); areaCount[a] = (areaCount[a] ?? 0) + 1; });
  const byName = new Map();
  state.subjects.forEach((s) => {
    const k = s.name.trim().toLowerCase();
    byName.set(k, (byName.get(k) ?? 0) + 1);
  });
  const af = state.subjectAreaFilter;
  const pill = (key, label, n) =>
    `<button class="pill-sm ${af === key ? "pill-active" : ""}"
      onclick="App.setSubjectAreaFilter('${key.replace(/'/g, "\\'")}')">${esc(label)} <span class="pill-count">${n}</span></button>`;
  // tag multi-checkbox dropdown (v3 — OR filter; outside scroll area to avoid clipping)
  const sTagCount = {};
  state.subjects.forEach((s) => (s.tags ?? []).forEach((t) => { sTagCount[t] = (sTagCount[t] ?? 0) + 1; }));
  const sViewTags = Object.keys(sTagCount).sort((a, b) => a.localeCompare(b, "th"));
  const sSel = state.subjectTagSel;
  const sSelMatch = sSel.length
    ? state.subjects.filter((s) => (s.tags ?? []).some((t) => sSel.includes(t))).length : 0;
  const tagDd = sViewTags.length ? `<div class="relative flex items-center gap-0.5">
      <button class="pill-sm ${sSel.length ? "pill-active" : ""}"
        title="กรองตามแท็กโครงการพิเศษ" onclick="App.toggleSubjectTagMenu(event)">
        🏷️ ${sSel.length ? `โครงการ: ${esc(sSel.join(", "))}` : "โครงการพิเศษ"} ▾
        ${sSel.length ? `<span class="pill-count">${sSelMatch} วิชา</span>` : ""}
      </button>
      ${sSel.length ? `<button class="pill-clear" title="เคลียร์ตัวกรองโครงการ"
        onclick="App.clearSubjectTags(event)">✕</button>` : ""}
      ${state.subjectTagMenuOpen ? `<div class="tag-dd" onclick="event.stopPropagation()">
        ${sViewTags.map((t) => `<label class="tag-dd-item">
          <input type="checkbox" data-tag="${esc(t)}" ${sSel.includes(t) ? "checked" : ""}
            onchange="App.toggleSubjectTag(this.dataset.tag)">
          <span class="truncate">${esc(t)}</span>
          <span class="ml-auto text-[10px] text-muted-foreground">${sTagCount[t]}</span>
        </label>`).join("")}
      </div>` : ""}
    </div>` : "";

  const sgm = state.subjectGroupBy;
  const SUBJ_MODES = [["area", "กลุ่มสาระ"], ["tag", "โครงการ"]];
  const pillRow = `<div class="mb-3 flex items-center gap-2 rounded-lg border border-slate-200 bg-white p-2.5">
    <div class="flex shrink-0 items-center gap-0.5 rounded-md bg-slate-100 p-0.5" title="เลือกมุมมองการจัดกลุ่ม">
      ${SUBJ_MODES.map(([v, l]) =>
        `<button class="seg ${sgm === v ? "seg-active" : ""}" aria-pressed="${sgm === v}" onclick="App.setSubjectGroupBy('${v}')">${l}</button>`).join("")}
    </div>
    <div class="flex min-w-0 flex-1 flex-wrap items-center gap-1.5">
      ${pill("", "ทั้งหมด", state.subjects.length)}
      ${AREAS.filter((a) => (areaCount[a] ?? 0) > 0)
        .map((a) => pill(a, SUBJECT_AREA_SHORT[a] ?? a, areaCount[a])).join("")}
    </div>
    ${tagDd}
    <div class="ml-auto flex shrink-0 items-center gap-1.5">
      <button class="pill-sm" onclick="App.toggleAllSubjectAreas()"
        title="พับ/กางกลุ่มทั้งหมดพร้อมกัน">${state.expandedSubjectAreas.__all === false ? "⇅ กางทั้งหมด" : "⇅ พับทั้งหมด"}</button>
      <input id="subject-search" class="h-7 w-56 rounded-md border bg-transparent px-2 text-xs"
        aria-label="ค้นหาวิชา/รหัส/กลุ่มสาระ" placeholder="ค้นหาวิชา/รหัส/กลุ่มสาระ" value="${esc(state.subjectSearch)}">
    </div>
  </div>`;

  // ── compact row — 6 cols per the rooms pattern ──────────────────────────
  const row = (s) => {
    const sameName = (byName.get(s.name.trim().toLowerCase()) ?? 0) > 1;
    const levels = (s.grade_levels ?? []).map(D.gradeLevelLabel).join(", ");
    const bands = bandsOfSubject(s).map((b) => D.GRADE_BAND_LABELS[b]).join(",");
    const gradeTxt = levels ? `${levels}${bands ? ` (${bands})` : ""}` : "ทุกชั้น";
    return `<div class="room-row subj-row-grid ${s.is_active ? "" : "opacity-60"}">
      <span>${s.subject_code ? `<span class="code-chip">${esc(s.subject_code)}</span>` : ""}</span>
      <span class="flex min-w-0 items-center gap-1.5">
        <span class="truncate font-medium">${esc(s.name)}</span>
        ${s.auto_created ? `<span class="badge-amber" title="สร้างอัตโนมัติจากการนำเข้า — ตรวจสอบและแก้ไขให้สมบูรณ์">✨</span>` : ""}
        ${sameName ? badge("หลายชั้น", "badge-outline") : ""}
        ${(s.tags ?? []).map((t) => `<span class="badge-tag">🏷️ ${esc(t)}</span>`).join("")}
        ${s.is_active ? "" : badge("ปิดใช้งาน", "badge-destructive")}
      </span>
      <span class="truncate text-sm">${esc(gradeTxt)}</span>
      <span class="flex min-w-0 flex-wrap gap-1">
        ${s.teachers.length ? s.teachers.slice(0, 3).map((t) =>
          badge(`${t.teacher_code ?? "?"} · ${t.first_name}`, "badge-outline")).join("")
          : `<span class="text-[10px] text-muted-foreground">ยังไม่มีครูประจำวิชา</span>`}
        ${s.teachers.length > 3 ? badge(`+${s.teachers.length - 3}`, "badge-outline") : ""}
      </span>
      <span class="${s.card_count > 0 ? "badge-secondary" : "badge-outline"}"
        title="จำนวนการ์ดวิชาในหน้าคอร์สที่เชื่อมกับวิชานี้">${s.card_count > 0 ? `ใช้ใน ${s.card_count} การ์ด` : "ยังไม่มีการ์ด"}</span>
      <span class="flex items-center justify-end gap-1">
        <button class="btn-ghost" title="แก้ไข" onclick="App.openSubject('${s.id}')">✎</button>
        <button class="btn-ghost text-destructive" title="ลบ (soft-delete)" onclick="App.deleteSubject('${s.id}')">🗑</button>
      </span>
    </div>`;
  };
  const headRow = `<div class="room-row-head subj-row-grid">
    <span>รหัสวิชา</span><span>ชื่อวิชา</span><span>ระดับชั้น (ช่วงชั้น)</span>
    <span>ครูผู้สอน</span><span>การใช้งาน</span><span class="text-right">จัดการ</span>
  </div>`;

  // ── accordion groups: subject_area (default) | tag lens (v3) ────────────
  const filtering = !!q || !!af || sSel.length > 0;
  const groupShell = (key, label, list, countBadge = "badge-secondary") => {
    const open = filtering ? true : state.expandedSubjectAreas[key] !== false; // default open
    return `<div class="rounded-md border bg-card">
      <button class="flex w-full items-center gap-2 px-3 py-2 text-base font-medium hover:bg-muted/50"
        aria-expanded="${open ? "true" : "false"}"
        onclick="App.toggleSubjectArea('${key.replace(/'/g, "\\'")}')">
        ${open ? "▾" : "▸"} ${esc(label)} ${badge(`${list.length} วิชา`, countBadge)}
      </button>
      ${open ? `<div class="room-table-wrap border-t">${headRow}${list.map(row).join("")}</div>` : ""}
    </div>`;
  };
  let groups;
  if (sgm === "tag") {
    groups = tagGroupsOf(filtered, (s) => s.tags, "กลุ่มวิชา", "วิชาปกติ (ไม่มีแท็ก)");
  } else {
    const byArea = new Map();
    filtered.forEach((s) => {
      const a = areaOf(s);
      byArea.set(a, [...(byArea.get(a) ?? []), s]);
    });
    const areaKeys = af
      ? (byArea.has(af) ? [af] : [])
      : [...AREAS.filter((a) => byArea.has(a)), ...(byArea.has("อื่นๆ") ? ["อื่นๆ"] : [])];
    groups = areaKeys.map((a) => ({ key: a, label: a, rooms: byArea.get(a), badge: "badge-secondary" }));
  }

  const list = state.subjectsLoading
    ? `<div class="flex justify-center gap-2 py-20 text-muted-foreground"><span class="spin"></span> กำลังโหลดทะเบียนวิชา…</div>`
    : !filtered.length || !groups.length
      ? `<div class="rounded-md border bg-card py-16 text-center">
        <div class="text-3xl">🎓</div>
        <p class="mt-2 text-sm text-muted-foreground">${q || af || sSel.length
          ? "ไม่พบวิชาที่ตรงกับตัวกรอง"
          : "ยังไม่มีวิชาในทะเบียน — เพิ่มเอง หรือระบบจะสร้างให้อัตโนมัติจากการนำเข้าตารางสอน"}</p></div>`
      : `<div class="space-y-2">${groups.map((g) => groupShell(g.key, g.label, g.rooms, g.badge)).join("")}</div>`;

  el.innerHTML = `
    <div class="flex flex-wrap items-center gap-3">
      <div>
        <h1 class="text-lg font-semibold">คลังวิชาเรียน <span class="badge-secondary">${state.subjects.length} วิชา</span></h1>
        <p class="text-xs text-muted-foreground">วิชาที่โรงเรียนเปิดสอน — ชื่อเดียวกันคนละชั้นแยกแถวเพื่อเก็บรหัส สพฐ. เฉพาะชั้น</p>
      </div>
      <div class="relative ml-auto">
        <button class="btn-primary" onclick="App.toggleSubjectAddMenu(event)">＋ เพิ่มวิชา ▾</button>
        ${state.subjectAddMenuOpen ? `<div class="absolute right-0 top-9 z-40 w-72 rounded-md border bg-white p-1 shadow-lg">
          <button class="menu-item" onclick="event.stopPropagation();App.closeSubjectMenu();App.openSubject(null)">＋ เพิ่มวิชาใหม่</button>
          <button class="menu-item" onclick="event.stopPropagation();App.closeSubjectMenu();App.openSubjectPaste()">📋 วางข้อมูลจาก Clipboard</button>
          <button class="menu-item" onclick="event.stopPropagation();App.closeSubjectMenu();App.pickSubjectFile(event)">📤 อัปโหลดไฟล์ Excel</button>
          <div class="my-1 border-t"></div>
          <button class="menu-item" onclick="event.stopPropagation();App.closeSubjectMenu();App.downloadSubjectTemplate()">📥 ดาวน์โหลดเทมเพลต Excel</button>
          <button class="menu-item" onclick="event.stopPropagation();App.toggleSubjectExportSub(event)">💾 ส่งออกไฟล์ Excel ${state.subjectExportOpen ? "▾" : "▸"}</button>
          ${state.subjectExportOpen ? `
            <button class="menu-item pl-8" onclick="event.stopPropagation();App.exportSubjects('all')">ส่งออกทั้งหมด (${state.subjects.length} วิชา)</button>
            <button class="menu-item pl-8" onclick="event.stopPropagation();App.exportSubjects('filtered')">ส่งออกเฉพาะที่แสดง (${filtered.length} วิชา)</button>` : ""}
        </div>` : ""}
      </div>
    </div>
    ${pillRow}
    ${state.subjectError ? `<div class="notice-err" role="alert">⚠ ${esc(state.subjectError)}</div>` : ""}
    ${list}`;
  const si = $("#subject-search");
  if (si) si.addEventListener("input", debounce((e) => { state.subjectSearch = e.target.value; state.refocusSel = "#subject-search"; renderSubjects(); }, 250));
  restoreSearchFocus("#subject-search");
}
App.setSubjectAreaFilter = (v) => { state.subjectAreaFilter = v; renderSubjects(); };
App.toggleSubjectArea = (k) => { state.expandedSubjectAreas[k] = state.expandedSubjectAreas[k] === false; renderSubjects(); };
// v3 — tag lens + tag dropdown
App.setSubjectGroupBy = (v) => {
  state.subjectGroupBy = v; state.subjectTagMenuOpen = false; renderSubjects();
};
App.toggleSubjectTagMenu = (e) => {
  e?.stopPropagation(); state.subjectTagMenuOpen = !state.subjectTagMenuOpen; renderSubjects();
};
App.toggleSubjectTag = (tag) => {
  const i = state.subjectTagSel.indexOf(tag);
  if (i >= 0) state.subjectTagSel.splice(i, 1); else state.subjectTagSel.push(tag);
  renderSubjects();
};
App.clearSubjectTags = (e) => { e?.stopPropagation(); state.subjectTagSel = []; renderSubjects(); };
// mode-aware group keys for collapse-all (area keys | tag keys)
const subjectGroupKeys = () => state.subjectGroupBy === "tag"
  ? [...tagGroupsOf(state.subjects, (s) => s.tags, "กลุ่มวิชา", "_").map((g) => g.key), "tag-__none"]
  : [...D.SUBJECT_AREAS_TH, "กิจกรรมพัฒนาผู้เรียน", "อื่นๆ"];
App.setAllSubjectAreas = (open) => {
  subjectGroupKeys().forEach((k) => { state.expandedSubjectAreas[k] = open; });
  state.expandedSubjectAreas.__all = open;
  renderSubjects();
};
App.toggleAllSubjectAreas = () => {
  const open = state.expandedSubjectAreas.__all !== false;
  App.setAllSubjectAreas(!open);
};
function subjectLabel(s) {
  const g = (s.grade_levels ?? []).map(D.gradeLevelLabel);
  return g.length ? `${s.name} (${g.join(", ")})` : s.name;
}
App.deleteSubject = async (id) => {
  const s = state.subjects.find((x) => x.id === id);
  if (!confirm(`ลบวิชา "${subjectLabel(s)}" ออกจากทะเบียน? (ลบแบบ soft-delete)`)) return;
  try { await api.deleteSubject(id); loadSubjects(); }
  catch (e) { alert(e?.response?.data?.detail ?? "ลบไม่สำเร็จ"); }
};

// ── SubjectModal ──────────────────────────────────────────────────────────
App.openSubject = (id) => {
  const s = id ? state.subjects.find((x) => x.id === id) : null;
  state.drawer = null;
  state.editingSubject = s ?? null;
  state.modal = { type: "subject", editing: !!s, form: {
    name: s?.name ?? "", subject_code: s?.subject_code ?? "", subject_area: s?.subject_area ?? "",
    grade_levels: s?.grade_levels ?? [], tags: s?.tags ?? [],
    teacher_chips: (s?.teachers ?? []).map((t) => `${t.teacher_code ?? "ไม่มีรหัส"} · ${t.first_name}`),
  }, error: null, saved: false, saving: false };
  initTag("sm-tags", state.modal.form.tags, () => D.allSubjectTags(),
    (v) => (state.modal.form.tags = v));
  initTag("sm-teachers", state.modal.form.teacher_chips,
    () => (state.subjectTeachers ?? []).map((t) => `${t.teacher_code ?? "ไม่มีรหัส"} · ${t.full_name}`),
    (v) => (state.modal.form.teacher_chips = v));
  renderOverlay();
};

function renderSubjectModal(m) {
  const md = state.modal;
  const selBands = bandsOfSubject({ grade_levels: md.form.grade_levels });
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-lg p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">${md.editing ? "แก้ไขวิชา" : "เพิ่มวิชาใหม่"}</h2>
        <p class="text-xs text-muted-foreground">วิชาใน ทะเบียนวิชาเรียน — ชื่อเดียวกันคนละชั้นให้สร้างคนละแถว (เก็บรหัส สพฐ. เฉพาะชั้น)</p></div>
      ${field("ชื่อวิชา *", `<input id="sm-name" class="cell-input" value="${esc(md.form.name)}" placeholder="เช่น คณิตศาสตร์พื้นฐาน" autofocus>`)}
      <div class="grid grid-cols-2 gap-3">
        ${field("รหัสวิชา", `<input id="sm-code" class="cell-input" value="${esc(md.form.subject_code)}" placeholder="เช่น ค11101">
          <p class="mt-1 text-[10px] text-muted-foreground">ว่าง = สร้าง SUBJ-### ให้อัตโนมัติ</p>`)}
        ${field("กลุ่มสาระ", `<input id="sm-area" class="cell-input" list="sm-area-opt" value="${esc(md.form.subject_area)}" placeholder="เช่น คณิตศาสตร์">
          <datalist id="sm-area-opt">${D.SUBJECT_AREAS_TH.map((a) => `<option value="${a}">`).join("")}</datalist>`)}
      </div>
      ${field(`ช่วงชั้นที่ใช้ (เลือกได้หลายชั้น)${selBands.length ? ` → ${selBands.map((b) => D.GRADE_BAND_LABELS[b]).join(", ")}` : ""}`,
        `<div class="flex flex-wrap gap-1.5">
        ${D.GRADE_LEVEL_OPTIONS.map((o) => `<label class="grade-chip ${md.form.grade_levels.includes(o.level) ? "on" : ""}">
          <input type="checkbox" ${md.form.grade_levels.includes(o.level) ? "checked" : ""}
            onchange="App.toggleGrade(${o.level})">${o.label}</label>`).join("")}
      </div>`)}
      ${field("ครูประจำวิชา (ทีมผู้สอน)", tagInputHtml("sm-teachers", md.form.teacher_chips, "พิมพ์ชื่อครู หรือเลือกจากรายการ"))}
      ${field("ป้ายกำกับ / โครงการพิเศษ (Tags)", tagInputHtml("sm-tags", md.form.tags, "พิมพ์แล้วกด Enter — เช่น MEP, EP, Gifted"))}
      ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
      ${md.saved ? `<div class="notice-ok" role="status">✓ บันทึกแล้ว</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-primary" ${md.saving || md.saved ? "disabled" : ""} onclick="App.saveSubject()">
          ${md.saving ? "กำลังบันทึก…" : md.editing ? "💾 บันทึก" : "เพิ่มวิชา"}</button>
      </div></div></div>`;
  $("#sm-name", m).addEventListener("input", (e) => (md.form.name = e.target.value));
  $("#sm-code", m).addEventListener("input", (e) => (md.form.subject_code = e.target.value));
  $("#sm-area", m).addEventListener("input", (e) => (md.form.subject_area = e.target.value));
}
App.toggleGrade = (level) => {
  const g = state.modal.form.grade_levels;
  const i = g.indexOf(level);
  i >= 0 ? g.splice(i, 1) : g.push(level);
  g.sort((a, b) => a - b);
  renderOverlay();
};
App.saveSubject = async () => {
  const md = state.modal;
  const name = md.form.name.trim();
  if (!name) { md.error = "กรุณาระบุชื่อวิชา"; renderOverlay(); return; }
  const teacherIds = md.form.teacher_chips
    .map((chip) => (state.subjectTeachers ?? []).find((t) =>
      `${t.teacher_code ?? "ไม่มีรหัส"} · ${t.full_name}` === chip ||
      `${t.teacher_code ?? "ไม่มีรหัส"} · ${t.first_name}` === chip)?.id)
    .filter(Boolean);
  const payload = {
    name, subject_code: md.form.subject_code.trim() || null,
    subject_area: md.form.subject_area.trim() || null,
    grade_levels: md.form.grade_levels, teacher_ids: teacherIds,
    tags: (md.form.tags ?? []).filter(Boolean),
  };
  md.saving = true; md.error = null; renderOverlay();
  try {
    if (md.editing) await api.updateSubject(state.editingSubject.id, payload);
    else await api.createSubject(payload);
    md.saving = false; md.saved = true; renderOverlay();
    setTimeout(() => { App.closeOverlay(); loadSubjects(); }, 500);
  } catch (e) {
    md.saving = false; md.error = e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ — ลองอีกครั้ง"; renderOverlay();
  }
};

// ════════════════════ SPECIAL ACTIVITIES SECTION (contract v2) ═════════════
async function loadActivities() {
  state.activitiesLoading = true; renderActivities();
  try {
    const res = await api.getSpecialActivities({
      academic_year: state.year, term: state.term, include_inactive: true });
    state.activities = state.school_id === "sch-1" ? res.data.items : [];
    state.activityError = null;
  } catch (e) { state.activityError = e?.response?.data?.detail ?? "โหลดกิจกรรมพิเศษไม่สำเร็จ"; }
  state.activitiesLoading = false; renderActivities();
}

function teacherLabel(id) {
  const t = DB().teachers.find((x) => x.id === id);
  return t ? `${t.teacher_code ?? "?"} · ${t.first_name}` : id;
}

/** shared filtered-activities list — used by renderActivities + export "เฉพาะที่แสดง". */
function filteredActivities() {
  const q = state.activitySearch.trim().toLowerCase();
  const abf = state.activityBandFilter;
  return state.activities.filter((a) =>
    (!abf || (a.band ?? "_none") === abf) &&
    (!state.activityTagSel.length || (a.tags ?? []).some((t) => state.activityTagSel.includes(t))) &&
    (!q || a.name.toLowerCase().includes(q) || (a.tags ?? []).some((t) => t.toLowerCase().includes(q))));
}

function renderActivities() {
  const el = $("#view-activities");
  if (el.classList.contains("hidden")) return;
  const q = state.activitySearch.trim().toLowerCase();
  const abf = state.activityBandFilter;
  const filtered = filteredActivities();

  const byBand = new Map();
  filtered.forEach((a) => {
    const k = a.band ?? "_none";
    byBand.set(k, [...(byBand.get(k) ?? []), a]);
  });
  const bandKeys = [...D.BAND_ORDER.filter((b) => byBand.has(b)),
    ...[...byBand.keys()].filter((k) => !D.BAND_ORDER.includes(k))];

  const row = (a) => {
    const periods = (a.periods ?? []).join(",");
    return `<div class="room-row act-row-grid ${a.is_active ? "" : "opacity-60"}">
      <span class="flex min-w-0 items-center gap-1.5">
        <span class="truncate font-medium">${esc(a.name)}</span>
        ${a.auto_created ? `<span class="badge-amber" title="สร้างอัตโนมัติจากการนำเข้าไฟล์ — ตรวจสอบวัน/คาบให้ถูกต้อง">✨</span>` : ""}
        ${a.fixed_periods ? badge("📌 ตรึงคาบ", "badge-fixed") : ""}
        ${(a.tags ?? []).map((t) => `<span class="badge-tag">🏷️ ${esc(t)}</span>`).join("")}
        ${a.is_active ? "" : badge("ปิดใช้งาน", "badge-destructive")}
      </span>
      <span class="text-sm">${a.day ? `${esc(D.dayLabel(a.day))} คาบ ${periods}` : `<span class="text-muted-foreground">—</span>`}</span>
      <span class="text-sm">${a.periods_count ?? (a.periods ?? []).length} คาบ</span>
      <span class="flex min-w-0 flex-wrap gap-1">${(a.teacher_ids ?? []).slice(0, 3).map((id) =>
        badge(esc(teacherLabel(id)), "badge-secondary")).join("")}
        ${(a.teacher_ids ?? []).length > 3 ? badge(`+${a.teacher_ids.length - 3}`, "badge-secondary") : ""}
        ${(a.teacher_ids ?? []).length ? "" : `<span class="text-[10px] text-muted-foreground">ยังไม่มีครูผู้สอน</span>`}
      </span>
      <span class="flex items-center justify-end gap-1">
        <button class="btn-ghost" title="แก้ไข" onclick="App.openActivity('${a.id}')">✎</button>
        <button class="btn-ghost text-destructive" title="ลบ" onclick="App.deleteActivity('${a.id}')">🗑</button>
      </span>
    </div>`;
  };
  const headRow = `<div class="room-row-head act-row-grid">
    <span>ชื่อกิจกรรม</span><span>วัน/คาบ</span><span>จำนวนคาบ</span>
    <span>ครูผู้สอน</span><span class="text-right">จัดการ</span>
  </div>`;

  // ── accordion groups: band (default) | tag lens (v3) — auto-expand while filtering ──
  const agm = state.activityGroupBy;
  const filtering = !!q || !!abf || state.activityTagSel.length > 0;
  const groupShell = (key, label, list, countBadge = "badge-secondary") => {
    const open = filtering ? true : state.expandedActivityBands[key] !== false; // default open
    return `<div class="rounded-md border bg-card">
      <button class="flex w-full items-center gap-2 px-3 py-2 text-base font-medium hover:bg-muted/50"
        aria-expanded="${open ? "true" : "false"}"
        onclick="App.toggleActivityBand('${key}')">
        ${open ? "▾" : "▸"} ${esc(label)}
        ${badge(`${list.length} รายการ`, countBadge)}
      </button>
      ${open ? `<div class="room-table-wrap border-t">${headRow}${list.map(row).join("")}</div>` : ""}
    </div>`;
  };
  const groups = agm === "tag"
    ? tagGroupsOf(filtered, (a) => a.tags, "กลุ่มกิจกรรม", "กิจกรรมปกติ (ไม่มีแท็ก)")
    : bandKeys.map((b) => ({
        key: b, badge: "badge-secondary",
        label: D.GRADE_BAND_LABELS[b] ?? (b === "_none" ? "ทุกช่วงชั้น" : b),
        rooms: byBand.get(b),
      }));

  // ── unified toolbar (v3) — band pills | search + collapse-all ──────────
  const actBandCount = {};
  state.activities.forEach((a) => {
    const k = a.band ?? "_none";
    actBandCount[k] = (actBandCount[k] ?? 0) + 1;
  });
  const actPill = (key, label, n) =>
    `<button class="pill-sm ${abf === key ? "pill-active" : ""}"
      onclick="App.setActivityBandFilter('${key}')">${esc(label)} <span class="pill-count">${n}</span></button>`;
  // tag multi-checkbox dropdown (v3 — OR filter; outside scroll area to avoid clipping)
  const aTagCount = {};
  state.activities.forEach((a) => (a.tags ?? []).forEach((t) => { aTagCount[t] = (aTagCount[t] ?? 0) + 1; }));
  const aViewTags = Object.keys(aTagCount).sort((a, b) => a.localeCompare(b, "th"));
  const aSel = state.activityTagSel;
  const aSelMatch = aSel.length
    ? state.activities.filter((a) => (a.tags ?? []).some((t) => aSel.includes(t))).length : 0;
  const tagDd = aViewTags.length ? `<div class="relative flex items-center gap-0.5">
      <button class="pill-sm ${aSel.length ? "pill-active" : ""}"
        title="กรองตามแท็กโครงการพิเศษ" onclick="App.toggleActivityTagMenu(event)">
        🏷️ ${aSel.length ? `โครงการ: ${esc(aSel.join(", "))}` : "โครงการพิเศษ"} ▾
        ${aSel.length ? `<span class="pill-count">${aSelMatch} รายการ</span>` : ""}
      </button>
      ${aSel.length ? `<button class="pill-clear" title="เคลียร์ตัวกรองโครงการ"
        onclick="App.clearActivityTags(event)">✕</button>` : ""}
      ${state.activityTagMenuOpen ? `<div class="tag-dd" onclick="event.stopPropagation()">
        ${aViewTags.map((t) => `<label class="tag-dd-item">
          <input type="checkbox" data-tag="${esc(t)}" ${aSel.includes(t) ? "checked" : ""}
            onchange="App.toggleActivityTag(this.dataset.tag)">
          <span class="truncate">${esc(t)}</span>
          <span class="ml-auto text-[10px] text-muted-foreground">${aTagCount[t]}</span>
        </label>`).join("")}
      </div>` : ""}
    </div>` : "";
  const ACT_MODES = [["band", "ช่วงชั้น"], ["tag", "โครงการ"]];
  const toolbar = `<div class="mb-3 flex items-center gap-2 rounded-lg border border-slate-200 bg-white p-2.5">
    <div class="flex shrink-0 items-center gap-0.5 rounded-md bg-slate-100 p-0.5" title="เลือกมุมมองการจัดกลุ่ม">
      ${ACT_MODES.map(([v, l]) =>
        `<button class="seg ${agm === v ? "seg-active" : ""}" aria-pressed="${agm === v}" onclick="App.setActivityGroupBy('${v}')">${l}</button>`).join("")}
    </div>
    <div class="flex min-w-0 flex-1 items-center gap-1.5 overflow-x-auto">
      ${actPill("", "ทั้งหมด", state.activities.length)}
      ${D.BAND_ORDER.filter((b) => (actBandCount[b] ?? 0) > 0)
        .map((b) => actPill(b, BAND_PILL_LABELS[b] ?? b, actBandCount[b])).join("")}
      ${(actBandCount._none ?? 0) > 0 ? actPill("_none", "ทุกช่วงชั้น", actBandCount._none) : ""}
    </div>
    ${tagDd}
    <div class="ml-auto flex shrink-0 items-center gap-1.5">
      <button class="pill-sm" onclick="App.toggleAllActivityBands()"
        title="พับ/กางกลุ่มทั้งหมดพร้อมกัน">${state.expandedActivityBands.__all === false ? "⇅ กางทั้งหมด" : "⇅ พับทั้งหมด"}</button>
      <input id="activity-search" class="h-7 w-56 rounded-md border bg-transparent px-2 text-xs"
        aria-label="ค้นหากิจกรรม" placeholder="ค้นหากิจกรรม" value="${esc(state.activitySearch)}">
    </div>
  </div>`;

  const list = state.activitiesLoading
    ? `<div class="flex justify-center gap-2 py-20 text-muted-foreground"><span class="spin"></span> กำลังโหลด…</div>`
    : !filtered.length || !groups.length
      ? `<div class="rounded-md border bg-card py-16 text-center">
        <div class="text-3xl">🎯</div>
        <p class="mt-2 text-sm text-muted-foreground">${q || abf || state.activityTagSel.length
          ? "ไม่พบกิจกรรมที่ตรงกับตัวกรอง"
          : `ยังไม่มีกิจกรรมพิเศษในเทอม ${state.term}/${state.year} — เพิ่มเอง หรือนำเข้าจากไฟล์คาบพิเศษ`}</p></div>`
      : `<div class="space-y-2">${groups.map((g) => groupShell(g.key, g.label, g.rooms, g.badge)).join("")}</div>`;

  el.innerHTML = `
    <div class="flex flex-wrap items-center gap-3">
      <div>
        <h1 class="text-lg font-semibold">กิจกรรมพิเศษ &amp; คาบล็อก <span class="badge-secondary">${state.activities.length} รายการ</span></h1>
        <p class="text-xs text-muted-foreground">กิจกรรมตรึงคาบที่ตารางสอนต้องเว้น — ผูกช่วงชั้น · วัน · คาบ · ครูผู้สอนหลายคน (เทอม ${state.term}/${state.year})</p>
      </div>
      <div class="relative ml-auto">
        <button class="btn-primary" onclick="App.toggleActivityAddMenu(event)">＋ เพิ่มกิจกรรมพิเศษ ▾</button>
        ${state.activityAddMenuOpen ? `<div class="absolute right-0 top-9 z-40 w-72 rounded-md border bg-white p-1 shadow-lg">
          <button class="menu-item" onclick="event.stopPropagation();App.closeActivityMenu();App.openActivity(null)">＋ เพิ่มกิจกรรมใหม่</button>
          <button class="menu-item" onclick="event.stopPropagation();App.closeActivityMenu();App.openActivityPaste()">📋 วางข้อมูลจาก Clipboard</button>
          <button class="menu-item" onclick="event.stopPropagation();App.closeActivityMenu();App.pickActivityFile(event)">📤 อัปโหลดไฟล์ Excel</button>
          <div class="my-1 border-t"></div>
          <button class="menu-item" onclick="event.stopPropagation();App.closeActivityMenu();App.downloadActivityTemplate()">📥 ดาวน์โหลดเทมเพลต Excel</button>
          <button class="menu-item" onclick="event.stopPropagation();App.toggleActivityExportSub(event)">💾 ส่งออกไฟล์ Excel ${state.activityExportOpen ? "▾" : "▸"}</button>
          ${state.activityExportOpen ? `
            <button class="menu-item pl-8" onclick="event.stopPropagation();App.exportActivities('all')">ส่งออกทั้งหมด (${state.activities.length} รายการ)</button>
            <button class="menu-item pl-8" onclick="event.stopPropagation();App.exportActivities('filtered')">ส่งออกเฉพาะที่แสดง (${filtered.length} รายการ)</button>` : ""}
        </div>` : ""}
      </div>
    </div>
    ${toolbar}
    ${state.activityError ? `<div class="notice-err" role="alert">⚠ ${esc(state.activityError)}</div>` : ""}
    ${state.activityNotice ? `<div class="notice-ok" role="status">${esc(state.activityNotice)}</div>` : ""}
    <div class="space-y-4">${list}</div>`;
  const si = $("#activity-search");
  if (si) si.addEventListener("input", debounce((e) => { state.activitySearch = e.target.value; state.refocusSel = "#activity-search"; renderActivities(); }, 250));
  restoreSearchFocus("#activity-search");
}
App.toggleActivityBand = (k) => { state.expandedActivityBands[k] = state.expandedActivityBands[k] === false; renderActivities(); };
App.setActivityBandFilter = (v) => { state.activityBandFilter = v; renderActivities(); };
// v3 — tag lens + tag dropdown
App.setActivityGroupBy = (v) => {
  state.activityGroupBy = v; state.activityTagMenuOpen = false; renderActivities();
};
App.toggleActivityTagMenu = (e) => {
  e?.stopPropagation(); state.activityTagMenuOpen = !state.activityTagMenuOpen; renderActivities();
};
App.toggleActivityTag = (tag) => {
  const i = state.activityTagSel.indexOf(tag);
  if (i >= 0) state.activityTagSel.splice(i, 1); else state.activityTagSel.push(tag);
  renderActivities();
};
App.clearActivityTags = (e) => { e?.stopPropagation(); state.activityTagSel = []; renderActivities(); };
// mode-aware group keys for collapse-all (band keys | tag keys)
const activityGroupKeys = () => state.activityGroupBy === "tag"
  ? [...tagGroupsOf(state.activities, (a) => a.tags, "กลุ่มกิจกรรม", "_").map((g) => g.key), "tag-__none"]
  : [...D.BAND_ORDER, "_none"];
App.setAllActivityBands = (open) => {
  activityGroupKeys().forEach((k) => { state.expandedActivityBands[k] = open; });
  state.expandedActivityBands.__all = open;
  renderActivities();
};
App.toggleAllActivityBands = () => {
  App.setAllActivityBands(state.expandedActivityBands.__all === false);
};

// ── activity-file import (ตัวอย่างคาบพิเศษ.xlsx — 7 cols) ─────────────────
App.pickActivityFile = (e) => {
  e?.stopPropagation();
  const inp = document.createElement("input");
  inp.type = "file"; inp.accept = ".xlsx,.xls,.csv,.tsv,.txt";
  inp.onchange = async (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    let rows = [];
    try {
      if (/\.(xlsx|xls)$/i.test(file.name) && window.XLSX) {
        const wb = XLSX.read(await file.arrayBuffer(), { type: "array" });
        const ws = wb.Sheets[wb.SheetNames[0]];
        rows = D.parseActivityAoa(XLSX.utils.sheet_to_json(ws, { header: 1 }));
      } else {
        rows = D.parseActivityCsv(await file.text());
      }
    } catch { state.activityError = "อ่านไฟล์ไม่สำเร็จ"; renderActivities(); return; }
    if (!rows.length) { state.activityError = "ไม่พบแถวข้อมูลกิจกรรมในไฟล์"; renderActivities(); return; }
    App.openActivityImport(rows);
  };
  inp.click();
};

/** mark _errs/_dup on parsed activity rows (in-file dup + dup vs. term registry). */
function markActivityRows(rows) {
  const termActs = DB().activities.filter((a) =>
    a.academic_year === state.year && a.term === state.term && a.is_active);
  const seen = new Set();
  rows.forEach((r) => {
    r._errs = []; r._dup = false;
    if (!r.name?.trim()) r._errs.push("ไม่มีชื่อกิจกรรม");
    if (!(r.day >= 1 && r.day <= 7)) r._errs.push("วันไม่ถูกต้อง");
    if (!(r.periods ?? []).length) r._errs.push("ไม่มีคาบ");
    const k = `${(r.name ?? "").toLowerCase()}|${r.band}|${r.day}|${(r.periods ?? []).join(",")}`;
    if (!r._errs.length) {
      if (seen.has(k)) r._errs.push("ซ้ำในไฟล์");
      else {
        seen.add(k);
        if (termActs.some((a) => a.name.toLowerCase() === (r.name ?? "").toLowerCase()
          && a.band === r.band && a.day === r.day
          && (a.periods ?? []).join(",") === (r.periods ?? []).join(","))) r._dup = true;
      }
    }
  });
}

App.openActivityImport = (rows, source = "file") => {
  state.drawer = null;
  markActivityRows(rows);
  state.modal = { type: "activity-import", source, rows, text: "", working: false, error: null };
  renderOverlay();
};

App.openActivityPaste = () => {
  state.drawer = null; state.activityAddMenuOpen = false;
  App.openActivityImport([], "paste");
};

App.activityPasteInput = (e) => {
  const md = state.modal;
  md.text = e.target.value;
  md.rows = D.parseActivityCsv(md.text);
  markActivityRows(md.rows);
  const pv = $("#ai-preview");
  if (pv) pv.innerHTML = activityImportPreviewHtml(md);
};

function activityImportPreviewHtml(md) {
  const ok = md.rows.filter((r) => !r._errs.length && !r._dup).length;
  const bad = md.rows.filter((r) => r._errs.length).length;
  const dups = md.rows.filter((r) => r._dup).length;
  return `
    <p class="text-xs text-muted-foreground">ตรวจพบ ${md.rows.length} แถว · นำเข้าได้ ${ok} · ข้าม (ซ้ำ) ${dups} · ผิดพลาด ${bad} — เทอม ${state.term}/${state.year}</p>
    ${md.rows.length ? `<div class="max-h-80 space-y-1.5 overflow-y-auto pr-1">
      ${md.rows.map((r) => `<div class="flex flex-wrap items-center gap-2 rounded border px-3 py-2 text-xs
        ${r._errs.length ? "border-red-200 bg-red-50" : r._dup ? "bg-slate-50 opacity-60" : "bg-card"}">
        <span class="font-medium">${esc(r.name || "—")}</span>
        ${badge(r.band ? D.GRADE_BAND_LABELS[r.band] : "ทุกช่วงชั้น", "badge-outline")}
        ${badge(`${r.day ? D.dayLabel(r.day) : "?"} คาบ ${(r.periods ?? []).join(",") || "?"}`, "badge-outline")}
        ${r.fixed_periods ? badge("📌 ตรึงคาบ", "badge-fixed") : ""}
        <span class="text-muted-foreground">${(r.teacher_names ?? []).length} ครู</span>
        <span class="ml-auto">${r._errs.length
          ? badge(r._errs.join(", "), "badge-destructive")
          : r._dup ? badge("ซ้ำกับเดิม", "badge-muted") : badge("พร้อมนำเข้า", "badge-success")}</span>
      </div>`).join("")}
    </div>` : `<p class="text-xs text-muted-foreground">ยังไม่มีข้อมูล — วางรายการกิจกรรม หรือเลือกไฟล์จากเมนูด้านบน</p>`}
    ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
    <div class="flex justify-end gap-2">
      <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
      <button class="btn-primary" ${md.working || ok === 0 ? "disabled" : ""} onclick="App.saveActivityImport()">
        ${md.working ? "กำลังนำเข้า…" : `นำเข้า ${ok} รายการ`}</button>
    </div>`;
}

function renderActivityImportModal(m) {
  const md = state.modal;
  const isPaste = md.source === "paste";
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-2xl p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">นำเข้ากิจกรรมพิเศษ${isPaste ? " (วางข้อความ)" : "จากไฟล์"}</h2>
        <p class="text-xs text-muted-foreground">7 คอลัมน์: ชื่อกิจกรรม · ช่วงชั้น/ห้อง · วัน · คาบ · จำนวนคาบ · ครูผู้สอน · ตรึงคาบ</p></div>
      ${isPaste ? `
        <div>
          <label class="mb-1 block text-xs font-medium">วางรายการกิจกรรม — ทีละบรรทัด (ตามเทมเพลต 7 คอลัมน์ คั่นด้วย comma/tab)</label>
          <textarea id="ai-text" class="cell-input h-36 font-mono text-xs" placeholder="ลูกเสือ, ป.1-3, พุธ, 6, 1, อ.สมชาย ใจดี, True&#10;บูรณาการ, ป.4-6, ศุกร์, 6-7, 2, อ.วิชัย พูนสุข, True">${esc(md.text)}</textarea>
        </div>` : ""}
      <div class="flex items-center gap-2">
        <button class="btn-outline h-7 px-2 text-xs" onclick="App.downloadActivityTemplate()">⬇ ดาวน์โหลดเทมเพลต</button>
        <span class="text-[10px] text-muted-foreground">เทมเพลต: ชื่อกิจกรรม · ช่วงชั้น · วัน · คาบ · จำนวนคาบ · ครูผู้สอน · ตรึงคาบ</span>
      </div>
      <div id="ai-preview" class="space-y-3">${activityImportPreviewHtml(md)}</div>
    </div></div>`;
  if (isPaste) {
    const ta = $("#ai-text", m);
    ta?.addEventListener("input", App.activityPasteInput);
    ta?.focus?.();
  }
}

App.downloadActivityTemplate = () => {
  if (window.XLSX) {
    const wb = XLSX.utils.aoa_to_workbook(D.activityTemplateAoa());
    XLSX.writeFile(wb, "activity_template.xlsx");
  } else {
    const tsv = D.activityTemplateAoa().map((r) => r.join("\t")).join("\n");
    const blob = new Blob(["﻿" + tsv], { type: "text/tab-separated-values;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "activity_template.tsv"; a.click();
    URL.revokeObjectURL(a.href);
  }
};

App.saveActivityImport = async () => {
  const md = state.modal;
  md.working = true; renderOverlay();
  try {
    const items = md.rows.filter((r) => !r._errs.length).map((r) => ({
      name: r.name, band: r.band, day: r.day, periods: r.periods,
      periods_count: r.periods_count, teacher_names: r.teacher_names,
      fixed_periods: r.fixed_periods,
    }));
    const res = await api.bulkCreateActivities({ academic_year: state.year, term: state.term, items });
    const d = res.data;
    App.closeOverlay();
    state.activityNotice = `นำเข้าแล้ว ${d.created.length} รายการ` +
      (d.skipped.length ? ` · ข้าม ${d.skipped.length} (ซ้ำ)` : "") +
      (d.errors.length ? ` · ผิดพลาด ${d.errors.length}` : "") +
      (d.warnings.length ? ` · ${d.warnings.length} คำเตือน` : "");
    await loadActivities();
  } catch (e) {
    md.working = false; md.error = e?.response?.data?.detail ?? "นำเข้าไม่สำเร็จ"; renderOverlay();
  }
};
App.deleteActivity = async (id) => {
  const a = state.activities.find((x) => x.id === id);
  if (!confirm(`ลบกิจกรรม "${D.activityLabel(a)}"? (soft-delete)`)) return;
  try { await api.deleteSpecialActivity(id); state.activityNotice = "ลบกิจกรรมแล้ว"; loadActivities(); }
  catch (e) { alert(e?.response?.data?.detail ?? "ลบไม่สำเร็จ"); }
};

// ── SpecialActivityModal ──────────────────────────────────────────────────
App.openActivity = (id) => {
  const a = id ? state.activities.find((x) => x.id === id) : null;
  state.drawer = null;
  state.editingActivity = a ?? null;
  const periods = a?.periods ?? [6];
  state.modal = { type: "activity", editing: !!a, form: {
    name: a?.name ?? "", band: a?.band ?? "", day: a?.day ?? 3,
    period_start: Math.min(...periods), period_end: Math.max(...periods),
    fixed_periods: a?.fixed_periods ?? true, tags: a?.tags ?? [],
    teacher_chips: (a?.teacher_ids ?? []).map((tid) => teacherLabel(tid)),
  }, error: null, saved: false, saving: false };
  initTag("am-tags", state.modal.form.tags, () => D.allActivityTags(),
    (v) => (state.modal.form.tags = v));
  initTag("am-teachers", state.modal.form.teacher_chips,
    () => DB().teachers.filter((t) => t.is_active).map((t) => `${t.teacher_code ?? "ไม่มีรหัส"} · ${t.full_name}`),
    (v) => (state.modal.form.teacher_chips = v));
  renderOverlay();
};

function renderActivityModal(m) {
  const md = state.modal;
  const periodOpts = Array.from({ length: 10 }, (_, i) => i + 1);
  const count = Math.max(0, md.form.period_end - md.form.period_start + 1);
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-md p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">${md.editing ? "แก้ไขกิจกรรม" : "เพิ่มกิจกรรมพิเศษ"}</h2>
        <p class="text-xs text-muted-foreground">กิจกรรมตรึงคาบ — ตารางสอนจะล็อกช่วงเวลานี้ให้ทั้งช่วงชั้น เทอม ${state.term}/${state.year}</p>
        ${md.editing && state.editingActivity?.auto_created
          ? `<p class="mt-1 text-[10px] text-amber-700">✨ กิจกรรมนี้สร้างจากการนำเข้าไฟล์ — ตรวจสอบวัน/คาบให้ถูกต้องก่อนใช้งาน</p>` : ""}</div>
      ${field("ชื่อกิจกรรม *", `<input id="am-name" class="cell-input" value="${esc(md.form.name)}" placeholder="เช่น ลูกเสือ / ชุมนุม / โฮมรูม" autofocus>`)}
      <div class="grid grid-cols-2 gap-3">
        ${field("ช่วงชั้น", `<select id="am-band" class="cell-input">
          <option value="">ทุกช่วงชั้น</option>
          ${Object.entries(D.GRADE_BAND_LABELS).map(([k, v]) => `<option value="${k}" ${md.form.band === k ? "selected" : ""}>${v}</option>`).join("")}</select>`)}
        ${field("วัน", `<select id="am-day" class="cell-input">
          ${D.DAY_OPTIONS.map((d) => `<option value="${d}" ${md.form.day === d ? "selected" : ""}>${D.dayLabel(d)}</option>`).join("")}</select>`)}
      </div>
      <div class="grid grid-cols-3 gap-3">
        ${field("คาบเริ่ม", `<select id="am-start" class="cell-input">
          ${periodOpts.map((p) => `<option value="${p}" ${md.form.period_start === p ? "selected" : ""}>${p}</option>`).join("")}</select>`)}
        ${field("คาบสิ้น", `<select id="am-end" class="cell-input">
          ${periodOpts.map((p) => `<option value="${p}" ${md.form.period_end === p ? "selected" : ""}>${p}</option>`).join("")}</select>`)}
        ${field("จำนวนคาบ", `<input class="cell-input" value="${count}" disabled>`)}
      </div>
      <label class="flex items-center gap-2 text-sm"><input type="checkbox" id="am-fixed" ${md.form.fixed_periods ? "checked" : ""}>
        📌 ตรึงคาบ (fixed — ตารางสอนห้ามย้าย)</label>
      ${field("ครูผู้สอน (เลือกได้หลายคน)", tagInputHtml("am-teachers", md.form.teacher_chips, "พิมพ์ชื่อครู หรือเลือกจากรายการ"))}
      ${field("ป้ายกำกับ / โครงการพิเศษ (Tags)", tagInputHtml("am-tags", md.form.tags, "พิมพ์แล้วกด Enter — เช่น MEP, EP, Gifted"))}
      ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
      ${md.saved ? `<div class="notice-ok" role="status">✓ บันทึกแล้ว</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-primary" ${md.saving || md.saved ? "disabled" : ""} onclick="App.saveActivity()">
          ${md.saving ? "กำลังบันทึก…" : md.editing ? "💾 บันทึก" : "เพิ่มกิจกรรม"}</button>
      </div></div></div>`;
  $("#am-name", m).addEventListener("input", (e) => (md.form.name = e.target.value));
  $("#am-band", m).addEventListener("change", (e) => (md.form.band = e.target.value || null));
  $("#am-day", m).addEventListener("change", (e) => (md.form.day = +e.target.value));
  $("#am-start", m).addEventListener("change", (e) => {
    md.form.period_start = +e.target.value;
    if (md.form.period_end < md.form.period_start) md.form.period_end = md.form.period_start;
    renderOverlay();
  });
  $("#am-end", m).addEventListener("change", (e) => {
    md.form.period_end = +e.target.value;
    if (md.form.period_start > md.form.period_end) md.form.period_start = md.form.period_end;
    renderOverlay();
  });
  $("#am-fixed", m).addEventListener("change", (e) => (md.form.fixed_periods = e.target.checked));
}
App.saveActivity = async () => {
  const md = state.modal;
  const name = md.form.name.trim();
  if (!name) { md.error = "กรุณาระบุชื่อกิจกรรม"; renderOverlay(); return; }
  const periods = [];
  for (let p = md.form.period_start; p <= md.form.period_end; p++) periods.push(p);
  const teacherIds = md.form.teacher_chips
    .map((chip) => DB().teachers.find((t) =>
      `${t.teacher_code ?? "ไม่มีรหัส"} · ${t.full_name}` === chip ||
      `${t.teacher_code ?? "ไม่มีรหัส"} · ${t.first_name}` === chip)?.id)
    .filter(Boolean);
  const payload = {
    name, band: md.form.band || null, day: md.form.day, periods,
    periods_count: periods.length, teacher_ids: teacherIds,
    fixed_periods: md.form.fixed_periods,
    academic_year: state.year, term: state.term,
    tags: (md.form.tags ?? []).filter(Boolean),
  };
  md.saving = true; md.error = null; renderOverlay();
  try {
    if (md.editing) await api.saveSpecialActivity({ ...payload, id: state.editingActivity.id });
    else await api.saveSpecialActivity(payload);
    md.saving = false; md.saved = true; renderOverlay();
    setTimeout(() => { App.closeOverlay(); loadActivities(); }, 500);
  } catch (e) {
    md.saving = false; md.error = e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ — ลองอีกครั้ง"; renderOverlay();
  }
};

// ══════════════════════════ DUTY ROSTER (ตารางครูเวร — contract v6) ════════
async function loadDuties() {
  state.dutiesLoading = true; renderDutyView();
  try {
    const res = await api.getDuties({ academic_year: state.year, term: state.term });
    state.duties = state.school_id === "sch-1" ? res.data.items : []; // sch-2 = empty
    state.dutyError = null;
    showStaffError(null);
  } catch (e) { state.dutyError = e?.response?.data?.detail ?? "โหลดตารางครูเวรไม่สำเร็จ"; }
  state.dutiesLoading = false; renderDutyView();
  // the per-teacher widget lives on the roster + drawer too — re-render them
  if (state.section === "roster") renderRoster();
  if (state.drawer) renderOverlay();
}

/** shared filtered-duties list — search + day + location filters. */
function filteredDuties() {
  const q = state.dutySearch.trim().toLowerCase();
  const day = state.dutyDayFilter ? +state.dutyDayFilter : null;
  const loc = state.dutyLocationFilter;
  return state.duties.filter((d) => {
    if (day != null && d.day !== day) return false;
    if (loc && d.location !== loc) return false;
    if (q && ![d.teacher_name, d.teacher_code, d.location, d.time_slot, d.notes]
      .some((v) => (v ?? "").toLowerCase().includes(q))) return false;
    return true;
  });
}

const DAY_SORT = (d) => d.day ?? 9;

/** Reusable per-teacher duty widget — renders "📌 เวรของคุณสัปดาห์นี้: [วัน/เวลา]
 *  ที่ [สถานที่]" cards. teacherKey = teacher_code OR a teacher's full/first name.
 *  compact = one-line variant for table cells; otherwise a bordered card list. */
function renderTeacherDutyWidget(teacherKey, opts = {}) {
  const k = (teacherKey ?? "").trim().toLowerCase();
  if (!k) return "";
  const list = state.duties.filter((d) =>
    d.is_active && (
      (d.teacher_code ?? "").toLowerCase() === k ||
      (d.teacher_name ?? "").toLowerCase() === k ||
      (d.teacher_name ?? "").toLowerCase().includes(k)
    )).sort((a, b) => DAY_SORT(a) - DAY_SORT(b) || (a.time_slot ?? "").localeCompare(b.time_slot ?? "", "th"));
  if (!list.length) {
    return opts.compact ? "" :
      `<div class="rounded-md border border-dashed px-3 py-2 text-xs text-muted-foreground">📌 ยังไม่มีเวรประจำสัปดาห์ในเทอมนี้</div>`;
  }
  const line = (d) => `${esc(d.duty_date || (d.day ? D.dayLabel(d.day) : "—"))} · ${esc(d.time_slot || "—")} ที่ ${esc(d.location)}`;
  if (opts.compact) {
    return `<div class="mt-0.5 text-xs text-violet-700" title="เวรประจำสัปดาห์">📌 เวร: ${list.map(line).join(" · ")}</div>`;
  }
  return `<div class="rounded-md border border-violet-200 bg-violet-50/50 p-3">
    <div class="mb-1.5 flex items-center gap-1.5 text-xs font-semibold text-violet-900">📌 เวรของคุณสัปดาห์นี้ ${badge(`${list.length} เวร`, "badge-secondary")}</div>
    <ul class="space-y-1 text-xs text-violet-900">
      ${list.map((d) => `<li class="flex flex-wrap items-center gap-1">
        <span class="rounded bg-white/70 px-1.5 py-0.5">${esc(d.duty_date || (d.day ? D.dayLabel(d.day) : "—"))}</span>
        <span class="rounded bg-white/70 px-1.5 py-0.5">${esc(d.time_slot || "—")}</span>
        <span>ที่ <strong>${esc(d.location)}</strong></span>
        ${d.notes ? `<span class="text-muted-foreground">(${esc(d.notes)})</span>` : ""}
      </li>`).join("")}
    </ul></div>`;
}

const DUTY_VIEW_MODES = [
  ["matrix", "🗓️ เมทริกซ์สัปดาห์"],
  ["location", "🏢 สรุปตามพื้นที่"],
  ["teacher", "👤 สรุปรายครู"],
  ["table", "▦ รายการทั้งหมด"],
];
const DUTY_MATRIX_DAYS = [1, 2, 3, 4, 5]; // จันทร์–ศุกร์ (out-of-range → "อื่นๆ" row)

/** Matrix columns: duty_locations (ordered) ∪ locations seen in duties — so a
 *  duty whose location isn't in the master registry is never invisible. Each
 *  column carries { key, name, slot } where slot = default_time_slot (fallback:
 *  most common slot used at that location). */
function dutyMatrixColumns(duties) {
  const master = (DB().duty_locations ?? []).slice()
    .sort((a, b) => (a.order ?? 99) - (b.order ?? 99) || a.name.localeCompare(b.name, "th"));
  const seen = new Map(); // loc name -> most common slot
  duties.forEach((d) => {
    const k = (d.location ?? "").trim();
    if (!k) return;
    const cur = seen.get(k) ?? { counts: {}, best: "" };
    cur.counts[d.time_slot ?? ""] = (cur.counts[d.time_slot ?? ""] ?? 0) + 1;
    cur.best = Object.entries(cur.counts).sort((x, y) => y[1] - x[1])[0]?.[0] ?? "";
    seen.set(k, cur);
  });
  const cols = master.map((l) => ({ key: l.name, name: l.name, slot: l.default_time_slot ?? "" }));
  const masterNames = new Set(master.map((l) => l.name.toLowerCase()));
  [...seen.keys()]
    .filter((k) => !masterNames.has(k.toLowerCase()))
    .sort((a, b) => a.localeCompare(b, "th"))
    .forEach((k) => cols.push({ key: k, name: k, slot: seen.get(k).best }));
  return cols;
}

function teacherNameOfDuty(d) { return d.teacher_name ?? d.teacher_code ?? "—"; }

/** Mode 1 — weekly matrix: rows = จันทร์–ศุกร์ (+อื่นๆ), columns = locations. */
function renderDutyMatrixView(filtered) {
  filtered = filtered.filter((d) => d.duty_type !== "holiday"); // regular only
  const hols = state.duties.filter((d) => d.is_active && d.duty_type === "holiday");
  const cols = dutyMatrixColumns(state.duties.filter((d) => d.duty_type !== "holiday"));
  const rows = [...DUTY_MATRIX_DAYS.map((day) => ({ day, label: D.dayLabel(day) })),
    { day: null, label: "อื่นๆ" }];
  const cellDuties = (loc, day) => filtered.filter((d) =>
    (d.location ?? "").trim() === loc &&
    (day == null ? !DUTY_MATRIX_DAYS.includes(d.day) : d.day === day));
  const chip = (d) => {
    const armed = state.pendingDutyDelete === d.id;
    const slotShort = (d.time_slot ?? "").split(" ")[0];
    return `<span class="duty-chip ${armed ? "duty-chip-armed" : ""}" title="${esc(`${d.time_slot || "—"} · ${d.location}${d.notes ? ` · ${d.notes}` : ""}`)}">
      <span class="duty-chip-name">${esc(teacherNameOfDuty(d))}</span>
      ${slotShort ? `<span class="duty-chip-slot">(${esc(slotShort)})</span>` : ""}
      ${armed ? `<span class="duty-chip-confirm">⚠ ยืนยันลบ?</span>` : ""}
      <button class="duty-chip-x" title="${armed ? "คลิกอีกครั้งเพื่อยืนยัน" : "ปลดเวร"}"
        onclick="App.deleteDuty('${d.id}',event)">✕</button>
    </span>`;
  };
  const pickerFor = (loc, day) => {
    const open = state.dutyCellPicker && state.dutyCellPicker.loc === loc && state.dutyCellPicker.day === day;
    if (!open) return `<button class="duty-cell-add" title="เพิ่มครูให้เวรนี้"
      onclick="App.toggleDutyCellPicker(event,'${esc(loc)}',${day === null ? "null" : day})">＋ เพิ่มครู</button>`;
    const taken = new Set(cellDuties(loc, day).map((d) => (d.teacher_code ?? d.teacher_name ?? "").toLowerCase()));
    const q = state.dutyCellPickerQ.toLowerCase();
    const opts = DB().teachers.filter((t) => t.is_active)
      .filter((t) => !taken.has((t.teacher_code ?? t.full_name ?? "").toLowerCase()))
      .filter((t) => !q || `${t.teacher_code ?? ""} ${t.full_name}`.toLowerCase().includes(q))
      .sort((a, b) => (a.teacher_code ?? "").localeCompare(b.teacher_code ?? ""));
    const knownSlots = [...new Set([
      ...((DB().duty_locations ?? []).find((l) => l.name === loc)?.default_time_slots ?? []),
      ...state.duties.filter((d) => (d.location ?? "").trim() === loc).map((d) => d.time_slot),
    ].filter(Boolean))];
    return `<div class="duty-picker" onclick="event.stopPropagation()">
      <input class="cell-input duty-picker-q" placeholder="พิมพ์ชื่อ/รหัสครู…" value="${esc(state.dutyCellPickerQ)}"
        oninput="App.dutyPickerInput(this.value)" onkeydown="App.dutyPickerKey(event,'${esc(loc)}',${day === null ? "null" : day})">
      ${knownSlots.length ? `<div class="mb-1 flex flex-wrap gap-1">${knownSlots.map((s) => `<button class="slot-chip ${state.dutyCellPicker.slots.includes(s) ? "slot-on" : ""}"
        onclick="App.dutyPickerSlot('${esc(s)}')">${esc(s)}</button>`).join("")}</div>` : ""}
      <div class="duty-picker-list">
        ${opts.length ? opts.map((t) => `<button class="menu-item" onclick="App.addDutyToCell('${esc(loc)}',${day === null ? "null" : day},'${esc(t.teacher_code ?? t.full_name)}')">
          <span class="font-mono">${esc(t.teacher_code ?? "—")}</span> ${esc(t.full_name)}</button>`).join("")
        : `<div class="px-2 py-1 text-xs text-muted-foreground">ไม่พบครู</div>`}
      </div></div>`;
  };
  return `<div class="overflow-x-auto rounded-md border">
    <table class="w-full min-w-[900px] text-sm">
      <thead><tr class="border-b bg-muted/50 text-left text-xs">
        <th class="w-24 p-2">วัน</th>
        ${cols.map((c) => `<th class="p-2 align-top">
          <div class="font-semibold">${esc(c.name)}</div>
          <div class="text-[10px] font-normal text-muted-foreground">${esc(c.slot || "—")}</div>
        </th>`).join("")}
        <th class="w-32 p-2 align-top">
          ${state.dutyLocQuickOpen
            ? `<div class="flex flex-col gap-1" onclick="event.stopPropagation()">
                <input class="cell-input duty-col-add-q" placeholder="ชื่อจุดเวรใหม่…" value="${esc(state.dutyLocQuickName)}"
                  oninput="App.dutyLocQuickInput(this.value)">
                <div class="flex gap-1"><button class="btn-primary h-6 flex-1 px-1 text-[10px]" onclick="App.addDutyLocationQuick()">เพิ่ม</button>
                  <button class="btn-ghost h-6 px-1 text-[10px]" onclick="App.toggleDutyLocQuick(event)">ยกเลิก</button></div>
              </div>`
            : `<button class="btn-outline w-full h-7 px-1 text-[10px]" onclick="App.toggleDutyLocQuick(event)">＋ เพิ่มจุดเวรใหม่</button>`}
        </th>
      </tr></thead>
      <tbody>${rows.map((r) => `<tr class="border-b align-top last:border-0">
        <td class="p-2 text-sm font-medium whitespace-nowrap">${r.label}
          <span class="pill-count ml-1">${filtered.filter((d) => r.day == null ? !DUTY_MATRIX_DAYS.includes(d.day) : d.day === r.day).length}</span></td>
        ${cols.map((c) => { const ds = cellDuties(c.key, r.day); return `<td class="p-1.5 duty-cell">
          ${ds.map(chip).join("")}${pickerFor(c.key, r.day)}</td>`; }).join("")}
        <td class="p-1.5"></td>
      </tr>`).join("")}</tbody>
    </table></div>
    ${hols.length ? `<div class="mt-2 rounded-md border p-2.5">
      <div class="text-xs font-semibold text-violet-900">🗓️ เวรวันหยุด/เฉพาะวันที่ (${hols.length})</div>
      <div class="mt-1.5 flex flex-wrap gap-1.5">
        ${hols.map((d)=>`<span class="duty-chip" title="${esc(`${d.duty_date} · ${d.location}`)}">
          <span class="duty-chip-name">${esc(d.duty_date)}</span>
          <span class="duty-chip-slot">${esc(d.location)} · ${esc(d.time_slot||"—")}</span>
          <span class="duty-chip-name">${esc(teacherNameOfDuty(d))}</span>
          <button class="duty-chip-x" title="ลบ" onclick="App.deleteDuty('${d.id}',event)">✕</button>
        </span>`).join("")}
      </div></div>` : ""}`;
}

/** Mode 2 — teacher summary lens: every active teacher × duty counts. */
function renderDutyTeacherLensView() {
  const termDuties = state.duties.filter((d) => d.is_active);
  const keyOf = (d) => (d.teacher_code ?? d.teacher_name ?? "").toLowerCase();
  const rows = DB().teachers.filter((t) => t.is_active)
    .sort((a, b) => (a.teacher_code ?? "").localeCompare(b.teacher_code ?? "") || (a.full_name ?? "").localeCompare(b.full_name ?? "", "th"))
    .map((t) => {
      const k = (t.teacher_code ?? t.full_name ?? "").toLowerCase();
      const mine = termDuties.filter((d) => keyOf(d) === k && d.duty_type !== "holiday");
      const hols = termDuties.filter((d) => keyOf(d) === k && d.duty_type === "holiday").length;
      const days = new Set(mine.map((d) => d.day).filter(Boolean));
      return { t, mine, hols, days: days.size };
    });
  const none = rows.filter((r) => r.mine.length === 0);
  const multi = rows.filter((r) => r.days > 1);
  const pills = `<div class="flex flex-wrap items-center gap-1.5" role="group" aria-label="กรองครูตามเวร">
    <button class="pill-sm ${state.dutyTeacherFilter === "all" ? "pill-active" : ""}"
      onclick="App.setDutyTeacherFilter('all')">ทั้งหมด <span class="pill-count">${rows.length}</span></button>
    <button class="pill-sm ${state.dutyTeacherFilter === "none" ? "pill-active" : ""}"
      onclick="App.setDutyTeacherFilter('none')">⚠️ ยังไม่มีเวร <span class="pill-count">${none.length} คน</span></button>
    <button class="pill-sm ${state.dutyTeacherFilter === "multi" ? "pill-active" : ""}"
      onclick="App.setDutyTeacherFilter('multi')">มีเวร &gt; 1 วัน <span class="pill-count">${multi.length} คน</span></button>
  </div>`;
  const shown = state.dutyTeacherFilter === "none" ? none
    : state.dutyTeacherFilter === "multi" ? multi : rows;
  const dutyBadge = (d) => `<span class="badge-outline" title="${esc(d.notes || "")}">${esc(d.duty_date || (d.day ? D.dayLabel(d.day) : "—"))} · ${esc(d.time_slot || "—")} · ${esc(d.location)}</span>`;
  const body = shown.map(({ t, mine, days, hols }) => {
    const k = t.teacher_code ?? t.full_name;
    const open = state.expandedDutyTeacher === k;
    return `<div class="room-row duty-lens-grid ${open ? "bg-violet-50/40" : ""}">
      <button class="duty-lens-row" onclick="App.toggleDutyTeacherRow('${esc(k)}')" aria-expanded="${open}">
        <span class="font-mono text-xs">${esc(t.teacher_code ?? "—")}</span>
        <span class="font-medium truncate">${esc(t.full_name)}</span>
        <span class="truncate text-sm text-muted-foreground">${esc(t.department ?? "—")}</span>
        <span class="flex min-w-0 flex-wrap items-center gap-1">
          ${mine.length ? mine.map(dutyBadge).join(" ") : `<span class="text-xs text-amber-700">⚠️ ยังไม่มีเวร</span>`}
        </span>
        <span class="text-sm">${mine.length} เวร${days > 1 ? ` · ${days} วัน` : ""}${hols ? ` · ${hols} วันหยุด` : ""}</span>
        <span class="ml-auto text-muted-foreground">${open ? "▾" : "▸"}</span>
      </button>
      ${open ? `<div class="border-t border-dashed px-3 py-2 text-xs text-muted-foreground">
        ${mine.length ? mine.map((d) => `<div class="flex flex-wrap items-center gap-2 py-0.5">
          <span>${esc(d.duty_date || (d.day ? D.dayLabel(d.day) : "—"))} · ${esc(d.time_slot || "—")} · ${esc(d.location)}</span>
          ${d.notes ? `<span class="text-amber-700">(${esc(d.notes)})</span>` : ""}
          <button class="btn-ghost" title="แก้ไข" onclick="event.stopPropagation();App.openDutyEdit('${d.id}')">✎</button>
        </div>`).join("") : "ไม่มีเวรในเทอมนี้ — ไปที่เมทริกซ์สัปดาห์เพื่อกำหนดเวร"}
      </div>` : ""}
    </div>`;
  }).join("");
  return `${pills}
    <p class="mt-1 text-[10px] text-muted-foreground">สรุปทั้งเทอม (ไม่ขึ้นกับตัวกรอง) — คลิกแถวเพื่อดูรายละเอียดจุดและเวลา</p>
    <div class="mt-2 rounded-md border">
      <div class="room-row-head duty-lens-grid"><span>รหัสครู</span><span>ชื่อครู</span>
        <span>กลุ่มสาระ</span><span>เวรที่ได้รับมอบหมาย</span><span>จำนวนครั้ง/สัปดาห์</span><span></span></div>
      ${body || `<div class="py-12 text-center text-sm text-muted-foreground">ไม่มีครูที่ตรงกับตัวกรอง</div>`}
    </div>`;
}

function renderDutyView() {
  const el = $("#view-duty");
  if (el.classList.contains("hidden")) return;
  if (state.dutiesLoading) {
    el.innerHTML = `<div class="flex justify-center gap-2 py-20 text-muted-foreground"><span class="spin"></span> กำลังโหลดตารางครูเวร…</div>`;
    return;
  }
  const filtered = filteredDuties();
  const daySel = state.dutyDayFilter;
  const locSel = state.dutyLocationFilter;
  const locations = [...new Set(state.duties.map((d) => (d.location ?? "").trim()).filter(Boolean))]
    .sort((a, b) => a.localeCompare(b, "th"));
  const teacherNameOf = (d) => d.teacher_name ?? d.teacher_code ?? "—";

  // ── Action bar: template download + TSV/Excel ingest menu ────────────────
  const menu = `<div class="relative">
    <button class="btn-primary" onclick="App.toggleDutyMenu(event)">📋 วางข้อมูล TSV / นำเข้า Excel ▾</button>
    ${state.dutyMenuOpen ? `<div class="absolute right-0 top-9 z-40 w-72 rounded-md border bg-white p-1 shadow-lg">
      <button class="menu-item" onclick="event.stopPropagation();App.closeDutyMenu();App.openDutyPaste()">📋 วางข้อมูลจาก Clipboard</button>
      <button class="menu-item" onclick="event.stopPropagation();App.closeDutyMenu();App.pickDutyFile(event)">📤 อัปโหลดไฟล์ Excel</button>
      <div class="my-1 border-t"></div>
      <button class="menu-item" onclick="event.stopPropagation();App.closeDutyMenu();App.downloadDutyTemplate()">📥 ดาวน์โหลดเทมเพลต Excel</button>
    </div>` : ""}
  </div>`;

  // ── Filters: day + location + search ──────────────────────────────────────
  const filterBar = `<div class="flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-white p-2.5 text-xs">
    <div class="flex shrink-0 items-center gap-0.5 rounded-md bg-slate-100 p-0.5" title="เลือกมุมมอง">
      ${DUTY_VIEW_MODES.map(([v, l]) =>
        `<button class="seg ${state.dutyViewMode === v ? "seg-active" : ""}" aria-pressed="${state.dutyViewMode === v}" onclick="App.setDutyViewMode('${v}')">${l}</button>`).join("")}
    </div>
    <span class="text-muted-foreground">กรอง:</span>
    <select class="rounded border bg-transparent px-2 py-1" aria-label="กรองวัน" onchange="App.setDutyDayFilter(this.value)">
      <option value="">วันทั้งหมด</option>
      ${D.DAY_OPTIONS.map((d) => `<option value="${d}" ${daySel === String(d) ? "selected" : ""}>${D.dayLabel(d)}</option>`).join("")}
    </select>
    <select class="rounded border bg-transparent px-2 py-1" aria-label="กรองสถานที่" onchange="App.setDutyLocationFilter(this.value)">
      <option value="">สถานที่ทั้งหมด</option>
      ${locations.map((v) => `<option ${locSel === v ? "selected" : ""}>${esc(v)}</option>`).join("")}
    </select>
    <div class="ml-auto flex items-center gap-1.5">
      <input id="duty-search" class="h-7 w-48 rounded-md border bg-transparent px-2 text-xs"
        aria-label="ค้นหาครูเวร" placeholder="🔍 ค้นหาครู/สถานที่/เวลา…" value="${esc(state.dutySearch)}">
      ${filtered.length !== state.duties.length ? badge(`แสดง ${filtered.length}/${state.duties.length}`, "badge-outline") : badge(`${filtered.length} เวร`, "badge-secondary")}
    </div>
  </div>`;

  // ── Table view (compact grid + per-row edit/delete) ──────────────────────
  const tableRows = filtered.map((d) => {
    const pd = state.pendingDutyDelete === d.id;
    return `<div class="room-row duty-row-grid">
      <span class="flex min-w-0 items-center gap-1.5">
        <span class="truncate font-medium">${esc(teacherNameOf(d))}</span>
        ${d.teacher_code ? `<span class="font-mono text-[10px] text-muted-foreground">[${esc(d.teacher_code)}]</span>` : badge("ไม่มีรหัส", "badge-amber")}
      </span>
      <span class="truncate text-sm">${esc(d.location)} ${d.duty_type==="holiday"?' <span class="badge-amber text-[9px]">วันหยุด</span>':""}</span>
      <span class="text-sm">${esc(d.time_slot || "—")}</span>
      <span class="text-sm">${esc(d.duty_date || (d.day ? D.dayLabel(d.day) : "—"))}</span>
      <span class="truncate text-sm text-muted-foreground">${esc(d.notes || "—")}</span>
      <span class="flex items-center justify-end gap-1">
        <button class="btn-ghost" title="แก้ไข" onclick="App.openDutyEdit('${d.id}')">✎</button>
        <button class="btn-ghost ${pd ? "text-destructive font-semibold" : "text-destructive"}"
          title="${pd ? "คลิกอีกครั้งเพื่อยืนยันการลบ" : "ลบ"}" onclick="App.deleteDuty('${d.id}',event)">
          ${pd ? "⚠ ยืนยันลบ?" : "🗑"}</button>
      </span>
    </div>`;
  }).join("");
  const tableHtml = `<div class="room-table-wrap rounded-md border">
    <div class="room-row-head duty-row-grid">
      <span>ครู</span><span>สถานที่/จุดปฏิบัติหน้าที่</span><span>ช่วงเวลา</span>
      <span>วัน/วันที่</span><span>หมายเหตุ</span><span class="text-right">จัดการ</span>
    </div>${tableRows}</div>`;

  const list = !filtered.length && state.dutyViewMode !== "teacher"
    ? `<div class="rounded-md border bg-card py-16 text-center">
        <div class="text-3xl">📌</div>
        <p class="mt-2 text-sm text-muted-foreground">${state.duties.length
          ? "ไม่พบเวรที่ตรงกับตัวกรอง"
          : `ยังไม่มีครูเวรในเทอม ${state.term}/${state.year} — นำเข้าจากเทมเพลต Excel หรือวาง TSV`}</p>
        ${state.duties.length ? `<button class="btn-ghost mt-2 text-xs" onclick="App.clearDutyFilters()">ล้างตัวกรอง</button>` : ""}</div>`
    : state.dutyViewMode === "matrix" ? renderDutyMatrixView(filtered)
    : state.dutyViewMode === "location" ? renderDutyLocationLensView()
    : state.dutyViewMode === "teacher" ? renderDutyTeacherLensView()
    : tableHtml;

  el.innerHTML = `
    <div class="flex flex-wrap items-center gap-3">
      <div>
        <h1 class="text-lg font-semibold">ตารางครูเวร <span class="badge-secondary">${state.duties.length} เวร</span></h1>
        <p class="text-xs text-muted-foreground">เวรประจำจุดของครูทั้งโรงเรียน — นำเข้าจากเทมเพลต (ไม่สร้างอัตโนมัติ) · เทอม ${state.term}/${state.year}</p>
      </div>
      <div class="ml-auto flex items-center gap-2">
        <button class="btn-outline" onclick="App.openDutyLocations()">📍 จัดการสถานที่/จุดเวร</button>
        <button class="btn-primary" onclick="App.openDutyForm(null)">＋ เพิ่มการอยู่เวร</button>
        <button class="btn-outline" onclick="App.downloadDutyTemplate()">📥 ดาวน์โหลดเทมเพลต Excel</button>
        ${menu}
      </div>
    </div>
    ${filterBar}
    ${state.dutyError ? `<div class="notice-err" role="alert">⚠ ${esc(state.dutyError)}</div>` : ""}
    ${state.dutyNotice ? `<div class="notice-ok" role="status">${esc(state.dutyNotice)}
      <button class="ml-auto px-1 opacity-60 hover:opacity-100" onclick="App.dismissDutyNotice()" title="ปิด">✕</button></div>` : ""}
    ${list}`;
  const si = $("#duty-search");
  if (si) si.addEventListener("input", debounce((e) => { state.dutySearch = e.target.value; state.refocusSel = "#duty-search"; renderDutyView(); }, 250));
  restoreSearchFocus("#duty-search");
}

App.setDutyViewMode = (m) => { state.dutyViewMode = m; renderDutyView(); };
App.setDutyDayFilter = (v) => { state.dutyDayFilter = v; renderDutyView(); };
App.setDutyLocationFilter = (v) => { state.dutyLocationFilter = v; renderDutyView(); };
App.clearDutyFilters = () => {
  state.dutyDayFilter = ""; state.dutyLocationFilter = ""; state.dutySearch = "";
  renderDutyView();
};
App.dismissDutyNotice = () => { state.dutyNotice = null; renderDutyView(); };
App.toggleDutyMenu = (e) => { e?.stopPropagation(); state.dutyMenuOpen = !state.dutyMenuOpen; renderDutyView(); };
App.closeDutyMenu = () => { state.dutyMenuOpen = false; renderDutyView(); };

// ── matrix quick add-location column ────────────────────────────────────────
App.toggleDutyLocQuick = (e) => { e?.stopPropagation(); state.dutyLocQuickOpen = !state.dutyLocQuickOpen; state.dutyLocQuickName = ""; renderDutyView(); };
App.dutyLocQuickInput = (v) => { state.dutyLocQuickName = v; renderDutyView(); $(".duty-col-add-q")?.focus?.(); };
App.addDutyLocationQuick = async () => {
  const name = state.dutyLocQuickName.trim();
  if (!name) return;
  try {
    await api.saveDutyLocation({ name });
    state.dutyLocQuickOpen = false; state.dutyLocQuickName = "";
    state.dutyNotice = `เพิ่มจุดเวร "${name}" แล้ว`;
    loadDuties();
  } catch (e) { state.dutyError = e?.response?.data?.detail ?? "เพิ่มจุดเวรไม่สำเร็จ"; renderDutyView(); }
};

/** Mode 4 — coverage by location: rows = locations, cols = จันทร์–ศุกร์. */
function renderDutyLocationLensView() {
  const termDuties = state.duties.filter((d) => d.is_active);
  const cols = dutyMatrixColumns(termDuties);
  const days = DUTY_MATRIX_DAYS;
  const dutiesAt = (loc, day) => termDuties.filter((d) =>
    (d.location ?? "").trim() === loc && d.day === day);
  const filledTotal = cols.reduce((n, c) => n + days.filter((d) => dutiesAt(c.key, d).length > 0).length, 0);
  const total = cols.length * days.length;
  const pct = total ? Math.round((filledTotal / total) * 100) : 0;
  const missingLocs = cols.filter((c) => days.some((d) => !dutiesAt(c.key, d).length));
  const chips = `<div class="flex flex-wrap items-center gap-1.5">
    <span class="badge-secondary">🏢 จุดเวรทั้งหมด: ${cols.length} จุด</span>
    <span class="${pct >= 80 ? "badge-success" : pct >= 50 ? "badge-warning" : "badge-destructive"}">📊 ครอบคลุม ${filledTotal}/${total} กะ/สัปดาห์ (${pct}%)</span>
    ${missingLocs.length ? `<span class="badge-amber" title="${esc(missingLocs.map((c) => c.name).slice(0, 8).join(", "))}">⚠️ จุดที่ยังขาดครู: ${missingLocs.length} จุด</span>` : `<span class="badge-success">✓ ครูครบทุกจุด</span>`}
  </div>`;
  const row = (c) => {
    const open = state.expandedDutyLocation === c.key;
    const cell = (d) => {
      const ds = dutiesAt(c.key, d);
      return ds.length
        ? `<span class="badge-success" title="${esc(ds.map((x) => `${x.teacher_name ?? x.teacher_code} · ${x.time_slot || "—"}`).join(" / "))}">✓ ${ds.length} ครู</span>`
        : `<span class="badge-amber">⚠️ ขาด</span>`;
    };
    return `<div class="room-row duty-lens-grid ${open ? "bg-violet-50/40" : ""}">
      <button class="duty-lens-row" onclick="App.toggleDutyLocationRow('${esc(c.key)}')" aria-expanded="${open}">
        <span class="font-medium truncate">${esc(c.name)}</span>
        <span class="text-xs text-muted-foreground">${esc(c.slot || "—")}</span>
        ${days.map((d) => `<span>${cell(d)}</span>`).join("")}
        <span class="ml-auto text-muted-foreground">${open ? "▾" : "▸"}</span>
      </button>
      ${open ? `<div class="border-t border-dashed px-3 py-2 text-xs text-muted-foreground">
        ${days.map((d) => `<div class="py-0.5"><strong>${D.dayLabel(d)}</strong>: ${
          dutiesAt(c.key, d).map((x) => `${esc(x.teacher_name ?? x.teacher_code)} · ${esc(x.time_slot || "—")}`).join(", ") || "⚠️ ยังไม่มีครู"}</div>`).join("")}
      </div>` : ""}
    </div>`;
  };
  return `${chips}
    <div class="mt-2 rounded-md border">
      <div class="room-row-head duty-loc-grid"><span>สถานที่/จุดเวร</span><span>ช่วงเวลาเริ่มต้น</span>
        ${days.map((d) => `<span>${D.dayLabel(d)}</span>`).join("")}<span></span></div>
      ${cols.map(row).join("") || `<div class="py-12 text-center text-sm text-muted-foreground">ยังไม่มีจุดเวร</div>`}
    </div>`;
}

// ── manual duty form: create = 2-tab builder (regular จ–ศ | holiday) ─────────
App.openDutyForm = (id) => {
  if (id) {
    const d = state.duties.find((x) => x.id === id);
    if (!d) return;
    state.drawer = null; state.editingDuty = d;
    state.modal = { type: "duty-edit", editing: true,
      form: { teacher_key: d.teacher_code ?? d.teacher_name ?? "", location: d.location ?? "",
        time_slot: d.time_slot ?? "", duty_date: d.duty_date ?? "", notes: d.notes ?? "" },
      error: null, saved: false, saving: false };
    renderOverlay(); return;
  }
  // create mode — 2 tabs (regular recurring จ–ศ / holiday one-off)
  state.drawer = null; state.editingDuty = null;
  state.modal = { type: "duty-add", tab: "regular",
    location: "", calY: 2570, calM: 0, calD: null, days: [1, 2, 3, 4, 5],
    slots: [], customOpen: false, customFrom: "08:00", customTo: "16:00", q: "", teachers: [], bad: [],
    error: null, saving: false, saved: false };
  renderOverlay();
};
App.openDutyEdit = (id) => App.openDutyForm(id);
App.dutySlotShortcut = () => {
  state.modal.form.slots = ["เช้า (07:00 - 08:00)", "เย็น (16:00 - 17:00)"];
  state.modal.form.time_slot = state.modal.form.slots[0];
  renderOverlay();
};

// ── manage locations modal ──────────────────────────────────────────────────
App.openDutyLocations = async () => {
  state.drawer = null;
  state.modal = { type: "duty-locations", items: [], error: null, saving: false, saved: false, pendingDelete: null };
  renderOverlay();
  try {
    const res = await api.getDutyLocations();
    state.modal.items = res.data.items;
  } catch (e) { state.modal.error = e?.response?.data?.detail ?? "โหลดจุดเวรไม่สำเร็จ"; }
  renderOverlay();
};

function renderDutyLocationsModal(m) {
  const md = state.modal;
  const slotOpts = ["เช้า (07:00 - 08:00)", "กลางวัน (11:30 - 12:30)", "เย็น (16:00 - 17:00)"];
  const rows = md.items.map((l, i) => {
    const pd = md.pendingDelete === l.id;
    return `<div class="flex flex-wrap items-center gap-2 rounded border px-3 py-2 text-sm">
      <input class="cell-input flex-1" value="${esc(l.name)}" data-loc="${i}" data-field="name" placeholder="ชื่อจุดเวร">
      <span class="text-[10px] text-muted-foreground">order ${l.order}</span>
      <button class="btn-ghost ${pd ? "text-destructive font-semibold" : "text-destructive"}" onclick="App.deleteDutyLocation('${l.id}',event)">
        ${pd ? "⚠ ยืนยันลบ?" : "🗑 ลบ"}</button>
    </div>`;
  }).join("");
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-xl p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">จัดการสถานที่/จุดเวร</h2>
        <p class="text-xs text-muted-foreground">เพิ่ม · แก้ไขชื่อ/ช่วงเวลาเริ่มต้น · ลบจุดเวร (ลบได้เมื่อไม่มีเวรผูกอยู่)</p></div>
      <datalist id="dl-slot-opt">${slotOpts.map((o) => `<option value="${esc(o)}">`).join("")}</datalist>
      <div class="space-y-1.5">${rows || `<p class="text-xs text-muted-foreground">ยังไม่มีจุดเวร</p>`}
        <div class="flex flex-wrap items-center gap-2 rounded border border-dashed px-3 py-2 text-sm">
          <input id="dl-new-name" class="cell-input w-52" placeholder="ชื่อจุดเวรใหม่…" value="${esc(md.newName ?? "")}">
          <div class="flex flex-wrap items-center gap-1">
            ${["ประตู 1", "ประตู 2", "โรงอาหาร", "สหกรณ์"].map((s) =>
              `<button class="slot-chip" onclick="App.dlSug('${s}')">${s}</button>`).join("")}
          </div>
          <button class="btn-outline ml-auto" onclick="App.addDutyLocationRow()">＋ เพิ่มจุดเวร</button>
        </div>
      </div>
      ${md.error ? `<div class="notice-err" role="alert">⚠ ${esc(md.error)}</div>` : ""}
      ${md.saved ? `<div class="notice-ok" role="status">✓ บันทึกจุดเวรแล้ว</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ปิด</button>
        <button class="btn-primary" ${md.saving ? "disabled" : ""} onclick="App.saveDutyLocations()">
          ${md.saving ? "กำลังบันทึก…" : "💾 บันทึกการเปลี่ยนแปลง"}</button>
      </div></div></div>`;
  $$("input[data-loc]", m).forEach((el) =>
    el.addEventListener("input", () => {
      const it = md.items[+el.dataset.loc];
      if (it) it[el.dataset.field === "name" ? "name" : "default_time_slot"] = el.value;
    }));
  $$("input[data-nslot]", m).forEach((el) =>
    el.addEventListener("change", () => {
      md.newSlots = md.newSlots ?? [];
      md.newSlots = el.checked ? [...new Set([...md.newSlots, el.dataset.nslot])]
        : md.newSlots.filter((x) => x !== el.dataset.nslot);
      renderOverlay();
    }));
  $("#dl-new-name", m)?.addEventListener("input", (e) => (md.newName = e.target.value));
}

App.dlSug = (name) => { state.modal.newName = name; renderOverlay(); };

App.addDutyLocationRow = () => {
  const md = state.modal;
  const name = (md.newName ?? "").trim();
  if (!name) { md.error = "กรุณาระบุชื่อจุดเวร"; renderOverlay(); return; }
  md.items.push({ _new: true, name, order: 999 });
  md.newName = ""; md.newSlots = []; md.error = null;
  renderOverlay();
};
App.deleteDutyLocation = async (id, e) => {
  e?.stopPropagation();
  const md = state.modal;
  if (md.pendingDelete !== id) { md.pendingDelete = id; renderOverlay(); return; }
  md.pendingDelete = null;
  try {
    await api.deleteDutyLocation(id);
    state.modal.items = state.modal.items.filter((l) => l.id !== id);
    renderOverlay();
  } catch (err) { state.modal.error = err?.response?.data?.detail ?? "ลบไม่สำเร็จ"; renderOverlay(); }
};
App.saveDutyLocations = async () => {
  const md = state.modal;
  md.saving = true; md.error = null; renderOverlay();
  try {
    for (const l of md.items) {
      if (!l.name?.trim()) { md.saving = false; md.error = "ชื่อจุดเวรห้ามว่าง"; renderOverlay(); return; }
      if (l._new) await api.saveDutyLocation({ name: l.name, default_time_slot: l.default_time_slot, default_time_slots: l.default_time_slots });
      else await api.saveDutyLocation({ id: l.id, name: l.name, default_time_slot: l.default_time_slot });
    }
    md.saving = false; md.saved = true; renderOverlay();
    setTimeout(() => { App.closeOverlay(); state.dutyNotice = "บันทึกจุดเวรแล้ว"; loadDuties(); }, 500);
  } catch (e) { md.saving = false; md.error = e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ"; renderOverlay(); }
};

// ── matrix cell picker (＋ add teacher to a loc×day cell) ──────────────────
App.toggleDutyCellPicker = (e, loc, day) => {
  e?.stopPropagation();
  const cur = state.dutyCellPicker;
  state.dutyCellPicker = cur && cur.loc === loc && cur.day === day ? null
    : { loc, day, slots: [] }; // เวลาเลือกตอนมอบเวร — ไม่ติ๊กเริ่มต้น
  state.dutyCellPickerQ = "";
  renderDutyView();
  $(".duty-picker-q")?.focus?.();
};
App.dutyPickerSlot = (slot) => {
  const p = state.dutyCellPicker;
  if (!p) return;
  p.slots = p.slots.includes(slot) ? p.slots.filter((x) => x !== slot) : [...p.slots, slot];
  renderDutyView();
};
App.dutyPickerInput = (v) => {
  state.dutyCellPickerQ = v;
  state.refocusSel = ".duty-picker-q";
  renderDutyView();
};
App.dutyPickerKey = (e, loc, day) => {
  if (e.key !== "Enter") return;
  e.preventDefault?.();
  const q = state.dutyCellPickerQ.toLowerCase();
  const t = DB().teachers.filter((x) => x.is_active)
    .filter((x) => !q || `${x.teacher_code ?? ""} ${x.full_name}`.toLowerCase().includes(q))[0];
  if (t) App.addDutyToCell(loc, day, t.teacher_code ?? t.full_name);
};
App.addDutyToCell = async (loc, day, teacherKey, slots) => {
  const t = DB().teachers.find((x) => x.teacher_code === teacherKey)
    ?? DB().teachers.find((x) => x.full_name === teacherKey);
  const master = (DB().duty_locations ?? []).find((l) => l.name === loc);
  const useSlots = (slots ?? state.dutyCellPicker?.slots ?? []).filter(Boolean).length
    ? (slots ?? state.dutyCellPicker?.slots).filter(Boolean)
    : [master?.default_time_slot ?? state.duties.find((d) => (d.location ?? "").trim() === loc)?.time_slot ?? ""];
  try {
    for (const slot of useSlots) {
      await api.saveDuty({
        academic_year: state.year, term: state.term,
        teacher_code: t?.teacher_code ?? teacherKey,
        teacher_name: t?.full_name ?? teacherKey,
        location: loc, time_slot: slot,
        duty_date: day ? D.dayLabel(day) : "", day: day ?? null, notes: "",
      });
    }
    state.dutyCellPicker = null; state.dutyCellPickerQ = "";
    state.dutyNotice = `เพิ่มเวรให้ ${t?.full_name ?? teacherKey} ที่ ${loc} (${useSlots.length} กะ)`;
    await loadDuties();
  } catch (e) { state.dutyError = e?.response?.data?.detail ?? "เพิ่มเวรไม่สำเร็จ"; renderDutyView(); }
};

// ── teacher lens ────────────────────────────────────────────────────────────
App.setDutyTeacherFilter = (v) => { state.dutyTeacherFilter = v; renderDutyView(); };
App.toggleDutyTeacherRow = (k) => {
  state.expandedDutyTeacher = state.expandedDutyTeacher === k ? null : k;
  renderDutyView();
};
App.toggleDutyLocationRow = (k) => {
  state.expandedDutyLocation = state.expandedDutyLocation === k ? null : k;
  renderDutyView();
};

App.deleteDuty = async (id, e) => {
  e?.stopPropagation();
  if (state.pendingDutyDelete !== id) { state.pendingDutyDelete = id; renderDutyView(); return; }
  state.pendingDutyDelete = null;
  try {
    await api.deleteDuty(id);
    state.dutyNotice = "ลบเวรแล้ว";
    await loadDuties();
  } catch (err) { alert(err?.response?.data?.detail ?? "ลบไม่สำเร็จ"); }
};

// ── add-duty modal: เวรประจำวัน (จ–ศ) | เวรวันหยุด (calendar) ────────────────
const TH_MONTHS = ["ม.ค.","ก.พ.","มี.ค.","เม.ย.","พ.ค.","มิ.ย.","ก.ค.","ส.ค.","ก.ย.","ต.ค.","พ.ย.","ธ.ค."];

function renderDutyAddModal(m) {
  const md = state.modal;
  md.slots = md.slots ?? []; md.teachers = md.teachers ?? [];
  md.q = md.q ?? ""; md.days = md.days ?? [1,2,3,4,5];
  const locs = [...(DB().duty_locations ?? [])].sort((a,b)=>(a.order??99)-(b.order??99)||a.name.localeCompare(b.name,"th"));
  const timeOpts = ["เช้า (07:00 - 08:00)","กลางวัน (11:30 - 12:30)","เย็น (16:00 - 17:00)"];
  const tList = DB().teachers.filter((t)=>t.is_active)
    .sort((a,b)=>(a.full_name??"").localeCompare(b.full_name??"","th"));
  const isReg = md.tab === "regular";
  const hourOpts = Array.from({ length: 24 }, (_, i) => String(i).padStart(2, "0")); // 24 ชม.
  const minOpts = ["00", "15", "30", "45"];
  const hh = (v) => (v ?? "").split(":")[0] ?? "";
  const mm = (v) => (v ?? "").split(":")[1] ?? "";
  const nT = md.teachers.length, nS = md.slots.length;
  const nDays = isReg ? md.days.length : (md.calD ? 1 : 0);
  const total = nT * nS * nDays;
  const dayNames = isReg && md.days.length ? ` ในวัน${md.days.map((d)=>D.dayLabel(d)).join(", ")}` : "";
  const calY = md.calY ?? 2570, calM = md.calM ?? 0;
  const first = new Date(calY - 543, calM, 1).getDay();
  const daysIn = new Date(calY - 543, calM + 1, 0).getDate();
  const cal = `<div>
      <div class="mb-1 flex items-center justify-between text-xs">
        <button class="btn-ghost" onclick="App.dutyCalNav(-1)">‹</button>
        <strong>${TH_MONTHS[calM]} ${calY}</strong>
        <button class="btn-ghost" onclick="App.dutyCalNav(1)">›</button>
      </div>
      <div class="grid grid-cols-7 gap-0.5 text-center text-[10px] text-muted-foreground">
        ${["อา","จ","อ","พ","พฤ","ศ","ส"].map(d=>`<span>${d}</span>`).join("")}
        ${Array.from({length:first},()=>`<span></span>`).join("")}
        ${Array.from({length:daysIn},(_,i)=>`<button class="duty-cal-d ${md.calD===i+1?"duty-cal-on":""}"
          onclick="App.dutyCalPick(${i+1})">${i+1}</button>`).join("")}
      </div>
      <p class="mt-1 text-[10px] text-muted-foreground">วันที่เลือก: ${md.calD?`${md.calD} ${TH_MONTHS[calM]} ${calY} (${D.dayLabel((new Date(calY-543,calM,md.calD).getDay()||7))})`:"—"}</p>
    </div>`;
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-lg p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">เพิ่มครูอยู่เวร</h2>
        <p class="text-xs text-muted-foreground">เลือกวัน · สถานที่ · ช่วงเวลา · ครู — เทอม ${state.term}/${state.year}</p></div>

      <!-- 1. WHEN -->
      <div class="duty-form-sec">
        <div class="flex gap-1 rounded-md bg-slate-100 p-0.5 text-xs">
          <button class="seg ${isReg?"seg-active":""}" onclick="App.dutyTab('regular')">เวรประจำสัปดาห์ (จ-ศ)</button>
          <button class="seg ${!isReg?"seg-active":""}" onclick="App.dutyTab('holiday')">เวรวันหยุด/กำหนดเอง</button>
        </div>
        ${!isReg ? `<div class="mt-2">${field("เลือกวันที่ *", cal)}</div>` : `
          <div class="mt-2 flex flex-wrap items-center gap-1.5" role="group" aria-label="วันเวรซ้ำ">
            ${[1,2,3,4,5].map(d=>`<button class="duty-day-pill ${md.days.includes(d)?"duty-day-on":""}"
              aria-pressed="${md.days.includes(d)}" onclick="App.dutyDayToggle(${d})">${D.dayLabel(d)}</button>`).join("")}
          </div>`}
      </div>

      <!-- 2. WHERE -->
      <div class="duty-form-sec">
        ${field("สถานที่/จุดเวร *", `<select id="da-loc" class="cell-input">
          <option value="">— เลือกจุดเวร —</option>
          ${locs.map(l=>`<option value="${esc(l.name)}" ${md.location===l.name?"selected":""}>${esc(l.name)}</option>`).join("")}
          <option value="__new__">＋ เพิ่มสถานที่ใหม่…</option>
        </select>
        <input id="da-loc-new" class="cell-input ${md.location && !locs.some(l=>l.name===md.location)?"":"hidden"}" placeholder="ชื่อจุดเวรใหม่…" value="${md.location&&!locs.some(l=>l.name===md.location)?esc(md.location):""}">`)}
      </div>

      <!-- 3. TIME SLOTS -->
      <div class="duty-form-sec">
        <div class="mb-1.5 text-xs font-medium">ช่วงเวลา/กะ *</div>
        <div class="flex flex-wrap items-center gap-1.5" role="group" aria-label="ช่วงเวลา">
          ${timeOpts.map(o=>`<button class="duty-day-pill ${md.slots.includes(o)?"duty-day-on":""}"
            aria-pressed="${md.slots.includes(o)}" onclick="App.dutySlot('${esc(o)}')">${esc(o)}</button>`).join("")}
          <button class="duty-day-pill duty-day-shortcut" onclick="App.dutySlotShortcut()">⚡ เช้า+เย็น</button>
        </div>
        <div class="mt-1.5">
          ${md.customOpen ? `<div class="flex flex-wrap items-center gap-1.5">
              <span class="text-[10px] text-muted-foreground">เวลาเริ่ม</span>
              <select id="da-time-from-h" class="cell-input w-16" aria-label="ชั่วโมงเริ่ม">${hourOpts.map((h) => `<option ${hh(md.customFrom) === h ? "selected" : ""}>${h}</option>`).join("")}</select>
              <select id="da-time-from-m" class="cell-input w-16" aria-label="นาทีเริ่ม">${minOpts.map((x) => `<option ${mm(md.customFrom) === x ? "selected" : ""}>${x}</option>`).join("")}</select>
              <span class="text-[10px] text-muted-foreground">ถึง</span>
              <span class="text-[10px] text-muted-foreground">เวลาสิ้นสุด</span>
              <select id="da-time-to-h" class="cell-input w-16" aria-label="ชั่วโมงสิ้นสุด">${hourOpts.map((h) => `<option ${hh(md.customTo) === h ? "selected" : ""}>${h}</option>`).join("")}</select>
              <select id="da-time-to-m" class="cell-input w-16" aria-label="นาทีสิ้นสุด">${minOpts.map((x) => `<option ${mm(md.customTo) === x ? "selected" : ""}>${x}</option>`).join("")}</select>
              <span class="duty-range-preview">${md.customFrom && md.customTo ? `${esc(md.customFrom)} - ${esc(md.customTo)}` : ""}</span>
              <button class="btn-outline h-7 px-2 text-[10px]" ${md.customFrom && md.customTo ? "" : "disabled"} onclick="App.dutyTimeCommit()">＋ เพิ่มช่วงเวลา</button>
            </div>`
          : `<button class="duty-custom-link" onclick="App.dutyCustomToggle()">＋ กำหนดเวลาเอง</button>`}
        </div>
      </div>

      <!-- 4. WHO -->
      <div class="duty-form-sec">
        <div class="mb-1.5 text-xs font-medium">ครูผู้ปฏิบัติหน้าที่ (เลือกได้หลายคน) *</div>
        <datalist id="da-teachers">${tList.map(t=>`<option value="${esc(t.full_name)}">${esc(t.teacher_code??"")}</option>`).join("")}</datalist>
        <div class="tag-input duty-teachers">
          ${md.teachers.map((t,ti)=>`<span class="tag-chip" title="${esc(t.tcode??"")}">${esc(t.tname)}<button type="button" aria-label="ลบ" onclick="App.dutyTeacherRm(${ti})">×</button></span>`).join("")}
          <input class="duty-t-in" data-da-t="0" list="da-teachers" placeholder="พิมพ์ชื่อ/รหัสครู… (คั่นด้วย ,)" value="${esc(md.q)}"
            oninput="App.dutyRowType(0, this.value)" onkeydown="App.dutyRowKey(event,0)">
        </div>
        ${(md.bad?.length)?`<div class="mt-1 text-[10px] text-red-600">⚠ ไม่พบในทะเบียนครู: ${esc(md.bad.join(", "))}</div>`:""}
      </div>

      <!-- live preview -->
      <div class="duty-preview ${total?"duty-preview-on":""}">
        💡 ระบบจะบันทึก: <strong>${total} รายการ</strong>
        ${total?` (ครู ${nT} คน × ${nS} กะ${dayNames})`:" — เลือกช่วงเวลาและครูให้ครบ"}
      </div>
      ${md.error?`<div class="notice-err" role="alert">${esc(md.error)}</div>`:""}
      ${md.saved?`<div class="notice-ok" role="status">✓ บันทึกแล้ว</div>`:""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-primary" ${md.saving||md.saved||!total?"disabled":""} onclick="App.saveDutyAdd()">
          ${md.saving?"กำลังบันทึก…":`💾 บันทึก (${total} เวร)`}</button>
      </div></div></div>`;
  $("#da-loc", m).addEventListener("change", (e) => {
    if (e.target.value==="__new__"){ md.location=""; $("#da-loc-new",m)?.classList.remove("hidden"); }
    else { md.location=e.target.value; $("#da-loc-new",m)?.classList.add("hidden"); }
  });
  $("#da-loc-new", m)?.addEventListener("input",(e)=>(md.location=e.target.value));
  $$("#da-time-from-h,#da-time-from-m,#da-time-to-h,#da-time-to-m", m).forEach((el) =>
    el.addEventListener("change", () => {
      const v = (id) => $(id, m)?.value;
      md.customFrom = `${v("#da-time-from-h") ?? ""}:${v("#da-time-from-m") ?? ""}`;
      md.customTo = `${v("#da-time-to-h") ?? ""}:${v("#da-time-to-m") ?? ""}`;
      renderOverlay();
    }));
}
App.dutyTab = (t)=>{ state.modal.tab=t; renderOverlay(); };
App.dutyCalNav = (d)=>{ const md=state.modal; md.calM=(md.calM+d+12)%12; md.calY+=(md.calM===0&&d>0?1:md.calM===11&&d<0?-1:0); md.calD=null; renderOverlay(); };
App.dutyCalPick = (d)=>{ state.modal.calD=d; renderOverlay(); };
/** resolve a typed token (comma-separated) → matched teacher {tname,tcode}
 *  by full_name (exact/prefix/contains) or teacher_code; unmatched → bad. */
function dutyResolveTeacher(tok) {
  const q = tok.trim(); if (!q) return null;
  const list = DB().teachers.filter((t) => t.is_active);
  return list.find((t) => (t.full_name ?? "") === q)
    ?? list.find((t) => (t.teacher_code ?? "").toLowerCase() === q.toLowerCase())
    ?? list.find((t) => (t.full_name ?? "").startsWith(q))
    ?? list.find((t) => (t.full_name ?? "").includes(q))
    ?? { tname: q, tcode: null, _bad: true };
}
App.dutySetLocation = (v) => { state.modal.location = v; };
App.dutySlot = (v) => {
  const md = state.modal;
  const presets = ["เช้า (07:00 - 08:00)","กลางวัน (11:30 - 12:30)","เย็น (16:00 - 17:00)"];
  md.slots = md.slots ?? [];
  if (!presets.includes(v)) { // custom free-text → append
    if (!md.slots.includes(v)) md.slots.push(v);
  } else {
    md.slots = md.slots.includes(v) ? md.slots.filter((x) => x !== v) : [...md.slots, v];
  }
  renderOverlay();
};
// compat aliases (ignore legacy row index)
App.dutyRowSlot = (i, v) => App.dutySlot(v);
App.dutySlotShortcut = () => {
  const md = state.modal;
  md.slots = [...new Set([...(md.slots ?? []), "เช้า (07:00 - 08:00)", "เย็น (16:00 - 17:00)"])];
  renderOverlay();
};
App.dutyCustomToggle = () => { state.modal.customOpen = !state.modal.customOpen; renderOverlay(); };
App.dutySetTimeRange = (from, to) => { state.modal.customFrom = from; state.modal.customTo = to; };
App.dutyTimeCommit = () => {
  const md = state.modal;
  const v = md.customFrom && md.customTo ? `${md.customFrom} - ${md.customTo}` : "";
  if (v && !(md.slots ?? []).includes(v)) md.slots = [...(md.slots ?? []), v];
  md.customFrom = ""; md.customTo = "";
  renderOverlay();
};
App.dutyCustomSlot = (text) => {
  const md = state.modal;
  const v = (text ?? md.customSlot ?? "").trim();
  if (v && !(md.slots ?? []).includes(v)) md.slots = [...(md.slots ?? []), v];
  md.customSlot = "";
  renderOverlay();
};
App.dutyRowCustomSlot = (i, text) => App.dutyCustomSlot(text);
App.dutyCustomSlotKey = (e) => {
  if (e.key !== "Enter") return;
  e.preventDefault?.();
  App.dutyCustomSlot(e.target?.value ?? state.modal.customSlot);
};
App.dutyDayToggle = (d) => {
  const md = state.modal;
  md.days = md.days.includes(d) ? md.days.filter((x) => x !== d)
    : [...md.days, d].sort((a, b) => a - b);
  renderOverlay();
};
App.dutySetDays = (arr) => { state.modal.days = [...arr]; };
App.dutyTeachers = (text) => {
  const md = state.modal;
  md.teachers = md.teachers ?? []; md.bad = md.bad ?? [];
  let added = 0;
  text.split(",").map((s) => s.trim()).filter(Boolean).forEach((tok) => {
    const t = dutyResolveTeacher(tok);
    if (!t) return;
    if (t._bad) md.bad.push(t.tname);
    else if (!md.teachers.some((x) => x.tname === t.full_name)) { md.teachers.push({ tname: t.full_name, tcode: t.teacher_code }); added++; }
  });
  md.q = "";
  renderOverlay();
  return added;
};
App.dutyRowTeachers = (i, text) => App.dutyTeachers(text);
App.dutyRowType = (i, v) => {
  const md = state.modal;
  if (v.includes(",")) { App.dutyTeachers(v); renderOverlay(); return; }
  md.q = v;
};
App.dutyRowKey = (e, i) => {
  if (e.key !== "Enter") return;
  e.preventDefault?.();
  App.dutyTeachers(state.modal.q ?? "");
  renderOverlay();
};
App.dutyTeacherRm = (i, ti) => { state.modal.teachers?.splice(ti ?? i, 1); renderOverlay(); };

App.saveDutyAdd = async () => {
  const md = state.modal;
  const days = md.tab==="regular" ? (md.days??[1,2,3,4,5]) : [md.calD];
  const total = (md.teachers?.length??0) * (md.slots?.length??0) * days.length;
  if (!md.location.trim()) { md.error="กรุณาเลือกสถานที่"; renderOverlay(); return; }
  if (!(md.slots?.length??0)) { md.error="เลือกช่วงเวลาอย่างน้อย 1 กะ"; renderOverlay(); return; }
  if (!(md.teachers?.length??0)) { md.error="เลือกครูอย่างน้อย 1 คน"; renderOverlay(); return; }
  if (md.tab==="regular" && !days.length) { md.error="เลือกวันอย่างน้อย 1 วัน"; renderOverlay(); return; }
  if (md.tab!=="regular" && md.calD==null) { md.error="เลือกวันที่จากปฏิทิน"; renderOverlay(); return; }
  md.saving=true; md.error=null; renderOverlay();
  try {
    for (const slot of md.slots) {
      for (const te of md.teachers) {
        const t = DB().teachers.find(x=>x.teacher_code===te.tcode) ?? DB().teachers.find(x=>x.full_name===te.tname);
        const base={academic_year:state.year,term:state.term,teacher_code:t?.teacher_code??te.tcode??te.tname,
          teacher_name:t?.full_name??te.tname,location:md.location.trim(),time_slot:slot,notes:""};
        if (md.tab==="regular") {
          for (const day of days)
            await api.saveDuty({...base,duty_date:D.dayLabel(day),day,duty_type:"regular"});
        } else {
          const y=md.calY-543, date=`${y}-${String(md.calM+1).padStart(2,"0")}-${String(md.calD).padStart(2,"0")}`;
          await api.saveDuty({...base,duty_date:date,
            day:(new Date(y,md.calM,md.calD).getDay()||7),duty_type:"holiday"});
        }
      }
    }
    md.saving=false; md.saved=true; renderOverlay();
    state.dutyNotice=`เพิ่มเวรแล้ว ${total} เวร`;
    setTimeout(()=>{App.closeOverlay(); loadDuties();},450);
  } catch(e){ md.saving=false; md.error=e?.response?.data?.detail??"บันทึกไม่สำเร็จ"; renderOverlay(); }
};

// ── duty edit modal ────────────────────────────────────────────────────────
function renderDutyEditModal(m) {
  const md = state.modal;
  const isEdit = !!md.editing;
  const teacherOpts = DB().teachers.filter((t) => t.is_active)
    .sort((a, b) => (a.teacher_code ?? "").localeCompare(b.teacher_code ?? ""));
  const timeOpts = ["เช้า (07:00 - 08:00)", "กลางวัน (11:30 - 12:30)", "เย็น (16:00 - 17:00)"];
  const locOpts = [...(DB().duty_locations ?? [])].sort((a, b) => (a.order ?? 99) - (b.order ?? 99));
  const dayOpts = D.DAY_OPTIONS.filter((d) => d <= 5);
  const curSlotIdx = timeOpts.indexOf(md.form.time_slot);
  const curDay = md.form.duty_date === "วันหยุด/อื่นๆ" ? "none" : String(md.form.day ?? (D.dutyDayFromText(md.form.duty_date) ?? ""));
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-md p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">${isEdit ? "แก้ไขเวร" : "เพิ่มการอยู่เวร"}</h2>
        <p class="text-xs text-muted-foreground">ครู · สถานที่ · กะ · วัน — เทอม ${state.term}/${state.year}</p></div>
      ${field("ครูผู้ปฏิบัติหน้าที่ *", `<input id="de-teacher" class="cell-input" list="de-teacher-opt" value="${esc(md.form.teacher_key)}" placeholder="พิมพ์ชื่อ/รหัสครู…">
        <datalist id="de-teacher-opt">${teacherOpts.map((t) => `<option value="${esc(t.teacher_code ?? t.full_name)}">${esc(t.full_name)}</option>`).join("")}</datalist>`)}
      ${field("สถานที่/จุดเวร *", `<select id="de-location" class="cell-input">
        <option value="">— เลือกจุดเวร —</option>
        ${locOpts.map((l) => `<option value="${esc(l.name)}" ${md.form.location === l.name ? "selected" : ""}>${esc(l.name)}</option>`).join("")}
        <option value="__new__">＋ เพิ่มสถานที่ใหม่…</option>
      </select>
      <input id="de-loc-new" class="cell-input ${md.form.location && !locOpts.some((l) => l.name === md.form.location) ? "" : "hidden"}" placeholder="ชื่อจุดเวรใหม่…" value="${md.form.location && !locOpts.some((l) => l.name === md.form.location) ? esc(md.form.location) : ""}">`)}
      ${field("วันที่ปฏิบัติหน้าที่ *", `<select id="de-date" class="cell-input">
        <option value="">— เลือกวัน —</option>
        ${dayOpts.map((d) => `<option value="${d}" ${curDay === String(d) ? "selected" : ""}>${D.dayLabel(d)}</option>`).join("")}
        <option value="none" ${curDay === "none" ? "selected" : ""}>วันหยุด/อื่นๆ</option>
      </select>`)}
      ${isEdit ? field("ช่วงเวลา/กะ *", `<select id="de-slot" class="cell-input">
        <option value="">— เลือกกะ —</option>
        ${timeOpts.map((o) => `<option value="${esc(o)}" ${md.form.time_slot === o ? "selected" : ""}>${esc(o)}</option>`).join("")}
        <option value="__custom__" ${curSlotIdx < 0 && md.form.time_slot ? "selected" : ""}>Custom… (ระบุเวลาเอง)</option>
      </select>
      <input id="de-slot-new" class="cell-input ${curSlotIdx < 0 && md.form.time_slot ? "" : "hidden"}" placeholder="เช่น 07:00 - 08:00" value="${curSlotIdx < 0 && md.form.time_slot ? esc(md.form.time_slot) : ""}">`)
      : field("ช่วงเวลา/กะ *", `<div class="flex flex-wrap gap-1.5" id="de-slot-group">
        ${timeOpts.map((o) => `<label class="slot-chip ${md.form.slots.includes(o) ? "slot-on" : ""}"><input type="checkbox" class="hidden" data-slot="${esc(o)}" ${md.form.slots.includes(o) ? "checked" : ""}>${esc(o)}</label>`).join("")}
        <label class="slot-chip ${md.form.slots.length === 3 ? "slot-on" : ""}"><input type="checkbox" class="hidden" id="de-slot-all">ทั้งวัน</label>
      </div>
      <div class="mt-1"><button class="btn-ghost h-6 px-1 text-[10px]" onclick="App.dutySlotShortcut()">⚡ เช้า + เย็น</button></div>
      <input id="de-slot-new" class="cell-input" placeholder="หรือระบุเวลาเอง เช่น 07:00 - 08:00" value="${md.form.slots.length ? "" : esc(md.form.time_slot)}">`)}
      ${field("หมายเหตุ", `<textarea id="de-notes" class="cell-input h-16" placeholder="—">${esc(md.form.notes)}</textarea>`)}
      ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
      ${md.saved ? `<div class="notice-ok" role="status">✓ บันทึกแล้ว</div>` : ""}
      <div class="flex justify-end gap-2">
        <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
        <button class="btn-primary" ${md.saving || md.saved ? "disabled" : ""} onclick="App.saveDuty()">
          ${md.saving ? "กำลังบันทึก…" : isEdit ? "💾 บันทึกเวร" : "＋ เพิ่มเวร"}</button>
      </div></div></div>`;
  $("#de-teacher", m).addEventListener("input", (e) => (md.form.teacher_key = e.target.value));
  $("#de-location", m).addEventListener("change", (e) => {
    if (e.target.value === "__new__") { md.form.location = ""; $("#de-loc-new", m)?.classList.remove("hidden"); $("#de-loc-new", m)?.focus?.(); }
    else { md.form.location = e.target.value; $("#de-loc-new", m)?.classList.add("hidden"); }
  });
  $("#de-loc-new", m)?.addEventListener("input", (e) => (md.form.location = e.target.value));
  $("#de-date", m).addEventListener("change", (e) => {
    md.form.duty_date = e.target.value === "none" ? "วันหยุด/อื่นๆ" : (e.target.value ? D.dayLabel(+e.target.value) : "");
  });
  $("#de-slot", m)?.addEventListener("change", (e) => {
    if (e.target.value === "__custom__") { md.form.time_slot = ""; $("#de-slot-new", m)?.classList.remove("hidden"); $("#de-slot-new", m)?.focus?.(); }
    else { md.form.time_slot = e.target.value; $("#de-slot-new", m)?.classList.add("hidden"); }
  });
  $("#de-slot-new", m)?.addEventListener("input", (e) => (md.form.time_slot = e.target.value));
  $("#de-slot-group", m)?.addEventListener("change", (e) => {
    if (e.target.id === "de-slot-all") {
      md.form.slots = e.target.checked ? timeOpts.slice() : [];
    } else {
      const s = e.target.dataset.slot;
      md.form.slots = e.target.checked
        ? [...new Set([...(md.form.slots ?? []), s])]
        : (md.form.slots ?? []).filter((x) => x !== s);
    }
    if (md.form.slots.length) md.form.time_slot = md.form.slots[0];
    renderOverlay();
  });
  $("#de-notes", m).addEventListener("input", (e) => (md.form.notes = e.target.value));
}

App.saveDuty = async () => {
  const md = state.modal;
  if (!md.form.teacher_key) { md.error = "กรุณาเลือกครู"; renderOverlay(); return; }
  if (!md.form.location.trim()) { md.error = "กรุณาระบุสถานที่"; renderOverlay(); return; }
  const t = DB().teachers.find((x) => x.teacher_code === md.form.teacher_key)
    ?? DB().teachers.find((x) => x.full_name === md.form.teacher_key);
  md.saving = true; md.error = null; renderOverlay();
  try {
    const slots = (!md.editing && (md.form.slots ?? []).length) ? md.form.slots
      : [md.form.time_slot].filter(Boolean);
    if (!slots.length && !md.editing) { md.saving = false; md.error = "เลือกกะอย่างน้อย 1 กะ"; renderOverlay(); return; }
    for (const slot of slots) {
      await api.saveDuty({
        id: state.editingDuty?.id,
        academic_year: state.year, term: state.term,
        teacher_code: t?.teacher_code ?? md.form.teacher_key,
        teacher_name: t?.full_name ?? md.form.teacher_key,
        location: md.form.location.trim(), time_slot: slot.trim(),
        duty_date: md.form.duty_date.trim(), day: D.dutyDayFromText(md.form.duty_date),
        notes: md.form.notes.trim(),
      });
    }
    md.saving = false; md.saved = true; renderOverlay();
    setTimeout(() => { App.closeOverlay(); loadDuties(); }, 500);
  } catch (e) {
    md.saving = false; md.error = e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ — ลองอีกครั้ง"; renderOverlay();
  }
};

// ── duty import (Excel/TSV — 5-col template) ───────────────────────────────
App.pickDutyFile = (e) => {
  e?.stopPropagation();
  const inp = document.createElement("input");
  inp.type = "file"; inp.accept = ".xlsx,.xls,.csv,.tsv,.txt";
  inp.onchange = async (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    let rows = [];
    try {
      if (/\.(xlsx|xls)$/i.test(file.name) && window.XLSX) {
        const wb = XLSX.read(await file.arrayBuffer(), { type: "array" });
        const ws = wb.Sheets[wb.SheetNames[0]];
        rows = D.parseDutyAoa(XLSX.utils.sheet_to_json(ws, { header: 1 }));
      } else {
        rows = D.parseDutyCsv(await file.text());
      }
    } catch { state.dutyError = "อ่านไฟล์ไม่สำเร็จ"; renderDutyView(); return; }
    if (!rows.length) { state.dutyError = "ไม่พบแถวข้อมูลเวรในไฟล์"; renderDutyView(); return; }
    App.openDutyImport(rows);
  };
  inp.click();
};

App.openDutyPaste = () => {
  state.drawer = null; state.dutyMenuOpen = false;
  App.openDutyImport([], "paste");
};

/** mark _errs/_dup on parsed duty rows — enrich against the roster first so
 *  the preview shows whether each teacher actually exists in the school. */
function markDutyRows(rows) {
  D.enrichDutyRowsFromMaster(rows);
  const termDuties = DB().duties.filter((d) => d.term_id === `${state.year}/${state.term}` && d.is_active);
  const seen = new Set();
  rows.forEach((r) => {
    r._errs = r._errs ?? [];   // enrich may already have pushed unknown-teacher
    r._dup = false;
    if (!r.location?.trim()) r._errs.push("ไม่มีสถานที่");
    if (!r._matched && !(r.teacher_code ?? "").trim() && !(r.teacher_name ?? "").trim())
      r._errs.push("ไม่มีครู");
    const k = `${(r.teacher_code ?? "").toLowerCase()}|${(r.location ?? "").toLowerCase()}|${(r.time_slot ?? "").toLowerCase()}|${r.day}`;
    if (!r._errs.length) {
      if (seen.has(k)) r._errs.push("ซ้ำในไฟล์");
      else {
        seen.add(k);
        if (termDuties.some((d) =>
          (d.teacher_code ?? "").toLowerCase() === (r.teacher_code ?? "").toLowerCase()
          && (d.location ?? "").toLowerCase() === (r.location ?? "").toLowerCase()
          && (d.time_slot ?? "").toLowerCase() === (r.time_slot ?? "").toLowerCase()
          && d.day === r.day)) r._dup = true;
      }
    }
  });
}

App.openDutyImport = (rows, source = "file") => {
  state.drawer = null;
  markDutyRows(rows);
  state.modal = { type: "duty-import", source, rows, text: "", working: false, error: null };
  renderOverlay();
};

App.dutyPasteInput = (e) => {
  const md = state.modal;
  md.text = e.target.value;
  md.rows = D.parseDutyCsv(md.text);
  markDutyRows(md.rows);
  const pv = $("#di-preview");
  if (pv) pv.innerHTML = dutyImportPreviewHtml(md);
};

function dutyImportPreviewHtml(md) {
  const ok = md.rows.filter((r) => !r._errs.length && !r._dup).length;
  const bad = md.rows.filter((r) => r._errs.length).length;
  const dups = md.rows.filter((r) => r._dup).length;
  return `
    <p class="text-xs text-muted-foreground">ตรวจพบ ${md.rows.length} แถว · นำเข้าได้ ${ok} · ข้าม (ซ้ำ) ${dups} · ผิดพลาด ${bad} — เทอม ${state.term}/${state.year}</p>
    ${md.rows.length ? `<div class="max-h-80 space-y-1.5 overflow-y-auto pr-1">
      ${md.rows.map((r) => `<div class="flex flex-wrap items-center gap-2 rounded border px-3 py-2 text-xs
        ${r._errs.length ? "border-red-200 bg-red-50" : r._dup ? "bg-slate-50 opacity-60" : "bg-card"}">
        <span class="font-medium">${esc(r.teacher_name ?? "—")}</span>
        ${r.teacher_code ? `<span class="font-mono text-[10px] text-muted-foreground">[${esc(r.teacher_code)}]</span>` : ""}
        <span class="text-muted-foreground">${esc(r.location ?? "—")}</span>
        ${badge(`${r.duty_date || (r.day ? D.dayLabel(r.day) : "?")} · ${r.time_slot || "—"}`, "badge-outline")}
        <span class="ml-auto">${r._errs.length
          ? badge(r._errs.join(", "), "badge-destructive")
          : r._dup ? badge("ซ้ำกับเดิม", "badge-muted") : badge("พร้อมนำเข้า", "badge-success")}</span>
      </div>`).join("")}
    </div>` : `<p class="text-xs text-muted-foreground">ยังไม่มีข้อมูล — วางรายการเวร หรือเลือกไฟล์จากเมนูด้านบน</p>`}
    ${md.error ? `<div class="notice-err" role="alert">${esc(md.error)}</div>` : ""}
    <div class="flex justify-end gap-2">
      <button class="btn-outline" onclick="App.closeOverlay()">ยกเลิก</button>
      <button class="btn-primary" ${md.working || ok === 0 ? "disabled" : ""} onclick="App.saveDutyImport()">
        ${md.working ? "กำลังนำเข้า…" : `นำเข้า ${ok} เวร`}</button>
    </div>`;
}

function renderDutyImportModal(m) {
  const md = state.modal;
  const isPaste = md.source === "paste";
  m.innerHTML = `<div class="overlay-backdrop">
    <div class="overlay-modal w-full max-w-2xl p-5 space-y-4">
      <div><h2 class="text-lg font-semibold">นำเข้าตารางครูเวร${isPaste ? " (วางข้อความ)" : "จากไฟล์"}</h2>
        <p class="text-xs text-muted-foreground">5 คอลัมน์: ${D.DUTY_GRID_HEADERS.join(" · ")}</p></div>
      ${isPaste ? `
        <div>
          <label class="mb-1 block text-xs font-medium">วางรายการเวร — ทีละบรรทัด (ตามเทมเพลต 5 คอลัมน์ คั่นด้วย comma/tab)</label>
          <textarea id="di-text" class="cell-input h-36 font-mono text-xs" placeholder="K001, ประตูหน้าโรงเรียน (จุด 1), เช้า (07:00 - 08:00), จันทร์, &#10;สมหญิง รักดี, โรงอาหาร, กลางวัน, อังคาร, เสริมเวรกลางวัน">${esc(md.text)}</textarea>
        </div>` : ""}
      <div class="flex items-center gap-2">
        <button class="btn-outline h-7 px-2 text-xs" onclick="App.downloadDutyTemplate()">⬇ ดาวน์โหลดเทมเพลต</button>
        <span class="text-[10px] text-muted-foreground">รหัสครู/ชื่อครูต้องตรงกับทะเบียนครู — ระบบจะตรวจสอบในพรีวิว</span>
      </div>
      <div id="di-preview" class="space-y-3">${dutyImportPreviewHtml(md)}</div>
    </div></div>`;
  if (isPaste) {
    const ta = $("#di-text", m);
    ta?.addEventListener("input", App.dutyPasteInput);
    ta?.focus?.();
  }
}

App.downloadDutyTemplate = () => {
  if (window.XLSX) {
    const wb = XLSX.utils.aoa_to_workbook(D.dutyTemplateAoa());
    XLSX.writeFile(wb, "duty_template.xlsx");
  } else {
    const tsv = D.dutyTemplateAoa().map((r) => r.join("\t")).join("\n");
    const blob = new Blob(["﻿" + tsv], { type: "text/tab-separated-values;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "duty_template.tsv"; a.click();
    URL.revokeObjectURL(a.href);
  }
};

App.saveDutyImport = async () => {
  const md = state.modal;
  md.working = true; renderOverlay();
  try {
    const items = md.rows.filter((r) => !r._errs.length && !r._dup).map((r) => ({
      teacher_code: r.teacher_code, teacher_name: r.teacher_name,
      location: r.location, time_slot: r.time_slot,
      duty_date: r.duty_date, day: r.day, notes: r.notes,
    }));
    const res = await api.bulkCreateDuties({ academic_year: state.year, term: state.term, items });
    const d = res.data;
    App.closeOverlay();
    state.dutyNotice = `นำเข้าแล้ว ${d.created.length} เวร` +
      (d.skipped.length ? ` · ข้าม ${d.skipped.length} (ซ้ำ)` : "") +
      (d.errors.length ? ` · ผิดพลาด ${d.errors.length}` : "") +
      (d.warnings.length ? ` · ${d.warnings.length} คำเตือน` : "");
    state.dutyViewMode = "matrix"; // show coverage immediately after import
    await loadDuties();
  } catch (e) {
    md.working = false; md.error = e?.response?.data?.detail ?? "นำเข้าไม่สำเร็จ"; renderOverlay();
  }
};

// ══════════════════════════ wiring + init ═════════════════════════════════
function reloadCurrent() {
  if (state.section === "roster") loadRoster();
  if (state.section === "grid") loadGrid();
  if (state.section === "history") loadHistory();
  if (state.section === "duty") loadDuties();
  if (state.section === "rooms") loadRooms();
  if (state.section === "subjects") loadSubjects();
  if (state.section === "activities") loadActivities();
  if (state.section === "home") renderHome();
}

function bind() {
  $("#sel-school").addEventListener("change", (e) => {
    state.school_id = e.target.value;
    state.roster = []; state.rows = []; state.snapshots = []; state.subjects = [];
    state.rooms = []; state.activities = []; state.duties = [];
    state.selected.clear();
    reloadCurrent();
  });
  $("#sel-year").addEventListener("change", (e) => {
    state.year = e.target.value;
    // term options depend on the year — keep the current term if the year has it
    const yt = termScopeTermsOf(state.year);
    if (!yt.includes(state.term)) state.term = yt[0] ?? "1";
    $("#sel-term").innerHTML = yt
      .map((t) => `<option value="${t}" ${t === state.term ? "selected" : ""}>${termLabel(t)}</option>`).join("");
    resetRevision();
  });
  $("#sel-term").addEventListener("change", (e) => { state.term = e.target.value; resetRevision(); });
  $("#btn-add-term")?.addEventListener("click", () => App.openCreateTerm());
  $("#btn-nav-toggle").addEventListener("click", () => {
    state.navCollapsed = !state.navCollapsed;
    $("#side-nav").classList.toggle("collapsed", state.navCollapsed);
  });
  $("#staff-error-retry").addEventListener("click", reloadCurrent);
}
function resetRevision() {
  state.revision = null; state.revisionLabel = null;
  // ปี/เทอม มีผลเฉพาะกลุ่ม term-scoped (registries เป็น school-wide)
  if (TERM_SCOPED.has(state.section)) reloadCurrent();
  if (state.section === "home") renderHome();
}

App.render = function () {
  renderShell();
  renderTopActions();
  if (state.section === "home") renderHome();
  else if (state.section === "roster") renderRoster();
  else if (state.section === "grid") renderGrid();
  else if (state.section === "history") renderHistory();
  else if (state.section === "rooms") renderRooms();
  else if (state.section === "subjects") renderSubjects();
  else if (state.section === "activities") renderActivities();
  else if (state.section === "duty") renderDutyView();
  renderOverlay();
};

route();
bind();
renderShell();
})();
