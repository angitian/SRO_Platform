// minimal DOM-stub smoke test for app.js — catches runtime errors headlessly.
// Run from kru-staff dir: node _smoke.js
const els = {};
function mkEl(id) {
  const classes = new Set();
  const el = {
    id, _html: "", value: "", _text: "", style: {},
    classList: {
      add: (c) => classes.add(c), remove: (c) => classes.delete(c),
      toggle: (c, f) => { if (f === undefined) { classes.has(c) ? classes.delete(c) : classes.add(c); } else if (f) classes.add(c); else classes.delete(c); },
      contains: (c) => classes.has(c), _s: classes,
    },
    addEventListener() {}, querySelector() { return mkEl(id + " >"); },
    querySelectorAll() { return []; },
  };
  Object.defineProperty(el, "innerHTML", { get: () => el._html, set: (v) => { el._html = v; } });
  Object.defineProperty(el, "textContent", { get: () => el._text, set: (v) => { el._text = v; } });
  return el;
}
const hashHandlers = {};
global.window = {};
global.document = {
  querySelector(sel) { if (sel.startsWith("#")) return (els[sel.slice(1)] ??= mkEl(sel.slice(1))); return mkEl("x"); },
  querySelectorAll() { return []; },
  addEventListener() {},
  createElement() { return { type: "", accept: "", href: "", download: "", onchange: null, click() {} }; },
};
URL.createObjectURL = () => "blob:smoke"; URL.revokeObjectURL = () => {};
global.location = { hash: "#/" };
global.navigator = {};
window.addEventListener = (t, fn) => { hashHandlers[t] = fn; };

require("./mock-data.js");
require("./mock-api.js");
require("./app.js");
const App = window.App;
const api = window.KruApi;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const nav = async (s) => { location.hash = "#/" + s; await hashHandlers.hashchange(); await sleep(900); };
const check = (name, cond) => console.log((cond ? "PASS" : "FAIL") + " " + name);

