# core_system/sro_core — SRO Knowledge Graph

## วัตถุประสงค์
สร้าง Knowledge Graph แบบ SRO (Subject–Relation–Object) จากเอกสาร/ข้อความ: ตัด chunk → หา entity → สร้างความสัมพันธ์ → วิเคราะห์กราฟ → QC

## ทำไมมีโมดูลนี้
ฟีเจอร์ "analysis/sro" และ "knowledge-graph" ฝั่ง frontend ใช้กราฟนี้; แยกจาก pipeline หลักเพราะเป็น sub-system อิสระ (มี pipeline ของตัวเอง: `pipeline.py`)

## เป็นเจ้าของอะไร
- `chunker.py` — ตัดข้อความเป็น chunk
- `entity_resolver.py` (⚠️ 728 บรรทัด) — หา/จับคู่ entity
- `graph_builder.py` — สร้าง SRO triple
- `graph_analytics.py` — วิเคราะห์กราฟ (centrality, กลุ่ม)
- `quality_control.py` — QC ผลลัพธ์

## สัญญากับโมดูลอื่น
- เรียกผ่าน `app/services/sro_service.py` / `analysis_service.py` → `app/api/v1/analysis/`
- มี variant ใน `plugins/kru/sro_extractor.py` (สำหรับ Kru) — ระวัง logic ซ้ำกันสองที่
- โมเดลกราฟอยู่ใน `app/models/` (sro, entity, knowledge_graph, text_chunk)

## จุดที่เคยพัง (จำไว้)
- ระวัง entity resolution พลาด (ชื่อซ้ำ/คำพ้อง) → QC อยู่ที่นี่
- งานสกัด SRO คล้ายกับของ Kru (sro_extractor) — ถ้าแก้ logic ต้องดูทั้งสองที่
