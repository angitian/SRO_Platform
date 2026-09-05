# plugins/base — Plugin Framework

## วัตถุประสงค์
Framework สำหรับสร้าง plugin ในระบบ (ตอนนี้มี `plugins/kru`) — registry, manager, event bus, coordination, config, interface

## ทำไมมีโมดูลนี้
ADR-0001: ให้ plugin ทำงานกับ core ผ่าน interface เดียว ไม่ใช่ import ข้ามกันตรงๆ

## เป็นเจ้าของอะไร
- `plugin_interface.py` — interface ที่ plugin ต้อง implement
- `plugin_registry.py` — ลงทะเบียน/ค้นหา plugin (⚠️ 898 บรรทัด — ควรแยก)
- `plugin_manager.py` — จัดการ lifecycle (load/start/stop)
- `events.py` — event bus ให้ plugin ส่ง/รับ event กับ core
- `coordination.py`, `communication.py`, `config.py`, `schemas.py`

## สัญญากับโมดูลอื่น
- `plugins/kru` ต้อง implement interface จากที่นี่
- core_system สื่อสารกับ plugin ผ่าน event/registry — ไม่ import ตัว plugin ตรงๆ
- **ห้าม plugin import กันเองข้ามโดเมน** (ยังไม่มี import-linter บังคับ — ระวังเอง)

## จุดที่เคยพัง (จำไว้)
- Plugin config กับ env/settings สับสนได้ (config.py + app/config/settings.py) — ระวังเรื่อง "source of truth" ของ setting