(async () => {
  check("home renders Kru Studio", els["view-home"]._html.includes("Kru Studio"));
  check("home bootstrap panel", /นำเข้าข้อมูลเริ่มต้น/.test(els["view-home"]._html)
    && /ไฟล์ภาระงาน/.test(els["view-home"]._html) && /ไฟล์คาบพิเศษ/.test(els["view-home"]._html));
  // v2.10 — prominent term-setup card above the bootstrap import panel
  check("home term-setup card", /ภาคเรียนปัจจุบัน: ปีการศึกษา 2569 \/ เทอม 1/.test(els["view-home"]._html)
    && /＋ สร้างภาคเรียนใหม่ \/ โคลนเทอมเดิม ⧉/.test(els["view-home"]._html)
    && /btn-cta/.test(els["view-home"]._html));
  check("term-setup card sits above bootstrap", els["view-home"]._html.indexOf("btn-cta")
    < els["view-home"]._html.indexOf("นำเข้าข้อมูลเริ่มต้น"));
  await nav("roster");
  check("roster has teachers", /สมชาย/.test(els["view-roster"]._html));
  await nav("grid");
  check("grid title", /ตารางภาระงานสอน/.test(els["view-grid"]._html));
  check("teacher lens is default", /App\.toggleGroup/.test(els["view-grid"]._html)
    && !/grid-row-/.test(els["view-grid"]._html));
  // v2.9 — standard action menu in title row; middle row = chips + save/refresh only
  check("grid manage dropdown in title row", /＋ จัดการภาระงาน ▾/.test(els["view-grid"]._html));
  check("no clone button in top bar", !/โคลนเทอม/.test(els["top-actions"]._html));
  // v4 — unified single-row toolbar: view seg + summary chips + search + actions
  check("grid unified toolbar", /mb-4 rounded-lg border border-slate-200 bg-white p-2\.5/.test(els["view-grid"]._html)
    && /flex items-center justify-between/.test(els["view-grid"]._html));
  check("view-mode seg in toolbar", /seg-active/.test(els["view-grid"]._html)
    && /App\.setViewMode/.test(els["view-grid"]._html) && /🏫 ช่วงชั้น/.test(els["view-grid"]._html));
  check("workload summary chips", /เกินภาระ \d+ คน/.test(els["view-grid"]._html)
    && /ปกติ \d+/.test(els["view-grid"]._html) && /คาบยังไม่ครบ \d+ คน/.test(els["view-grid"]._html));
  // v5 — exception-first metrics: label + clickable under chip
  check("workload chips exception-first", /ภาระรวมรายครู:/.test(els["view-grid"]._html)
    && /toggleWorkloadPopover\(event,'under'\)/.test(els["view-grid"]._html));
  check("toolbar actions + search", /grid-search/.test(els["view-grid"]._html)
    && /💾 บันทึกทั้งหมด/.test(els["view-grid"]._html)
    && /↻ รีเฟรช/.test(els["view-grid"]._html)
    && !/＋ เพิ่มแถว/.test(els["view-grid"]._html)
    && !/วางจาก Clipboard|วางข้อมูลจาก Clipboard/.test(els["view-grid"]._html));
  check("vibrant badge classes", /badge-overload/.test(els["view-grid"]._html)
    && /badge-normal|badge-underload/.test(els["view-grid"]._html));
  App.toggleWorkloadPopover();
  check("workload popover lists teachers", /รายชื่อครูที่เกินภาระ \(\d+ คน\)/.test(els["view-grid"]._html)
    && /\/20 คาบ/.test(els["view-grid"]._html));
  App.toggleWorkloadPopover();
  check("workload popover closes", !/รายชื่อครูที่เกินภาระ \(\d+ คน\)/.test(els["view-grid"]._html));
  check("homeroom sky badge in teacher lens", /badge-homeroom/.test(els["view-grid"]._html)
    && /ประจำชั้น/.test(els["view-grid"]._html));
  App.setGridSearch("สมชาย");
  check("grid search filters rows", /toggleGroup\('K001'\)/.test(els["view-grid"]._html)
    && !/toggleGroup\('K004'\)/.test(els["view-grid"]._html)
    && /แสดง \d+\/\d+ แถว/.test(els["view-grid"]._html));
  App.setGridSearch("");
  check("grid search cleared", /toggleGroup\('K004'\)/.test(els["view-grid"]._html));
  App.toggleGridManageMenu();
  check("manage menu 6 items + divider", /＋ เพิ่มแถวใหม่/.test(els["view-grid"]._html)
    && /📋 วางข้อมูลจาก Clipboard/.test(els["view-grid"]._html)
    && /📤 อัปโหลดไฟล์ Excel/.test(els["view-grid"]._html)
    && /📥 ดาวน์โหลดเทมเพลต Excel/.test(els["view-grid"]._html)
    && /💾 ส่งออกไฟล์ Excel/.test(els["view-grid"]._html)
    && /my-1 border-t/.test(els["view-grid"]._html));
  App.toggleGridExportSub();
  check("export submenu: all + filtered counts", /ส่งออกทั้งหมด \(\d+ แถว\)/.test(els["view-grid"]._html)
    && /ส่งออกเฉพาะที่แสดง \(\d+ แถว\)/.test(els["view-grid"]._html));
  let exportOk = true;
  try { App.exportGrid("all"); App.exportGrid("filtered"); } catch { exportOk = false; }
  check("exportGrid runs (xlsx/tsv download)", exportOk);
  App.setViewMode("table");
  // v5 — compact 7-column grid: smart pickers, no forced min-width, no
  // duplicate-master columns (รหัสครู/ชื่อ/กลุ่มสาระ/อีเมล/ห้องประจำชั้น/ห้องแล็บ)
  check("compact grid: 7 headers", /<th class="p-2">ครูผู้สอน<\/th>/.test(els["view-grid"]._html)
    && /<th class="p-2">วิชาที่สอน<\/th>/.test(els["view-grid"]._html)
    && /<th class="p-2">ห้องเรียน\/สถานที่<\/th>/.test(els["view-grid"]._html)
    && /<th class="p-2">ครูร่วมสอน<\/th>/.test(els["view-grid"]._html)
    && /<th class="p-2">จัดการ<\/th>/.test(els["view-grid"]._html));
  check("compact grid: no horizontal scroll hack", !/min-w-\[1380px\]/.test(els["view-grid"]._html));
  check("compact grid: master columns removed", !/<th class="p-2">รหัสครู<\/th>/.test(els["view-grid"]._html)
    && !/<th class="p-2">ชื่อ-นามสกุล<\/th>/.test(els["view-grid"]._html)
    && !/<th class="p-2">อีเมล<\/th>/.test(els["view-grid"]._html)
    && !/<th class="p-2">ห้องประจำชั้น<\/th>/.test(els["view-grid"]._html)
    && !/<th class="p-2">ห้องปฏิบัติการ<\/th>/.test(els["view-grid"]._html));
  check("compact grid: combobox pickers render", /role="combobox"/.test(els["view-grid"]._html)
    && /data-combo="gt-/.test(els["view-grid"]._html) && /data-combo="gs-/.test(els["view-grid"]._html)
    && /data-combo="gr-/.test(els["view-grid"]._html));
  check("compact grid: teacher meta badges", /combo-meta/.test(els["view-grid"]._html)
    && /ประจำชั้น ป\.4\/1/.test(els["view-grid"]._html));
  check("compact grid: co-teacher chips", /combo-chips/.test(els["view-grid"]._html));
  check("table mode keeps same lean middle row", !/＋ เพิ่มแถวใหม่/.test(els["view-grid"]._html)
    && /＋ จัดการภาระงาน ▾/.test(els["view-grid"]._html));
  // v5 — smart ingestion: 13-col positional parse (dbl) + master enrichment
  const _p = window.KruData.parseStaffTsv(
    "K001\tสมชาย ใจดี\t\tregular\t\tค11101\t\tป.4/1\t4\tT042,T043\t\t\tใช่");
  check("ingestion: 13-col positional parse", _p.length === 1 && _p[0].is_double_period === true
    && _p[0].secondary_teacher_codes.join(",") === "T042,T043");
  window.KruData.enrichRowsFromMaster(_p);
  check("ingestion: enrich teacher from roster", _p[0].department === "คณิตศาสตร์"
    && _p[0].homeroom_classroom === "ป.4/1" && _p[0].email === "somchai@school.ac.th");
  check("ingestion: enrich subject name from code", _p[0].subject_name === "คณิตศาสตร์");
  // v5 — multi co-teacher contract: save resolves every code into names
  const _b = await api.saveStaffBatch({ academic_year: "2599", term: "1", rows: [{
    teacher_code: "K001", first_name: "สมชาย", last_name: "ใจดี",
    subject_code: "ค11101", subject_name: "คณิตศาสตร์", classroom_name: "ป.4/1",
    periods_per_week: 4, is_double_period: false,
    secondary_teacher_codes: ["T042", "T043"], secondary_teacher_code: "T042",
  }]});
  check("multi co-teacher save", (_b.data.errors ?? []).length === 0
    && window.MockDB.assignments["2599-1"][0].subject_assignments[0]
      .secondary_teacher_names.length === 2);
  // v2.9 — notice is dismissible + cleared on refresh
  await App.uploadFile?.({ target: { files: [{ name: "empty.txt", text: async () => "" }], value: "" } });
  check("upload error notice shows ✕ dismiss", /ไม่พบแถวข้อมูลในไฟล์/.test(els["view-grid"]._html)
    && /App\.dismissNotice/.test(els["view-grid"]._html));
  App.dismissNotice();
  check("dismissNotice clears banner", !/ไม่พบแถวข้อมูลในไฟล์/.test(els["view-grid"]._html));
  await App.uploadFile?.({ target: { files: [{ name: "empty.txt", text: async () => "" }], value: "" } });
  App.refreshGrid(); await sleep(900);
  check("refresh clears notice", !/ไม่พบแถวข้อมูลในไฟล์/.test(els["view-grid"]._html));
  // v2.9 — card modes show an add-data CTA when the term is empty (2569/2 is empty in mock)
  App.setViewMode("teacher");
  App.editTerm("2569", "2");
  await sleep(900);
  check("empty term card mode shows add CTA", /ยังไม่มีภาระงานสำหรับเทอมนี้/.test(els["view-grid"]._html)
    && /＋ เพิ่มแถว/.test(els["view-grid"]._html) && /📋 วางจาก Clipboard/.test(els["view-grid"]._html)
    && /นำเข้า\/ส่งออก Excel ▾/.test(els["view-grid"]._html));
  App.editTerm("2569", "1");
  await sleep(900);
  check("populated term card mode has no add CTA", !/ยังไม่มีภาระงานสำหรับเทอมนี้/.test(els["view-grid"]._html));
  App.setViewMode("department");
  check("dept lens renders", /lens-card/.test(els["view-grid"]._html));
  App.setViewMode("band");
  check("band lens renders", /lens-card/.test(els["view-grid"]._html));
  App.setViewMode("teacher");
  check("teacher lens renders", /คาบ/.test(els["view-grid"]._html));

  // ── grid error-jump banner (partial-save rows) ──────────────────────────
  App.setViewMode("table");
  App.addRow();                       // empty row → client validation errors
  await App.saveAll?.();
  check("error-jump banner", /ข้ามไปยังแถวที่มีข้อผิดพลาด \(1\/\d+\)/.test(els["view-grid"]._html));
  let jumpOk = true;
  try { App.jumpToGridError(); App.jumpToGridError(); } catch { jumpOk = false; }
  check("jumpToGridError cycles safely", jumpOk);

  // ── revision read-only mode ──────────────────────────────────────────────
  App.openRevision("2569", "1", 1, "เทอม 1-1");
  await sleep(900);
  check("revision banner read-only", /read-only/.test(els["view-grid"]._html));
  check("revision inputs disabled", /cell-input[^>]*disabled/.test(els["view-grid"]._html));
  check("revision save disabled", /btn-primary[^>]*disabled[^>]*>💾|💾 บันทึกทั้งหมด<\/button>/.test(els["view-grid"]._html)
    || /disabled">💾/.test(els["view-grid"]._html));
  App.editTerm("2569", "1");
  await sleep(900);

  await nav("rooms");
  check("rooms view", /ทะเบียนห้อง/.test(els["view-rooms"]._html));
  check("rooms action dropdown in title row", /＋ เพิ่มห้อง ▾/.test(els["view-rooms"]._html));
  App.toggleRoomAddMenu();
  check("rooms menu standard items", /＋ เพิ่มห้องใหม่/.test(els["view-rooms"]._html)
    && /📋 วางข้อมูลจาก Clipboard/.test(els["view-rooms"]._html)
    && /📤 อัปโหลดไฟล์ Excel/.test(els["view-rooms"]._html)
    && /📥 ดาวน์โหลดเทมเพลต Excel/.test(els["view-rooms"]._html)
    && /💾 ส่งออกไฟล์ Excel/.test(els["view-rooms"]._html));
  App.closeRoomMenu();
  check("room card ป.4/1", /ป\.4\/1/.test(els["view-rooms"]._html));
  check("lab room type badge", /ห้องปฏิบัติการ/.test(els["view-rooms"]._html));
  // v2.5 — grouped sections, building row, usage link, rename tooltip
  check("homeroom section", /ห้องเรียนประจำชั้น/.test(els["view-rooms"]._html));
  check("facilities section", /ห้องปฏิบัติการ &amp; ห้องพิเศษ/.test(els["view-rooms"]._html));
  check("band group ประถมฯตอนต้น", /ประถมศึกษาตอนต้น/.test(els["view-rooms"]._html));
  check("band group มัธยมฯตอนปลาย", /มัธยมศึกษาตอนปลาย/.test(els["view-rooms"]._html));
  check("building row", /อาคาร 1/.test(els["view-rooms"]._html));
  check("previous-names tooltip", /ชื่อเดิม/.test(els["view-rooms"]._html));
  // v2.6 — compact rows, quick filter pills, delete-guard disable, collapse-all
  check("usage chip", /🔗 \d+ รายการ/.test(els["view-rooms"]._html));
  check("table headers", /รหัสห้อง/.test(els["view-rooms"]._html)
    && /ระดับชั้น\/ช่วงชั้น/.test(els["view-rooms"]._html)
    && /สถานะการใช้งาน/.test(els["view-rooms"]._html) && /จัดการ/.test(els["view-rooms"]._html));
  check("filter pills render", /ทั้งหมด/.test(els["view-rooms"]._html)
    && /ประถมต้น/.test(els["view-rooms"]._html) && /ห้องแล็บ\/พิเศษ/.test(els["view-rooms"]._html)
    && /pill-count/.test(els["view-rooms"]._html));
  check("pill active state", /pill-active/.test(els["view-rooms"]._html));
  check("delete disabled on used room", /btn-ghost text-destructive" disabled/.test(els["view-rooms"]._html));
  App.setRoomBandFilter("primary_low");
  check("band pill filters groups", /ประถมศึกษาตอนต้น/.test(els["view-rooms"]._html)
    && !/มัธยมศึกษาตอนปลาย/.test(els["view-rooms"]._html)
    && !/ห้องปฏิบัติการ &amp; ห้องพิเศษ/.test(els["view-rooms"]._html));
  App.setRoomBandFilter("facilities");
  check("facilities pill hides homerooms", /ห้องปฏิบัติการ &amp; ห้องพิเศษ/.test(els["view-rooms"]._html)
    && !/ประถมศึกษาตอนต้น/.test(els["view-rooms"]._html));
  App.setRoomBandFilter("");
  check("ทั้งหมด pill restores all", /ประถมศึกษาตอนต้น/.test(els["view-rooms"]._html)
    && /ห้องปฏิบัติการ &amp; ห้องพิเศษ/.test(els["view-rooms"]._html));
  App.setAllRoomBands(false);
  check("collapse-all hides rows", !/ป\.4\/1/.test(els["view-rooms"]._html)
    && /พับทั้งหมด|กางทั้งหมด/.test(els["view-rooms"]._html));
  App.setAllRoomBands(true);
  check("expand-all restores rows", /ป\.4\/1/.test(els["view-rooms"]._html));
  // v2.8 — room tags (special programs): seed, badges, quick filter pills
  check("room tag seed ม.1/1", window.MockDB.rooms.find((r) => r.name === "ม.1/1")?.tags?.includes("MEP")
    && window.MockDB.rooms.find((r) => r.name === "ม.4/1")?.tags?.includes("Gifted"));
  check("room tag badges render", /badge-tag/.test(els["view-rooms"]._html)
    && /🏷️ MEP/.test(els["view-rooms"]._html) && /🏷️ Gifted/.test(els["view-rooms"]._html));
  check("tag filter pill row", /โครงการพิเศษ/.test(els["view-rooms"]._html));
  check("allRoomTags helper", window.KruData.allRoomTags().includes("MEP")
    && window.KruData.allRoomTags().includes("สองภาษา")
    && window.KruData.allRoomTags().includes("Gifted"));
  App.setRoomTagFilter("MEP");
  check("tag pill filters rooms", /ม\.1\/1/.test(els["view-rooms"]._html)
    && !/ม\.4\/1/.test(els["view-rooms"]._html));
  App.setRoomTagFilter("");
  check("tag pill restore", /ม\.4\/1/.test(els["view-rooms"]._html));
  // v3 — group-by lens + unified single-row toolbar
  check("unified toolbar", /mb-3 flex items-center gap-2 rounded-lg border border-slate-200/
    .test(els["view-rooms"]._html));
  check("group-by segmented renders", /seg-active/.test(els["view-rooms"]._html)
    && /ระดับชั้น/.test(els["view-rooms"]._html) && /รวมทั้งหมด/.test(els["view-rooms"]._html));
  check("zero-count band pill hidden", !/ปฐมวัย/.test(els["view-rooms"]._html));
  App.setRoomGroupBy("building");
  check("building lens groups", /อาคาร 1 <span/.test(els["view-rooms"]._html)
    && /อาคารวิทยาศาสตร์ <span/.test(els["view-rooms"]._html));
  const bldHtml = els["view-rooms"]._html;
  check("building floors sorted", bldHtml.indexOf("ชั้น 1") < bldHtml.indexOf("ชั้น 6"));
  App.setRoomGroupBy("tag");
  check("tag lens groups", /กลุ่มห้อง MEP/.test(els["view-rooms"]._html)
    && /กลุ่มห้อง Gifted/.test(els["view-rooms"]._html)
    && /ห้องเรียนปกติ \(ไม่มีแท็ก\)/.test(els["view-rooms"]._html));
  App.setRoomGroupBy("flat");
  check("flat lens: no accordion + sortable heads", !/toggleRoomBand/.test(els["view-rooms"]._html)
    && /th-sort/.test(els["view-rooms"]._html));
  App.sortRooms("name");
  check("flat sort by name", /th-sort-active/.test(els["view-rooms"]._html));
  App.sortRooms("usage");
  App.sortRooms("usage");
  check("flat sort usage toggles", /th-sort-active/.test(els["view-rooms"]._html));
  App.setRoomGroupBy("band");
  check("band lens restored", /ประถมศึกษาตอนต้น/.test(els["view-rooms"]._html));
  // multi-checkbox tag dropdown (OR filter)
  App.toggleRoomTagMenu();
  check("tag dropdown opens", /tag-dd-item/.test(els["view-rooms"]._html));
  App.toggleRoomTag("MEP");
  check("tag dropdown OR-filter", /ม\.1\/1/.test(els["view-rooms"]._html)
    && !/ม\.4\/1/.test(els["view-rooms"]._html)
    && /โครงการ: MEP/.test(els["view-rooms"]._html));
  App.clearRoomTags();
  check("clear tag filter", /ม\.4\/1/.test(els["view-rooms"]._html));
  await nav("subjects");
  check("subjects view", /คลังวิชาเรียน/.test(els["view-subjects"]._html));
  check("subjects action dropdown in title row", /＋ เพิ่มวิชา ▾/.test(els["view-subjects"]._html));
  App.toggleSubjectAddMenu();
  check("subjects menu standard items", /＋ เพิ่มวิชาใหม่/.test(els["view-subjects"]._html)
    && /📋 วางข้อมูลจาก Clipboard/.test(els["view-subjects"]._html)
    && /📤 อัปโหลดไฟล์ Excel/.test(els["view-subjects"]._html)
    && /💾 ส่งออกไฟล์ Excel/.test(els["view-subjects"]._html));
  App.closeSubjectMenu();
  // v2.6 — pills + accordion + compact rows
  check("subject pills render (short labels)", /ทั้งหมด/.test(els["view-subjects"]._html)
    && /คณิต <span/.test(els["view-subjects"]._html) && /วิทย์ฯ <span/.test(els["view-subjects"]._html)
    && /pill-count/.test(els["view-subjects"]._html));
  // v3.2 — zero-count areas hidden, accordion keeps full official names
  check("subject empty-area pills hidden", !/การงานฯ/.test(els["view-subjects"]._html)
    && !/กิจกรรมฯ/.test(els["view-subjects"]._html) && !/ศิลปะ/.test(els["view-subjects"]._html));
  check("subject table headers", /รหัสวิชา/.test(els["view-subjects"]._html)
    && /ระดับชั้น \(ช่วงชั้น\)/.test(els["view-subjects"]._html) && /การใช้งาน/.test(els["view-subjects"]._html));
  check("subject accordion groups (full names)", /คณิตศาสตร์/.test(els["view-subjects"]._html)
    && /ภาษาไทย <span/.test(els["view-subjects"]._html));
  App.setSubjectAreaFilter("คณิตศาสตร์");
  check("subject area pill filters", /ค11101/.test(els["view-subjects"]._html)
    && !/ท11101/.test(els["view-subjects"]._html));
  App.setSubjectAreaFilter("");
  check("subject pill restore", /ท11101/.test(els["view-subjects"]._html));
  // v3 — unified toolbar: pills + collapse + search in one row
  check("subjects unified toolbar", /mb-3 flex items-center gap-2 rounded-lg border border-slate-200/
    .test(els["view-subjects"]._html) && /subject-search/.test(els["view-subjects"]._html)
    && /toggleAllSubjectAreas/.test(els["view-subjects"]._html));
  // v3.1 — subject special-program tags: seed, badges, dropdown, tag lens
  check("subject tag seed", window.KruData.allSubjectTags().includes("MEP")
    && window.KruData.allSubjectTags().includes("Gifted"));
  check("subject tag badges", /badge-tag/.test(els["view-subjects"]._html)
    && /🏷️ MEP/.test(els["view-subjects"]._html));
  check("subjects group-by seg", /setSubjectGroupBy/.test(els["view-subjects"]._html)
    && /กลุ่มสาระ/.test(els["view-subjects"]._html) && /โครงการ/.test(els["view-subjects"]._html));
  App.toggleSubjectTagMenu();
  check("subject tag dropdown opens", /tag-dd-item/.test(els["view-subjects"]._html));
  App.toggleSubjectTag("MEP");
  check("subject tag OR-filter", /ภาษาอังกฤษ/.test(els["view-subjects"]._html)
    && !/ค11101/.test(els["view-subjects"]._html)
    && /โครงการ: MEP/.test(els["view-subjects"]._html));
  App.clearSubjectTags();
  check("subject tags cleared", /ค11101/.test(els["view-subjects"]._html));
  App.setSubjectGroupBy("tag");
  check("subject tag lens", /กลุ่มวิชา MEP/.test(els["view-subjects"]._html)
    && /กลุ่มวิชา Gifted/.test(els["view-subjects"]._html)
    && /วิชาปกติ \(ไม่มีแท็ก\)/.test(els["view-subjects"]._html));
  App.setSubjectGroupBy("area");
  check("subject area lens restored", /toggleSubjectArea/.test(els["view-subjects"]._html));
  // ── subjects add-menu + paste import modal ─────────────────────────────
  App.toggleSubjectAddMenu();
  check("subjects add-menu dropdown (in-page, not top bar)", /＋ เพิ่มวิชาใหม่/.test(els["view-subjects"]._html)
    && !/เพิ่มวิชา/.test(els["top-actions"]._html));
  App.toggleSubjectAddMenu();
  App.openSubjectPaste();
  check("subject paste modal", /นำเข้าวิชาเป็นกลุ่ม/.test(els["modal-root"]._html)
    && /si-text/.test(els["modal-root"]._html));
  App.closeOverlay();
  await nav("activities");
  check("activities view", /กิจกรรมพิเศษ/.test(els["view-activities"]._html));
  check("activities action dropdown in title row", /＋ เพิ่มกิจกรรมพิเศษ ▾/.test(els["view-activities"]._html));
  App.toggleActivityAddMenu();
  check("activities menu standard items", /＋ เพิ่มกิจกรรมใหม่/.test(els["view-activities"]._html)
    && /📋 วางข้อมูลจาก Clipboard/.test(els["view-activities"]._html)
    && /📤 อัปโหลดไฟล์ Excel/.test(els["view-activities"]._html)
    && /💾 ส่งออกไฟล์ Excel/.test(els["view-activities"]._html));
  App.closeActivityMenu();
  let pageExpOk = true;
  try { App.exportRooms("all"); App.exportSubjects("filtered"); App.exportActivities("all"); } catch { pageExpOk = false; }
  check("exportRooms/Subjects/Activities run", pageExpOk);
  check("activity seed scout", /ลูกเสือ/.test(els["view-activities"]._html));
  // v2.6 — compact activity table
  check("activity table headers", /ชื่อกิจกรรม/.test(els["view-activities"]._html)
    && /วัน\/คาบ/.test(els["view-activities"]._html) && /ครูผู้สอน/.test(els["view-activities"]._html));
  check("activity fixed badge", /📌 ตรึงคาบ/.test(els["view-activities"]._html)
    && /badge-fixed/.test(els["view-activities"]._html));
  check("activity day-period text", /พุธ คาบ 6/.test(els["view-activities"]._html));
  // v3 — unified toolbar + band pills filter
  check("activities unified toolbar", /mb-3 flex items-center gap-2 rounded-lg border border-slate-200/
    .test(els["view-activities"]._html) && /activity-search/.test(els["view-activities"]._html));
  check("activities band pills", /ประถมต้น/.test(els["view-activities"]._html)
    && /pill-count/.test(els["view-activities"]._html));
  App.setActivityBandFilter("primary_low");
  check("activities band filter", /ลูกเสือ/.test(els["view-activities"]._html)
    && !/ศักยภาพ/.test(els["view-activities"]._html) && !/อาชีพ/.test(els["view-activities"]._html));
  App.setActivityBandFilter("");
  check("activities band filter restore", /ศักยภาพ/.test(els["view-activities"]._html));
  // v3.1 — activity special-program tags: seed, badges, dropdown, tag lens
  check("activity tag seed", window.KruData.allActivityTags().includes("MEP")
    && window.KruData.allActivityTags().includes("Gifted"));
  check("activity tag badges", /🏷️ Gifted/.test(els["view-activities"]._html)
    && /🏷️ MEP/.test(els["view-activities"]._html));
  check("activities group-by seg", /setActivityGroupBy/.test(els["view-activities"]._html));
  App.toggleActivityTagMenu();
  check("activity tag dropdown opens", /tag-dd-item/.test(els["view-activities"]._html));
  App.toggleActivityTag("MEP");
  check("activity tag OR-filter", /อาชีพ/.test(els["view-activities"]._html)
    && !/ลูกเสือ/.test(els["view-activities"]._html));
  App.clearActivityTags();
  App.setActivityGroupBy("tag");
  check("activity tag lens", /กลุ่มกิจกรรม MEP/.test(els["view-activities"]._html)
    && /กิจกรรมปกติ \(ไม่มีแท็ก\)/.test(els["view-activities"]._html));
  App.setActivityGroupBy("band");
  check("activity band lens restored", /toggleActivityBand/.test(els["view-activities"]._html));
  // ── activities add-menu + paste import modal ────────────────────────────
  App.toggleActivityAddMenu();
  check("activities add-menu dropdown (in-page, not top bar)", /＋ เพิ่มกิจกรรมใหม่/.test(els["view-activities"]._html)
    && !/เพิ่มกิจกรรม/.test(els["top-actions"]._html));
  App.toggleActivityAddMenu();
  App.openActivityPaste();
  check("activity paste modal", /นำเข้ากิจกรรมพิเศษ \(วางข้อความ\)/.test(els["modal-root"]._html)
    && /ai-text/.test(els["modal-root"]._html));
  App.closeOverlay();
  await nav("history");
  check("history view", /เวอร์ชัน/.test(els["view-history"]._html));
  check("history snapshot button", /สร้าง Snapshot ใหม่/.test(els["view-history"]._html));
  check("history clone button (relocated)", /⧉ โคลนเทอม/.test(els["view-history"]._html)
    && !/โคลนเทอม/.test(els["top-actions"]._html));
  App.openSnapshot();
  check("snapshot modal", /สร้าง Snapshot ใหม่/.test(els["modal-root"]._html)
    && /append-only/.test(els["modal-root"]._html));
  App.closeOverlay();
  // overlays
  App.openProfile(null);
  check("profile modal", /เพิ่มครู/.test(els["modal-root"]._html));
  check("chained action btn", /จัดภาระงานสอนต่อ/.test(els["modal-root"]._html));
  App.closeOverlay();
  App.openRoom(null);
  check("room modal", /เพิ่มห้องใหม่/.test(els["modal-root"]._html));
  App.closeOverlay();
  App.openRoomPaste();
  check("room paste import modal", /นำเข้าห้องเป็นกลุ่ม/.test(els["modal-root"]._html)
    && /ชื่อห้อง · รหัสห้อง · ประเภท · อาคาร · ชั้น/.test(els["modal-root"]._html));
  App.closeOverlay();
  App.openActivity(null);
  check("activity modal", /เพิ่มกิจกรรม/.test(els["modal-root"]._html));
  check("activity fixed toggle", /ตรึงคาบ/.test(els["modal-root"]._html));
  App.closeOverlay();
  // drawer opens from roster teacher
  await nav("roster");
  const t = window.MockDB.teachers[0];
  App.openDrawer(t.id);
  await sleep(700);
  check("drawer renders", /คาบ\/สัปดาห์/.test(els["drawer-root"]._html));
  check("drawer has lab field", /ห้องปฏิบัติการ/.test(els["drawer-root"]._html));
  App.closeOverlay();

  // ── chained-flow seam: profile save → drawer on the new teacher ──────────
  const res = await api.saveStaffProfile({
    academic_year: "2569", term: "1",
    teacher: { teacher_code: "K900", first_name: "ทดสอบ", last_name: "ลิ้นชัก", department: "คณิตศาสตร์" },
    homeroom_classrooms: ["ป.4/2"],
  });
  App.openDrawer(res.data.teacher_id);
  await sleep(700);
  check("chained drawer on new teacher", /ทดสอบ ลิ้นชัก/.test(els["drawer-root"]._html));
  App.closeOverlay();

  // room + activity API seams (form binding needs a real DOM)
  const rc = await api.createRoom({ name: "ห้องจัดการแข่งขัน", room_type: "special" });
  check("createRoom returns room", !!rc.data.room?.id);
  const sa = await api.saveSpecialActivity({
    name: "ชุมนุมหนังสือ", band: "primary_low", day: 4, periods: [7], periods_count: 1,
    teacher_ids: [window.MockDB.teachers[0].id], fixed_periods: true,
    academic_year: "2569", term: "1",
  });
  check("saveSpecialActivity returns activity", !!sa.data.activity?.id);
  // duplicate room name is correctly rejected
  let dupRejected = false;
  try { await api.createRoom({ name: "ห้องจัดการแข่งขัน", room_type: "special" }); }
  catch { dupRejected = true; }
  check("duplicate room name rejected", dupRejected);

  // ── room schema v2.5 — building/floor + rename tracking + bulk import ────
  const rb = await api.createRoom({ name: "ป.6/3", room_code: "R603", building: "อาคาร 1", floor: "6" });
  check("createRoom keeps building/floor", rb.data.room?.building === "อาคาร 1" && rb.data.room?.floor === "6");
  check("createRoom auto-derives band/level", rb.data.room?.room_type === "homeroom" && rb.data.room?.grade_level === 6 && rb.data.room?.band === "primary_high");
  const upd = await api.updateRoom(rb.data.room.id, { name: "ป.6/3 ใหม่", academic_year: "2569", term: "1" });
  check("rename records previous_names", upd.data.room?.previous_names?.[0]?.name === "ป.6/3"
    && upd.data.room?.previous_names?.[0]?.academic_year === "2569" && upd.data.room?.name === "ป.6/3 ใหม่");
  const bulk = await api.bulkCreateRooms({ items: [
    { name: "ป.6/3 ใหม่", room_code: "R603" },                                        // dup → skipped
    { name: "ห้องปฏิบัติการชีวะ", room_code: "LAB05", room_type: "lab", building: "อาคารวิทยาศาสตร์", floor: "3" },
    { name: "" },                                                                     // invalid → error
  ] });
  check("bulkCreateRooms creates+skips+errors", bulk.data.created.length === 1
    && bulk.data.skipped.length === 1 && bulk.data.errors.length === 1);
  const parsed = window.KruData.parseRoomCsv(
    "ป.1/1, อาคาร 1, ชั้น 1\nห้องคอมพิวเตอร์ 1, อาคาร 2, ชั้น 3\nR501, ป.5/1, ห้องเรียนประจำชั้น");
  check("parseRoomCsv positional", parsed.length === 3
    && parsed[0].room_type === "homeroom" && parsed[0].grade_level === 1
    && parsed[0].band === "primary_low" && parsed[0].building === "อาคาร 1" && parsed[0].floor === "1"
    && parsed[1].room_type === "lab");
  const parsedTpl = window.KruData.parseRoomCsv(
    "ชื่อห้อง,รหัสห้อง,ประเภท,อาคาร,ชั้น\nป.4/2,R402,ห้องเรียนประจำชั้น,อาคาร 1,ชั้น 4");
  check("parseRoomCsv header-mapped", parsedTpl.length === 1
    && parsedTpl[0].room_code === "R402" && parsedTpl[0].building === "อาคาร 1" && parsedTpl[0].floor === "4");
  check("early_childhood band", window.KruData.gradeBandFromClassroom("อ.2/1") === "early_childhood"
    && window.KruData.GRADE_BAND_FULL_LABELS.early_childhood === "ปฐมวัย");

  // ── activity-file import seam (ตัวอย่างคาบพิเศษ.xlsx — 7 cols) ──────────
  const actRows = window.KruData.parseActivityCsv(
    "ชื่อกิจกรรม\tช่วงชั้น/ห้อง\tวัน\tคาบ\tจำนวนคาบ\tครูผู้สอน\tตรึงคาบ\n" +
    "ลูกเสือ\tป.1,ป.2,ป.3\tพุธ\t6\t1\tอ.สมชาย ใจดี\tTrue\n" +
    "ชุมนุมวิทยาศาสตร์\tป.4,ป.5,ป.6\tศุกร์\t6,7\t2\tอ.สมชาย ใจดี, Mr. Brown\tFalse");
  check("parseActivityCsv 7-col", actRows.length === 2
    && actRows[0].band === "primary_low" && actRows[0].day === 3
    && actRows[0].periods.join() === "6" && actRows[0].fixed_periods === true
    && actRows[0].teacher_names[0] === "สมชาย ใจดี"
    && actRows[1].day === 5 && actRows[1].periods.length === 2
    && actRows[1].fixed_periods === false);
  App.openActivityImport(actRows);
  check("activity import preview", /นำเข้ากิจกรรมพิเศษจากไฟล์/.test(els["modal-root"]._html));
  App.closeOverlay();
  const bulkAct = await api.bulkCreateActivities({ academic_year: "2569", term: "1", items: [
    actRows[0],   // dup of seed sp-001 (ลูกเสือ · primary_low · พุธ · คาบ 6) → skipped
    actRows[1],   // new → created with auto_created
    { name: "กิจกรรมพิเศษทดสอบ" }, // invalid — no day/periods → errors
  ] });
  check("bulkCreateActivities skip/create/error", bulkAct.data.created.length === 1
    && bulkAct.data.skipped.length === 1 && bulkAct.data.errors.length === 1
    && bulkAct.data.created[0].auto_created === true);

  // ── subject import parser + bulk API (contract v2.7) ────────────────────
  const subjRows = window.KruData.parseSubjectCsv(
    "ชื่อวิชา,รหัสวิชา,กลุ่มสาระ,ระดับชั้น,ครูผู้สอน\n" +
    "คณิตศาสตร์,ค11101,คณิตศาสตร์,ป.1,อ.สมชาย ใจดี\n" +
    "วิทยาศาสตร์,ว11101,วิทยาศาสตร์และเทคโนโลยี,ป.1-3,อ.มาลี บุญชู");
  check("parseSubjectCsv header-mapped", subjRows.length === 2
    && subjRows[0].subject_code === "ค11101" && subjRows[0].grade_levels.join() === "1"
    && subjRows[1].grade_levels.length === 3 && subjRows[0].teacher_names[0] === "สมชาย ใจดี");
  const subjPos = window.KruData.parseSubjectCsv(
    "เทคโนโลยี\tค21111\tวิทยาศาสตร์และเทคโนโลยี\tม.1-2\t-");
  check("parseSubjectCsv positional+range", subjPos.length === 1
    && subjPos[0].grade_levels.join(",") === "7,8");
  const bulkSubj = await api.bulkCreateSubjects({ items: [
    { name: "คณิตศาสตร์", subject_code: "ค11101", grade_levels: [1] },   // dup → skipped
    { name: "ศิลปะใหม่ทดสอบ", subject_code: "ค99401", subject_area: "ศิลปะ", grade_levels: [7], teacher_names: ["สมชาย ใจดี"] },
    { name: "" },                                                         // invalid → error
  ] });
  check("bulkCreateSubjects skip/create/error", bulkSubj.data.created.length === 1
    && bulkSubj.data.skipped.length === 1 && bulkSubj.data.errors.length === 1
    && bulkSubj.data.created[0].subject.auto_created === true);

  // ── saveStaffBatch auto-creates subjects + labeled snapshot ──────────────
  const sb = await api.saveStaffBatch({ academic_year: "2569", term: "2", rows: [
    { teacher_code: "K901", first_name: "ทดสอบ", last_name: "ออโต้สร้างวิชา",
      department: "คณิตศาสตร์", program_type: "regular", homeroom_classroom: "",
      subject_code: "ค99444", subject_name: "คณิตเสริมทดสอบ", classroom_name: "ป.4/1",
      periods_per_week: 2, secondary_teacher_code: "", email: "", lab_classroom_name: "" },
  ], label: "เทอม 2-1 (เริ่มต้น)", note: "smoke" });
  const autoSubj = window.MockDB.subjects.find((s) => s.name === "คณิตเสริมทดสอบ");
  check("saveStaffBatch auto-creates subject", !!autoSubj && autoSubj.auto_created === true
    && autoSubj.grade_levels?.[0] === 4 && autoSubj.subject_area === "คณิตศาสตร์"
    && sb.data.created_subjects === 1);
  check("saveStaffBatch labeled snapshot", window.MockDB.snapshots.some((s) =>
    s.academic_year === "2569" && s.term === "2" && s.label === "เทอม 2-1 (เริ่มต้น)"));

  // ── manual snapshot (append-only) ────────────────────────────────────────
  const revBefore = window.MockDB.snapshots.filter((s) => s.academic_year === "2569" && s.term === "2").length;
  const snap = await api.createSnapshot({ academic_year: "2569", term: "2", label: "เทอม 2-2 (เทสต์)", note: "manual" });
  check("createSnapshot appends revision", snap.data.snapshot?.label === "เทอม 2-2 (เทสต์)"
    && snap.data.snapshot?.revision_no === revBefore + 1
    && window.MockDB.revisions["2569-2"]?.[revBefore + 1] !== undefined);

  // ── dept lens unstaffed helper ───────────────────────────────────────────
  const un = window.KruData.unstaffedSubjectsByDept([
    { department: "คณิตศาสตร์", subject_name: "คณิตโดดเดี่ยว", first_name: "", last_name: "", teacher_code: "" },
    { department: "คณิตศาสตร์", subject_name: "คณิตมัธยม", first_name: "สมชาย", last_name: "ใจดี" },
  ]);
  check("unstaffedSubjectsByDept", un.get("คณิตศาสตร์")?.has("คณิตโดดเดี่ยว")
    && !un.get("คณิตศาสตร์")?.has("คณิตมัธยม"));

  // ── room tags via API + search/suggestions seam (v2.8) ──────────────────
  // v3.1 — subject/activity tags via API seam
  const sc = await api.createSubject({ name: "วิชาทดสอบแท็ก", tags: ["MEP"] });
  check("createSubject keeps tags", sc.data.subject?.tags?.includes("MEP"));
  const sup = await api.updateSubject(sc.data.subject.id, { tags: ["Gifted"] });
  check("updateSubject tags", sup.data.subject?.tags?.[0] === "Gifted");
  const act2 = await api.saveSpecialActivity({ name: "กิจกรรมทดสอบแท็ก", day: 1, periods: [1],
    periods_count: 1, academic_year: "2569", term: "1", tags: ["สองภาษา"] });
  check("saveSpecialActivity keeps tags", act2.data.activity?.tags?.includes("สองภาษา"));

  const rt = await api.createRoom({ name: "ม.1/3", room_type: "homeroom", tags: ["EP"] });
  check("createRoom keeps tags", rt.data.room?.tags?.includes("EP"));
  const updTags = await api.updateRoom(rt.data.room.id, { tags: ["EP", "ภาษาจีน"] });
  check("updateRoom tags", updTags.data.room?.tags?.join(",") === "EP,ภาษาจีน");
  check("allRoomTags includes new tag", window.KruData.allRoomTags().includes("EP"));
  const tagSearch = await api.getRooms({ q: "EP", include_inactive: true });
  check("getRooms searches tags", tagSearch.data.items.some((r) => r.name === "ม.1/3"));

  // ── CreateTermModal + createTerm (v2.8 / v2.10 labels) ───────────────────
  App.openCreateTerm();
  check("create-term modal renders", /สร้างภาคเรียนใหม่ \/ โคลนเทอมเดิม/.test(els["modal-root"]._html)
    && /กลยุทธ์การตั้งต้นข้อมูล/.test(els["modal-root"]._html)
    && /โคลนข้อมูลจากภาคเรียนเดิม/.test(els["modal-root"]._html)
    && /สร้างภาคเรียนเปล่า/.test(els["modal-root"]._html));
  check("create-term clone options", /ครูและบทบาท \(Staff & Roles\)/.test(els["modal-root"]._html)
    && /ห้องเรียนและครูประจำชั้น \(Homeroom Assignments\)/.test(els["modal-root"]._html)
    && /โครงสร้างภาระงานสอน \(Teaching Load\)/.test(els["modal-root"]._html)
    && /กิจกรรมพิเศษ \(Special Activities\)/.test(els["modal-root"]._html));
  // v2.10 — per-strategy CTA buttons (clone default, then flip to clean)
  check("create-term clone CTA", /⧉ ยืนยันและโคลนข้อมูลเข้าเทอมใหม่/.test(els["modal-root"]._html));
  App.setCreateTermStrategy("clean");
  check("create-term clean CTA", /＋ สร้างเทอมเปล่าและไปที่การนำเข้าไฟล์/.test(els["modal-root"]._html));
  App.setCreateTermStrategy("clone");
  App.closeOverlay();

  const ct1 = await api.createTerm({ academic_year: "2571", term: "1", strategy: "clean" });
  check("createTerm clean slate", ct1.data.term?.academic_year === "2571" && ct1.data.term?.term === "1"
    && window.MockDB.terms.some((t) => t.academic_year === "2571" && t.term === "1")
    && (window.MockDB.assignments["2571-1"] ?? []).length === 0
    && window.MockDB.snapshots.some((s) => s.academic_year === "2571" && s.term === "1" && s.revision_no === 1));
  let dupTerm = false;
  try { await api.createTerm({ academic_year: "2571", term: "1", strategy: "clean" }); }
  catch (e) { dupTerm = /อยู่ในระบบแล้ว/.test(e?.response?.data?.detail ?? ""); }
  check("duplicate term rejected", dupTerm);
  let badYear = false;
  try { await api.createTerm({ academic_year: "abc", term: "1", strategy: "clean" }); }
  catch (e) { badYear = /4 หลัก/.test(e?.response?.data?.detail ?? ""); }
  check("bad year rejected", badYear);
  let badClone = false;
  try { await api.createTerm({ academic_year: "2571", term: "2", strategy: "clone" }); }
  catch (e) { badClone = /ต้นทาง/.test(e?.response?.data?.detail ?? ""); }
  check("clone without source rejected", badClone);
  check("failed clone leaves no term", !window.MockDB.terms.some((t) => t.academic_year === "2571" && t.term === "2"));

  // clone with granular options: staff only (no homeroom/load) + activities
  const srcCount = (window.MockDB.assignments["2569-1"] ?? []).length;
  const actSrcCount = window.MockDB.activities.filter((a) => a.academic_year === "2569" && a.term === "1" && a.is_active).length;
  const ct2 = await api.createTerm({ academic_year: "2570", term: "3", strategy: "clone",
    source_year: "2569", source_term: "1",
    clone_options: { staff_roles: true, homeroom: false, teaching_load: false, special_activities: true } });
  const clonedRows = window.MockDB.assignments["2570-3"] ?? [];
  const srcRows = window.MockDB.assignments["2569-1"] ?? [];
  check("createTerm clone staff-only", clonedRows.length === srcCount && srcCount > 0
    && clonedRows.every((a) => (a.homeroom_assignments ?? []).length === 0)
    && clonedRows.every((a) => (a.subject_assignments ?? []).length === 0)
    && clonedRows.every((a) => !srcRows.some((s) => s.id === a.id)));
  check("createTerm clones activities", ct2.data.cloned_activities === actSrcCount && actSrcCount > 0
    && window.MockDB.activities.filter((a) => a.academic_year === "2570" && a.term === "3").length === actSrcCount);
  check("clone creates snapshot", window.MockDB.snapshots.some((s) =>
    s.academic_year === "2570" && s.term === "3" && /โคลนจาก 2569\/1/.test(s.note ?? "")));

  // full clone keeps homeroom + teaching load
  const ct3 = await api.createTerm({ academic_year: "2571", term: "2", strategy: "clone",
    source_year: "2569", source_term: "1" }); // all clone_options default true
  const fullClone = window.MockDB.assignments["2571-2"] ?? [];
  check("createTerm full clone", fullClone.length === srcCount
    && fullClone.some((a) => (a.homeroom_assignments ?? []).length > 0)
    && fullClone.some((a) => (a.subject_assignments ?? []).length > 0)
    && ct3.data.cloned_activities === actSrcCount);

  // top-bar dropdowns rebuild from the terms registry
  App.render();
  check("sel-year rebuilt from terms", /2571/.test(els["sel-year"]._html) && /2567/.test(els["sel-year"]._html));

  // modal validation seam: clone strategy without a source → inline error
  App.openCreateTerm();
  await App.submitCreateTerm();
  check("submitCreateTerm requires clone source", /ต้องเลือกเทอมต้นทาง/.test(els["modal-root"]._html));
  App.closeOverlay();

  // ── duty roster (ตารางครูเวร — contract v6) ─────────────────────────────
  await nav("duty");
  check("duty view renders", /ตารางครูเวร/.test(els["view-duty"]._html));
  check("duty action bar", /📥 ดาวน์โหลดเทมเพลต Excel/.test(els["view-duty"]._html)
    && /📋 วางข้อมูล TSV \/ นำเข้า Excel ▾/.test(els["view-duty"]._html));
  check("duty view-mode seg", /setDutyViewMode/.test(els["view-duty"]._html)
    && /🗓️ เมทริกซ์สัปดาห์/.test(els["view-duty"]._html)
    && /👤 สรุปรายครู/.test(els["view-duty"]._html)
    && /▦ รายการทั้งหมด/.test(els["view-duty"]._html));
  // matrix is the default view — rows จันทร์–ศุกร์ × location columns w/ chips
  check("duty matrix default", /duty-chip/.test(els["view-duty"]._html)
    && /จันทร์/.test(els["view-duty"]._html) && /ศุกร์/.test(els["view-duty"]._html)
    && /ประตูหน้าโรงเรียน \(จุด 1\)/.test(els["view-duty"]._html)
    && /เช้า \(07:00 - 08:00\)/.test(els["view-duty"]._html)
    && /สมชาย/.test(els["view-duty"]._html));
  // duty_locations master registry
  check("duty_locations seed", (window.MockDB.duty_locations ?? []).length === 4
    && window.MockDB.duty_locations[0].id === "LOC-01"
    && window.MockDB.duty_locations.every((l) => l.default_time_slot && l.order != null));
  check("duty filters", /setDutyDayFilter/.test(els["view-duty"]._html)
    && /setDutyLocationFilter/.test(els["view-duty"]._html));
  check("duty seeded rows", /ประตูหน้าโรงเรียน \(จุด 1\)/.test(els["view-duty"]._html)
    && /โรงอาหาร/.test(els["view-duty"]._html) && /สนามเด็กเล่น/.test(els["view-duty"]._html));
  // template contract — 5 headers
  const dTpl = window.KruData.dutyTemplateAoa();
  check("duty template 5 headers", dTpl[0].join() === window.KruData.DUTY_GRID_HEADERS.join()
    && dTpl[0].length === 5);
  let dTplOk = true;
  try { App.downloadDutyTemplate(); } catch { dTplOk = false; }
  check("downloadDutyTemplate runs", dTplOk);
  // TSV parse — header-mapped + positional fallback (+ date → day)
  const dRows = window.KruData.parseDutyCsv(
    "รหัสครู/ชื่อครู\tสถานที่/จุดปฏิบัติหน้าที่\tช่วงเวลา\tวัน/วันที่\tหมายเหตุ\n" +
    "K001\tประตูหลัง\tเช้า (07:00 - 08:00)\tจันทร์\tทดสอบ\n" +
    "สมหญิง รักดี\tโรงอาหาร\tกลางวัน\t2026-10-27\t");
  check("parseDutyCsv header-mapped", dRows.length === 2
    && dRows[0].teacher_code === "K001" && dRows[0].day === 1
    && dRows[0].location === "ประตูหลัง" && dRows[0].notes === "ทดสอบ"
    && dRows[1].day === 2 && dRows[1].teacher_name === "สมหญิง รักดี");
  const dPos = window.KruData.parseDutyCsv("T042\tสนามเด็กเล่น\tเย็น\tศุกร์");
  check("parseDutyCsv positional", dPos.length === 1
    && dPos[0].teacher_code === "T042" && dPos[0].day === 5);
  // master-data enrichment — name → code, unmatched → _errs
  const enr = window.KruData.enrichDutyRowsFromMaster([
    { teacher_code: null, teacher_name: "สมชาย ใจดี", first_name: "สมชาย", last_name: "ใจดี",
      location: "ประตูหน้า", time_slot: "เช้า", duty_date: "จันทร์", day: 1, notes: "" },
    { teacher_code: null, teacher_name: "ไม่มีคนนี้", first_name: "ไม่มี", last_name: "คนนี้",
      location: "ที่ไหน", time_slot: "", duty_date: "", day: null, notes: "" },
  ]);
  check("enrichDutyRowsFromMaster", enr[0].teacher_code === "K001"
    && enr[0].teacher_name === "นายสมชาย ใจดี" && enr[0]._matched === true
    && (enr[1]._errs ?? []).length === 1);
  // paste preview modal — parse on input + summary counts
  App.openDutyPaste();
  check("duty paste modal", /นำเข้าตารางครูเวร \(วางข้อความ\)/.test(els["modal-root"]._html)
    && /di-text/.test(els["modal-root"]._html));
  App.dutyPasteInput({ target: { value:
    "K001\tประตูหลัง\tเช้า\tจันทร์\t\nสมหญิง รักดี\tโรงอาหาร\tกลางวัน\tอังคาร\t" } });
  check("duty paste preview", /ตรวจพบ 2 แถว · นำเข้าได้ 2 · ข้าม \(ซ้ำ\) 0 · ผิดพลาด 0/
    .test(els["di-preview"]._html));
  await App.saveDutyImport(); await sleep(900);
  check("duty import saved", window.MockDB.duties.some((d) => d.location === "ประตูหลัง"
      && d.teacher_code === "K001" && d.day === 1)
    && window.MockDB.duties.some((d) => d.location === "โรงอาหาร"
      && d.teacher_code === "T041" && d.day === 2)
    && /นำเข้าแล้ว 2 เวร/.test(els["view-duty"]._html));
  // import → auto-switch to matrix + auto-create unknown locations
  check("duty import auto matrix", /duty-chip/.test(els["view-duty"]._html)
    && window.MockDB.duty_locations.some((l) => l.name === "ประตูหลัง"
      && l.default_time_slot === "เช้า"));
  // teacher lens — summary counts + exception filters (computed from DB)
  App.setDutyViewMode("teacher");
  const noDutyCount = window.MockDB.teachers.filter((t) => t.is_active
    && !window.MockDB.duties.some((d) => d.is_active
      && d.teacher_code === (t.teacher_code ?? t.full_name))).length;
  check("teacher lens renders", /รหัสครู/.test(els["view-duty"]._html)
    && /จำนวนครั้ง\/สัปดาห์/.test(els["view-duty"]._html)
    && new RegExp(`ยังไม่มีเวร <span class="pill-count">${noDutyCount} คน`).test(els["view-duty"]._html));
  App.setDutyTeacherFilter("none");
  check("teacher lens none filter", /อรทัย/.test(els["view-duty"]._html)
    && !/สมชาย/.test(els["view-duty"]._html));
  App.setDutyTeacherFilter("multi");
  check("teacher lens multi filter", /สมหญิง/.test(els["view-duty"]._html)
    && !/สมชาย/.test(els["view-duty"]._html));
  App.setDutyTeacherFilter("all");
  // matrix cell add — picks up the location's default slot
  App.setDutyViewMode("matrix");
  await App.addDutyToCell("สนามเด็กเล่น", 5, "T043");
  check("matrix cell add", window.MockDB.duties.some((d) =>
    d.teacher_code === "T043" && d.location === "สนามเด็กเล่น" && d.day === 5
    && d.time_slot === "เย็น (16:00 - 17:00)" && d.is_active));
  // filters run on the raw table mode
  App.setDutyViewMode("table");
  // filters — day narrows to Monday rows (2 seeds + 1 import), location to โรงอาหาร (2)
  App.setDutyDayFilter("1");
  check("duty day filter", (els["view-duty"]._html.match(/room-row duty-row-grid/g) ?? []).length === 3
    && /แสดง 3\//.test(els["view-duty"]._html));
  App.setDutyDayFilter("");
  App.setDutyLocationFilter("โรงอาหาร");
  // 2 seeds (T041 จันทร์ + T043 อังคาร) + 1 import (T041 อังคาร) = 3
  check("duty location filter", (els["view-duty"]._html.match(/room-row duty-row-grid/g) ?? []).length === 3);
  App.clearDutyFilters();
  // edit modal + 2-step delete
  App.openDutyEdit("DUTY-001");
  check("duty edit modal", /แก้ไขเวร/.test(els["modal-root"]._html)
    && /de-teacher/.test(els["modal-root"]._html));
  App.closeOverlay();
  const delTarget = window.MockDB.duties.find((d) => d.location === "ประตูหลัง");
  App.deleteDuty(delTarget.id);
  check("duty delete arms confirm", /⚠ ยืนยันลบ\?/.test(els["view-duty"]._html));
  await App.deleteDuty(delTarget.id); await sleep(900);
  check("duty delete soft-deletes", !delTarget.is_active);
  // API seams — bulk dup/error/create + saveDuty update
  const bulkDuty = await api.bulkCreateDuties({ academic_year: "2569", term: "1", items: [
    { teacher_code: "K001", location: "ประตูหน้าโรงเรียน (จุด 1)", time_slot: "เช้า (07:00 - 08:00)", day: 1 },
    { teacher_code: "NOPE", location: "หน้าโรงเรียน", time_slot: "เช้า", day: 1 },
    { teacher_code: "T042", location: "ลานจอดรถ", time_slot: "เย็น", day: 5, notes: "" },
  ]});
  check("bulkCreateDuties skip/error/create", bulkDuty.data.created.length === 1
    && bulkDuty.data.skipped.length === 1 && bulkDuty.data.errors.length === 1);
  check("bulk auto-creates location", window.MockDB.duty_locations.some((l) =>
    l.name === "ลานจอดรถ" && l.default_time_slot === "เย็น"));
  const upDuty = await api.saveDuty({ id: "DUTY-003", location: "ประตูหลังโรงเรียน", notes: "แก้" });
  check("saveDuty update", upDuty.data.duty?.location === "ประตูหลังโรงเรียน"
    && upDuty.data.duty?.notes === "แก้");
  // per-teacher widget reflects duties — roster row + drawer dashboard
  await nav("roster");
  check("roster shows duty widget", /📌 เวร:/.test(els["view-roster"]._html));
  App.openDrawer("t-001");
  await sleep(800);
  check("drawer duty widget", /เวรของคุณสัปดาห์นี้/.test(els["drawer-root"]._html)
    && /ประตูหน้าโรงเรียน/.test(els["drawer-root"]._html));
  App.closeOverlay();
  await nav("duty");
  // v6.2 — action bar + manual add modal (create mode w/ dropdowns)
  check("duty action bar v6.2", /＋ เพิ่มการอยู่เวร/.test(els["view-duty"]._html)
    && /📍 จัดการสถานที่\/จุดเวร/.test(els["view-duty"]._html));
  App.openDutyForm(null);
  check("duty manual add modal", /เพิ่มครูอยู่เวร/.test(els["modal-root"]._html)
    && /เวรประจำสัปดาห์ \(จ-ศ\)/.test(els["modal-root"]._html)
    && /เวรวันหยุด\/กำหนดเอง/.test(els["modal-root"]._html)
    && /เพิ่มสถานที่ใหม่…/.test(els["modal-root"]._html));
  App.closeOverlay();
  // v6.2 — manage locations modal + CRUD + rename migration + delete guard
  App.openDutyLocations();
  await sleep(700);
  check("locations modal", /จัดการสถานที่\/จุดเวร/.test(els["modal-root"]._html)
    && /order 1/.test(els["modal-root"]._html));
  App.closeOverlay();
  const newLoc = await api.saveDutyLocation({ name: "ลานกีฬา", default_time_slot: "เช้า" });
  check("saveDutyLocation creates w/ order", newLoc.data.location?.order > 4
    && window.MockDB.duty_locations.some((l) => l.name === "ลานกีฬา"));
  const ren = await api.saveDutyLocation({ id: "LOC-01", name: "ประตูหน้า (ใหม่)", default_time_slot: "เช้า (07:00 - 08:00)" });
  check("saveDutyLocation renames + migrates duties", ren.data.location?.name === "ประตูหน้า (ใหม่)"
    && window.MockDB.duties.some((d) => d.location === "ประตูหน้า (ใหม่)")
    && !window.MockDB.duties.some((d) => d.location === "ประตูหน้าโรงเรียน (จุด 1)"));
  let guardRejected = false;
  try { await api.deleteDutyLocation("LOC-02"); } catch (e) { guardRejected = /ยังมีเวรผูกอยู่/.test(e?.response?.data?.detail ?? ""); }
  check("deleteDutyLocation guard", guardRejected);
  await api.deleteDutyLocation(newLoc.data.location.id);
  check("deleteDutyLocation unused ok", !window.MockDB.duty_locations.some((l) => l.id === newLoc.data.location.id));
  // v6.2 — matrix trailing add-location column + เพิ่มครู label
  App.setDutyViewMode("matrix");
  check("matrix add-location column", /เพิ่มจุดเวรใหม่/.test(els["view-duty"]._html)
    && /＋ เพิ่มครู/.test(els["view-duty"]._html));
  // v6.2 — by-location coverage view + chips
  App.setDutyViewMode("location");
  check("location lens + coverage chips", /สรุปตามพื้นที่/.test(els["view-duty"]._html)
    && /จุดเวรทั้งหมด/.test(els["view-duty"]._html)
    && /ครอบคลุม \d+\/\d+ กะ\/สัปดาห์/.test(els["view-duty"]._html)
    && /จุดที่ยังขาดครู/.test(els["view-duty"]._html));
  check("location lens missing cells", /⚠️ ขาด/.test(els["view-duty"]._html));
  App.setDutyViewMode("matrix");
  // v6.4 — add-duty modal 2 tabs + row builder + calendar
  App.openDutyForm(null);
  check("add-duty 2 tabs + builder", /เวรประจำสัปดาห์ \(จ-ศ\)/.test(els["modal-root"]._html)
    && /เวรวันหยุด\/กำหนดเอง/.test(els["modal-root"]._html)
    && /da-teachers/.test(els["modal-root"]._html) && /data-da-t/.test(els["modal-root"]._html));
  App.dutyTab("holiday");
  check("holiday tab calendar", /duty-cal-d/.test(els["modal-root"]._html)
    && /dutyCalPick/.test(els["modal-root"]._html) && /วันที่เลือก/.test(els["modal-root"]._html));
  App.closeOverlay();
  // v6.3 — in-cell multi-slot quick add → one duty row per slot
  await App.addDutyToCell("สนามเด็กเล่น", 5, "K003",
    ["เช้า (07:00 - 08:00)", "เย็น (16:00 - 17:00)"]); await sleep(900);
  check("in-cell multi-slot", window.MockDB.duties.filter((d) =>
    d.teacher_code === "K003" && d.location === "สนามเด็กเล่น" && d.day === 5
    && ["เช้า (07:00 - 08:00)", "เย็น (16:00 - 17:00)"].includes(d.time_slot)
    && d.is_active).length === 2);
  // v6.3 — chip slot badge + picker default-ticks from default_time_slots
  App.setDutyViewMode("matrix");
  check("chip slot badge", /duty-chip-slot/.test(els["view-duty"]._html)
    && /\(เช้า\)/.test(els["view-duty"]._html) && /\(เย็น\)/.test(els["view-duty"]._html));
  App.toggleDutyCellPicker(null, "สนามเด็กเล่น", 4);
  check("picker slot chips (no default tick)", /duty-picker/.test(els["view-duty"]._html)
    && /slot-chip/.test(els["view-duty"]._html)
    && !/duty-picker[\s\S]{0,400}?slot-on/.test(els["view-duty"]._html));
  // v6.3 — Enter-to-save in-cell (adds first active teacher at the cell)
  App.dutyPickerKey({ key: "Enter", preventDefault() {} }, "สนามเด็กเล่น", 4);
  await sleep(900);
  check("in-cell enter add", window.MockDB.duties.some((d) =>
    d.location === "สนามเด็กเล่น" && d.day === 4 && d.is_active
    && d.teacher_code === window.MockDB.teachers.filter((t) => t.is_active)[0].teacher_code));
  App.toggleDutyCellPicker(null, "สนามเด็กเล่น", 4); // close if still open
  // v6.3 — locations modal suggestion tags + multi-slot defaults
  App.openDutyLocations(); await sleep(700);
  check("locations suggestion tags", /ประตู 1/.test(els["modal-root"]._html)
    && /สหกรณ์/.test(els["modal-root"]._html));
  App.closeOverlay();
  const slv = await api.saveDutyLocation({ name: "สหกรณ์",
    default_time_slots: ["เช้า (07:00 - 08:00)", "เย็น (16:00 - 17:00)"] });
  check("saveDutyLocation multi-slot", slv.data.location?.default_time_slots?.length === 2
    && slv.data.location?.default_time_slot === "เช้า (07:00 - 08:00)");
  // v6.5 — multi-teacher comma tags + custom slot, one confirm → rows×teachers×days
  App.openDutyForm(null);
  App.dutySetLocation("ลานจอดรถ");
  App.dutyRowSlot(0, "เช้า (07:00 - 08:00)");
  check("multi-teacher resolve", App.dutyRowTeachers(0, "สมชาย ใจดี, สมหญิง รักดี, ไม่มีใคร") === 2);
  await App.saveDutyAdd(); await sleep(900);
  check("multi-teacher create 2×5", window.MockDB.duties.filter((d) =>
    d.is_active && d.location === "ลานจอดรถ" && d.duty_type === "regular"
    && d.time_slot === "เช้า (07:00 - 08:00)" && ["K001", "T041"].includes(d.teacher_code)).length === 10);
  // custom time range slot
  App.openDutyForm(null);
  App.dutySetLocation("สนามบาส");
  App.dutyRowSlot(0, "06:30 - 07:00");
  App.dutyRowTeachers(0, "วิชัย พูนสุข");
  await App.saveDutyAdd(); await sleep(900);
  check("custom slot saved", window.MockDB.duties.some((d) =>
    d.location === "สนามบาส" && d.time_slot === "06:30 - 07:00" && d.is_active));
  // v6.6 — multi-slot (เช้า+เย็น) in one add + day selection
  App.openDutyForm(null);
  App.dutySetLocation("สนามบาส");
  App.dutySlotShortcut(0); // เช้า+เย็น
  App.dutySetDays([1, 3]); // จันทร์ + พุธ เท่านั้น
  App.dutyRowTeachers(0, "วิชัย พูนสุข");
  await App.saveDutyAdd(); await sleep(900);
  check("multi-slot + day select", window.MockDB.duties.filter((d) =>
    d.is_active && d.location === "สนามบาส" && d.teacher_code === "K002"
    && ["เช้า (07:00 - 08:00)", "เย็น (16:00 - 17:00)"].includes(d.time_slot)
    && [1, 3].includes(d.day)).length === 4
    && !window.MockDB.duties.some((d) => d.is_active && d.location === "สนามบาส"
      && d.teacher_code === "K002" && d.day === 2
      && ["เช้า (07:00 - 08:00)", "เย็น (16:00 - 17:00)"].includes(d.time_slot)));
  // day chips render in regular tab
  App.openDutyForm(null);
  check("day chips in regular tab", /วันเวรซ้ำ/.test(els["modal-root"]._html)
    && (els["modal-root"]._html.match(/dutyDayToggle/g) ?? []).length === 5);
  // v6.7 — custom time link hidden → reveals input on toggle
  check("custom time link hidden", /＋ กำหนดเวลาเอง/.test(els["modal-root"]._html)
    && !/da-custom-slot/.test(els["modal-root"]._html));
  App.dutyCustomToggle();
  check("custom time link reveals input", /da-time-from/.test(els["modal-root"]._html)
    && /da-time-to/.test(els["modal-root"]._html));
  App.dutyCustomToggle();
  // v6.7 — live preview banner counts teachers × slots × days
  App.dutySetLocation("สนามบาส");
  App.dutySlot("เช้า (07:00 - 08:00)"); App.dutySlot("เย็น (16:00 - 17:00)");
  App.dutyTeachers("วิชัย พูนสุข, ลลิล สดใส");
  check("live preview count", /ระบบจะบันทึก: <strong>20 รายการ/.test(els["modal-root"]._html)
    && /ครู 2 คน × 2 กะ/.test(els["modal-root"]._html)
    && /💾 บันทึก \(20 เวร\)/.test(els["modal-root"]._html));
  App.closeOverlay();
  // v6.8 — native time pickers for custom slot (no manual ":" typing)
  App.openDutyForm(null);
  App.dutyCustomToggle();
  check("custom time pickers", !/type="time"/.test(els["modal-root"]._html)
    && (els["modal-root"]._html.match(/da-time-from-h|da-time-to-h/g) ?? []).length === 2
    && /เวลาเริ่ม/.test(els["modal-root"]._html) && /เวลาสิ้นสุด/.test(els["modal-root"]._html)
    && /dutyTimeCommit/.test(els["modal-root"]._html)
    && /08:00 - 16:00/.test(els["modal-root"]._html));
  App.dutySetTimeRange("08:00", "16:00");
  App.dutyTimeCommit();
  App.dutySetLocation("สนามบาส");
  App.dutyTeachers("วิชัย พูนสุข");
  await App.saveDutyAdd(); await sleep(900);
  check("custom time range saved", window.MockDB.duties.some((d) =>
    d.location === "สนามบาส" && d.time_slot === "08:00 - 16:00" && d.is_active));
  // v6.4 — regular duty = เวรซ้ำ จ–ศ (5 rows); holiday = 1 row + strip
  const cntBefore = window.MockDB.duties.filter((d)=>d.is_active).length;
  for (const day of [1,2,3,4,5])
    await api.saveDuty({academic_year:"2569",term:"1",teacher_code:"K002",
      teacher_name:"นายวิชัย พูนสุข",location:"ลานจอดรถ",time_slot:"เช้า (07:00 - 08:00)",
      duty_date:window.KruData.dayLabel(day),day,duty_type:"regular"});
  await nav("duty"); await sleep(700);
  check("regular duty = 5 rows จ–ศ",
    window.MockDB.duties.filter((d)=>d.is_active&&d.location==="ลานจอดรถ"&&d.duty_type==="regular"&&d.teacher_code==="K002").length===5);
  await api.saveDuty({academic_year:"2569",term:"1",teacher_code:"K002",
    teacher_name:"นายวิชัย พูนสุข",location:"สนามบาส",time_slot:"เย็น (16:00 - 17:00)",
    duty_date:"2026-12-05",day:new Date(2026,11,5).getDay()||7,duty_type:"holiday"});
  await nav("duty"); await sleep(700);
  check("holiday duty 1 row + strip",
    window.MockDB.duties.some((d)=>d.duty_type==="holiday"&&d.duty_date==="2026-12-05")
    && /เวรวันหยุด\/เฉพาะวันที่/.test(els["view-duty"]._html)
    && /วันหยุด/.test(els["view-duty"]._html));
  console.log("DONE");
})().catch((e) => { console.log("EXCEPTION:", e); });
