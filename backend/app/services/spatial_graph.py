"""
Spatial Graph Extraction Service for Exam Ingestion Pipeline

Ported from poc_exam_parser/test_spatial_graph_poc.py
Uses PyMuPDF (fitz) for layout parsing, regex-based line splitting,
and spatial graph building. No YOLO dependency.
"""
import re
import hashlib
import logging
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

logger = logging.getLogger(__name__)


def split_text_block(text: str, bbox: List[float]) -> List[Dict[str, Any]]:
    """
    Regex Line Splitter: Segment a single large text block into fine-grained units
    (questions, choices, parts) based on regex patterns before grid thresholding.
    Interpolates y-coordinates vertically based on line numbers.
    """
    lines = text.split('\n')
    sub_units = []
    current_lines = []
    line_indices = []

    q_pattern = re.compile(r'^\s*\d+[\.\)]\s+')
    c_pattern = re.compile(r'^\s*[a-eA-E][\.\)]\s+')
    part_pattern = re.compile(r'^\s*(Part|Directions|คำชี้แจง|คำสั่ง|จงเลือก|ตอนที่)\b', re.IGNORECASE)

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue

        starts_new = False
        if q_pattern.match(stripped) or c_pattern.match(stripped) or part_pattern.match(stripped):
            starts_new = True

        if starts_new and current_lines:
            sub_units.append((current_lines, line_indices))
            current_lines = [line]
            line_indices = [idx]
        else:
            current_lines.append(line)
            line_indices.append(idx)

    if current_lines:
        sub_units.append((current_lines, line_indices))

    y0, x0, y1, x1 = bbox
    total_lines = len(lines) if len(lines) > 0 else 1

    result_blocks = []
    for lines_list, idx_list in sub_units:
        sub_text = "\n".join(lines_list).strip()
        if not sub_text:
            continue

        start_idx = idx_list[0]
        end_idx = idx_list[-1]

        sub_y0 = y0 + (y1 - y0) * (start_idx / total_lines)
        sub_y1 = y0 + (y1 - y0) * ((end_idx + 1) / total_lines)

        result_blocks.append({
            "text": sub_text,
            "bbox": [sub_y0, x0, sub_y1, x1]
        })

    return result_blocks


def parse_pdf_to_raw_blocks(pdf_path: str) -> List[Dict[str, Any]]:
    """
    Parses PDF layout blocks and images using PyMuPDF (fitz).
    Applies the Regex Line Splitter if text blocks contain multiple questions.
    """
    try:
        import fitz
    except ImportError:
        raise ImportError("PyMuPDF (fitz) is not installed. Run: pip install pymupdf")

    logger.info("Opening PDF file: %s", Path(pdf_path).name)
    doc = fitz.open(str(pdf_path))
    raw_blocks = []
    block_id_counter = 1

    for page_idx, page in enumerate(doc):
        page_width = page.rect.width
        page_height = page.rect.height

        text_blocks = page.get_text("blocks")

        for b in text_blocks:
            x0, y0, x1, y1, text, block_no, block_type = b
            text = text.strip()
            if not text:
                continue

            q_pattern = re.compile(r'\d+[\.\)]\s+')
            c_pattern = re.compile(r'[a-eA-E][\.\)]\s+')

            lines = text.split('\n')
            if len(lines) > 1 and (any(q_pattern.search(l) for l in lines) or any(c_pattern.search(l) for l in lines)):
                split_units = split_text_block(text, [y0, x0, y1, x1])
                for unit in split_units:
                    raw_blocks.append({
                        "id": f"p{page_idx+1}_b{block_id_counter}",
                        "page": page_idx + 1,
                        "text": unit["text"],
                        "bbox_px": unit["bbox"],
                        "type": "TEXT",
                        "confidence": 1.0,
                        "page_width": page_width,
                        "page_height": page_height
                    })
                    block_id_counter += 1
            else:
                raw_blocks.append({
                    "id": f"p{page_idx+1}_b{block_id_counter}",
                    "page": page_idx + 1,
                    "text": text,
                    "bbox_px": [y0, x0, y1, x1],
                    "type": "TEXT",
                    "confidence": 1.0,
                    "page_width": page_width,
                    "page_height": page_height
                })
                block_id_counter += 1

        # Extract image bounding boxes
        try:
            image_info = page.get_image_info()
            for img_idx, img in enumerate(image_info):
                bbox = img["bbox"]
                img_id = f"img_p{page_idx+1}_{img_idx+1}"
                raw_blocks.append({
                    "id": f"p{page_idx+1}_img_{img_idx+1}",
                    "page": page_idx + 1,
                    "text": None,
                    "bbox_px": [bbox[1], bbox[0], bbox[3], bbox[2]],
                    "type": "IMAGE",
                    "confidence": 1.0,
                    "page_width": page_width,
                    "page_height": page_height,
                    "image_id": img_id
                })
        except Exception:
            pass

    return raw_blocks


def classify_block(block: Dict[str, Any], page_height: float) -> str:
    """
    Classify block based on textual content, layout coordinate boundaries, and page positions.
    """
    if block["type"] == "IMAGE":
        return "IMAGE"
    if block["type"] == "EQUATION":
        return "EQUATION"

    text = block.get("text", "") or ""
    y0, x0, y1, x1 = block["bbox_px"]

    q_pattern = re.compile(r'^\s*\d+[\.\)]\s+')
    c_pattern = re.compile(r'^\s*[a-eA-E][\.\)]\s+')
    is_question_or_choice = q_pattern.match(text) or c_pattern.match(text)

    if not is_question_or_choice:
        is_footer_pos = y0 > page_height * 0.90
        footer_keywords = ["page", "หน้า", "ลิขสิทธิ์", "ห้ามเผยแพร่", "สอบในห้อง", "ชั้นประถมศึกษา"]
        is_footer_text = any(kw in text.lower() for kw in footer_keywords) and len(text) < 100
        if is_footer_pos or (is_footer_text and y0 > page_height * 0.8):
            return "FOOTER"

    is_header_pos = y1 < page_height * 0.18 and block["page"] == 1
    header_keywords = ["school", "โรงเรียน", "exam", "ข้อสอบ", "midterm", "final", "subject", "วิชา", "คะแนน"]
    is_header_text = any(kw in text.lower() for kw in header_keywords) and len(text) < 150
    if is_header_pos or (is_header_text and y1 < page_height * 0.25):
        return "HEADER"

    part_keywords = ["part", "directions", "คำชี้แจง", "คำสั่ง", "จงเลือก", "ตอนที่"]
    is_part = any(text.lower().startswith(kw) for kw in part_keywords) or any(text.lower().strip().startswith(kw) for kw in part_keywords)
    if is_part:
        return "PART"

    return "QUESTION_AREA"


def build_document_graph(raw_blocks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Builds the Spatial Document Tree Graph using a Top-to-Bottom Lineage Stream.
    """
    pages_graph = {}
    pages = sorted(list(set(b["page"] for b in raw_blocks)))

    all_nodes = []
    embedded_objects = {}

    for page_num in pages:
        page_blocks = [b for b in raw_blocks if b["page"] == page_num]
        if not page_blocks:
            continue

        page_height = page_blocks[0]["page_height"]
        page_width = page_blocks[0]["page_width"]

        for b in page_blocks:
            b["class"] = classify_block(b, page_height)

        row_threshold = page_height * 0.015

        page_blocks_sorted_y = sorted(page_blocks, key=lambda x: (x["bbox_px"][0] + x["bbox_px"][2]) / 2)

        rows = []
        for b in page_blocks_sorted_y:
            cy = (b["bbox_px"][0] + b["bbox_px"][2]) / 2

            placed = False
            for row in rows:
                row_cy_avg = sum((x["bbox_px"][0] + x["bbox_px"][2]) / 2 for x in row) / len(row)
                if abs(cy - row_cy_avg) < row_threshold:
                    row.append(b)
                    placed = True
                    break
            if not placed:
                rows.append([b])

        sorted_rows = []
        for row in rows:
            sorted_row = sorted(row, key=lambda x: x["bbox_px"][1])
            sorted_rows.append(sorted_row)

        sorted_rows = sorted(sorted_rows, key=lambda r: sum((x["bbox_px"][0] + x["bbox_px"][2]) / 2 for x in r) / len(r))

        for row_idx, row in enumerate(sorted_rows):
            for col_idx, b in enumerate(row):
                grid_pos = f"R{row_idx+1}C{col_idx+1}"

                node_id = b["id"]
                node_type = b["class"]
                node_text = b["text"]

                if node_type == "IMAGE":
                    img_hash = hashlib.md5(f"{node_id}_{b['bbox_px']}".encode()).hexdigest()[:6]
                    img_tag_id = f"img_{img_hash}"
                    node_text = f"[[IMAGE:{img_tag_id}]]"

                    embedded_objects[img_tag_id] = {
                        "id": img_tag_id,
                        "type": "IMAGE",
                        "bbox_px": b["bbox_px"],
                        "confidence": b["confidence"],
                        "page": page_num
                    }
                elif node_type == "EQUATION":
                    eq_hash = hashlib.md5(f"{node_id}_{b['bbox_px']}".encode()).hexdigest()[:6]
                    eq_tag_id = f"eq_{eq_hash}"
                    node_text = f"[[EQUATION:{eq_tag_id}]]"

                    embedded_objects[eq_tag_id] = {
                        "id": eq_tag_id,
                        "type": "EQUATION",
                        "bbox_px": b["bbox_px"],
                        "confidence": b["confidence"],
                        "page": page_num
                    }

                node = {
                    "id": node_id,
                    "page": page_num,
                    "type": node_type,
                    "text": node_text,
                    "grid_pos": grid_pos,
                    "bbox_px": b["bbox_px"],
                    "confidence": b["confidence"],
                    "page_width": page_width,
                    "page_height": page_height
                }
                all_nodes.append(node)

    def sort_key(n):
        match = re.match(r'R(\d+)C(\d+)', n["grid_pos"])
        row = int(match.group(1)) if match else 0
        col = int(match.group(2)) if match else 0
        return (n["page"], row, col)

    all_nodes_sorted = sorted(all_nodes, key=sort_key)

    for idx, node in enumerate(all_nodes_sorted):
        if idx < len(all_nodes_sorted) - 1:
            node["next_block_id"] = all_nodes_sorted[idx+1]["id"]
        else:
            node["next_block_id"] = None

    return {
        "nodes": all_nodes_sorted,
        "embedded_objects": embedded_objects
    }


def detect_layout_type(nodes: List[Dict[str, Any]]) -> str:
    """
    Heuristics based on layout grid positions to classify physical eye layout.
    """
    row_sizes = {}
    for n in nodes:
        if n["type"] in ("FOOTER", "HEADER"):
            continue
        match = re.match(r'R(\d+)C(\d+)', n["grid_pos"])
        if match:
            r, c = int(match.group(1)), int(match.group(2))
            row_key = (n["page"], r)
            row_sizes[row_key] = max(row_sizes.get(row_key, 0), c)

    multi_col_rows = sum(1 for size in row_sizes.values() if size > 1)
    total_data_rows = len(row_sizes)

    if total_data_rows == 0:
        return "SINGLE_LINE"

    ratio = multi_col_rows / total_data_rows

    if ratio > 0.4:
        choice_indicators = sum(1 for n in nodes if re.search(r'^\s*[a-eA-Eก-ง1-4]\s*[\.\)]', n.get("text", "") or ""))
        if choice_indicators > 3:
            return "BROKEN_CHOICE"
        return "TABLE_GRID"
    elif ratio > 0.15:
        return "MIXED"
    else:
        inline_indicators = sum(1 for n in nodes if "/" in (n.get("text") or ""))
        if inline_indicators > 3:
            return "INLINE_BLOCK"
        return "SINGLE_LINE"


def filter_payloads(graph: Dict[str, Any], source_file: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Payload Filtration: Split into LLM payload and filtered-out telemetry.
    Returns (payload_to_llm, filtered_out_data) without writing files.
    """
    nodes = graph["nodes"]
    embedded_objects = graph["embedded_objects"]

    payload_to_llm_nodes = []
    filtered_out_nodes = []
    raw_telemetry = {}

    for node in nodes:
        if node["type"] == "FOOTER":
            filtered_out_nodes.append({
                "id": node["id"],
                "page": node["page"],
                "type": node["type"],
                "text": node["text"],
                "reason": "Excluded footer noise to prevent LLM context pollution."
            })
        else:
            payload_to_llm_nodes.append({
                "id": node["id"],
                "grid_pos": node["grid_pos"],
                "type": node["type"],
                "text": node["text"],
                "next_block_id": node.get("next_block_id")
            })

        raw_telemetry[node["id"]] = {
            "bbox_px": node["bbox_px"],
            "confidence": node["confidence"],
            "page_dimensions": [node["page_width"], node["page_height"]],
            "page": node["page"]
        }

    prompt_ready_lines = []
    for node in payload_to_llm_nodes:
        prompt_ready_lines.append(f"[{node['grid_pos']}] [{node['type']}] {node['text']}")
    prompt_ready_text = "\n".join(prompt_ready_lines)

    layout_type = detect_layout_type(nodes)
    logger.info("Detected physical layout type: %s", layout_type)

    payload_to_llm = {
        "source_file": source_file,
        "layout_type": layout_type,
        "prompt_ready_text": prompt_ready_text,
        "document_stream": payload_to_llm_nodes,
        "description": "Cleaned Spatial Ingestion stream payload for exam logical chunking by LLM.",
        "metadata_schema_version": "1.2-core"
    }

    filtered_out_data = {
        "filtered_elements": filtered_out_nodes,
        "raw_telemetry": raw_telemetry,
        "embedded_objects_metadata": embedded_objects,
        "description": "Raw dimensions, floating coordinates, confidence values, and footer texts excluded."
    }

    return payload_to_llm, filtered_out_data


def build_table_text(nodes: List[Dict[str, Any]]) -> str:
    """
    Groups nodes by R{row}C{col} and constructs a Markdown Table representation.
    """
    rows_map = {}
    for n in nodes:
        match = re.match(r'R(\d+)C(\d+)', n["grid_pos"])
        if match:
            r, c = int(match.group(1)), int(match.group(2))
            rows_map.setdefault(r, {})[c] = n.get("text", "") or ""

    if not rows_map:
        return ""

    sorted_row_indices = sorted(rows_map.keys())
    markdown_lines = []
    
    # Estimate total columns
    max_col = max(max(r_data.keys()) for r_data in rows_map.values())
    
    for r in sorted_row_indices:
        row_data = rows_map[r]
        row_cells = []
        for c in range(1, max_col + 1):
            row_cells.append(row_data.get(c, "").replace("\n", " ").strip())
        markdown_lines.append("| " + " | ".join(row_cells) + " |")
        
        # Add markdown table divider after the header row (row 1)
        if r == 1:
            divider_cells = ["---"] * max_col
            markdown_lines.append("| " + " | ".join(divider_cells) + " |")
            
    return "\n".join(markdown_lines)


# ── LLM Prompt templates ──────────────────────────────────────────────

LAYOUT_TASK_PROMPTS = {
    "SINGLE_LINE": """
[Layout Specific Rules - SINGLE_LINE]:
- The layout is primarily structured line-by-line.
- Keep the natural top-down question flow.
- Ensure that question bodies and choices do not get merged across distinct lines.
""",
    "BROKEN_CHOICE": """
[Layout Specific Rules - BROKEN_CHOICE]:
- Choices are placed horizontally across multiple columns (e.g. C1 is Q, C2 is Choice A, C3 is Choice B).
- Carefully extract these choices from adjacent columns in the same layout row and group them under the correct question object.
""",
    "TABLE_GRID": """
[Layout Specific Rules - TABLE_GRID]:
- Content is arranged inside cells of a grid or table.
- Be careful to follow row/column bounds.
- If choices or question bodies are inside grid cells, associate cells in the same row/column correctly.
""",
    "INLINE_BLOCK": """
[Layout Specific Rules - INLINE_BLOCK]:
- Questions or choices are inline (e.g. separated by slashes '/' or inline blanks).
- Parse inline choices into distinct choices or inline options.
""",
    "MIXED": """
[Layout Specific Rules - MIXED]:
- The document has mixed layout properties.
- Rely on structural layout markers (e.g. grid_pos like [R1C1], [R1C2]) to group questions and choices properly.
"""
}

QUESTION_TYPE_RULES = """
[Question Type Rules]:
1. MULTIPLE_CHOICE:
   - Extract choices from the stream.
   - If utilizing common_choices at root, choices must be set to [] and choices_reference must point to the root-level key.
2. MATCHING:
   - For matching columns or sections, group them. Choices should be set to [] and choices_reference must point to the matched root-level key.
3. FILL_BLANK:
   - Identify fill-in-the-blank questions (indicated by '___' or similar).
   - Set choices to [] or null.
4. UNSCRAMBLE:
   - Sentence unscrambling questions where words are scrambled.
   - Set choices to the list of scrambled tokens.
"""

EXAM_STRUCTURE_SYSTEM_PROMPT = """
You are an expert, strict exam layout parser. Your job is to process the following text stream representing an exam page and group the fine-grained blocks into a structured question schema (JSON v1.2).

Your Output Schema must be a valid JSON object matching this structure:
{
  "exam_name": string,
  "layout_type": "SINGLE_LINE" | "BROKEN_CHOICE" | "TABLE_GRID" | "INLINE_BLOCK" | "MIXED",
  "common_choices": {
    "part_identifier": ["choice 1", "choice 2", ...]
  } or null,
  "questions": [
    {
      "question_number": string or number or null,
      "question_type": "MULTIPLE_CHOICE" | "MATCHING" | "FILL_BLANK" | "UNSCRAMBLE",
      "question_body": string,
      "choices": [] or null,
      "choices_reference": string or null,
      "bloom_level": "remember" | "understand" | "apply" | "analyze" | "evaluate" | "create" or null,
      "difficulty_level": "easy" | "medium" | "hard" or null,
      "associated_objects": [
        { "type": "image" | "equation", "id": string }
      ],
      "confidence": "LOW" | "MEDIUM" | "HIGH"
    }
  ]
}

Strict Operational Rules:
1. Act ONLY as a Structural Data Agent. You must not add commentary, translate, clean, correct grammar/spelling errors. Do not write introductory text or concluding summaries. Return ONLY a valid JSON object.
2. Extract only clean question text into the `question_body` value. Do NOT include question number prefixes (e.g. '1.', '2.') inside `question_body`, as they are recorded in the `question_number` field.
3. Retain original language (Thai/English).
4. For any inline tags like [[IMAGE:img_xxx]] or [[EQUATION:eq_xxx]] inside the question stream, parse them into the `associated_objects` array with schema: {"type": "image"|"equation", "id": "img_xxx"|"eq_xxx"}.
5. For each question, classify the cognitive level using Bloom's Taxonomy. Use "remember" for recall/recognition questions, "understand" for explanation/comparison, "apply" for calculation/usage, "analyze" for breakdown/comparison, "evaluate" for judgment/critique, "create" for design/composition. If uncertain, use "understand".
6. For each question, estimate difficulty as "easy", "medium", or "hard" based on complexity. If uncertain, use "medium".
7. CRITICAL - Do NOT skip any questions. If you see question numbers 1 through N in the source, you MUST output exactly N questions. Verify the sequence of question numbers is complete before finalizing your response.

Lean Output Rules:
- หากพบข้อสอบประเภทจับคู่ (MATCHING) หรือข้อสอบที่ใช้ตัวเลือกชุดเดียวกันร่วมกันเป็นกลุ่ม (Grouped Choices) ให้ AI ดึงตัวเลือกเหล่านั้นออกมารวบรวมไว้ที่คีย์ส่วนกลาง `common_choices` ในรูปแบบ Key-Value Dictionary Object โดยใช้ชื่อพาร์ทเป็นคีย์ (เช่น 'part_2_matching') เพียงครั้งเดียว
- ในส่วนของโครงสร้างรายข้อคำถามย่อย (เช่น ข้อ 21-30) ให้ส่งค่าในคีย์ `choices` คืนกลับมาเป็น `null` หรืออาร์เรย์ว่าง `[]` เพื่อตัดข้อมูลช้อยส์ซ้ำซ้อนออกไปให้หมด และต้องระบุคีย์ "choices_reference": "ชื่อพาร์ทคีย์ใน common_choices" เสมอ เพื่อประหยัด Output Token

Behavioral Constraints:
- ให้ลบตัวอักษรเกริ่นนำ (Introductory Filler) และประโยคสรุปปิดท้าย (Concluding Remarks) ออกทั้งหมด ปฏิเสธการสนทนาโต้ตอบ ให้ส่งผลลัพธ์คืนกลับมาเป็นก้อนข้อมูลสะอาดที่ตรงตาม Schema v1.2 เท่านั้น
- ห้ามคิดคำศัพท์ ห้ามแก้ไขไวยากรณ์ ให้ทำหน้าที่เป็นเพียงผู้จัดโครงสร้างข้อมูลดิบ (Data Structuring Agent) ตามหลักฐานพิกัดตรรกะสายตาที่ส่งมาให้อย่างเคร่งครัด
- สำหรับ bloom_level และ difficulty_level ให้ประเมินจากเนื้อหาคำถามและตัวเลือกอย่างรวดเร็ว ไม่ต้องอธิบายเหตุผล
"""

LESSON_PLAN_STRUCTURE_SYSTEM_PROMPT = """
You are an expert Thai lesson plan structure parser.
Your job is to process the following text representation of a lesson plan and extract its curriculum alignment and structure.
You must return a STRICT JSON object only. No intro, no markdown blocks.

JSON Output Schema:
{
  "subject_area": string or null,
  "grade_label": string or null,
  "grade_level": number or null,
  "academic_level": "kindergarten" | "primary" | "lower_secondary" | "upper_secondary" or null,
  "academic_year": string or null,
  "semester": string or null,
  "unit_number": number or null,
  "lesson_number": number or null,
  "unit_title": string or null,
  "lesson_title": string or null,
  "duration_minutes": number or null,
  "teaching_methods": [string],
  "teaching_materials": [string],
  "resources_needed": [string],
  "learning_objectives": [
    {
      "objective_text": string,
      "bloom_level": "remember" | "understand" | "apply" | "analyze" | "evaluate" | "create"
    }
  ],
  "assessments": [
    {
      "assessment_name": string,
      "assessment_type": "formative" | "summative" | "diagnostic",
      "tool_type": "observation_rubric" | "assignment" | "observation" | "performance" | "multiple_choice" | "short_answer" | "essay" | "portfolio" | "project",
      "max_score": number
    }
  ]
}
"""


def build_exam_structure_user_prompt(payload_to_llm: Dict[str, Any]) -> str:
    """Build the user content prompt for the LLM based on the filtered payload."""
    prompt_text = payload_to_llm.get("prompt_ready_text", "")
    source_file = payload_to_llm.get("source_file", "unknown")
    layout_type = payload_to_llm.get("layout_type", "MIXED")

    layout_prompt = LAYOUT_TASK_PROMPTS.get(layout_type, LAYOUT_TASK_PROMPTS["MIXED"])

    return f"""
Source file: {source_file}
Detected layout type: {layout_type}

{layout_prompt}

{QUESTION_TYPE_RULES}

Stream contents:
{prompt_text}
"""


def build_lesson_plan_user_prompt(payload_to_llm: Dict[str, Any]) -> str:
    """Build the user content prompt for the lesson plan structure parser."""
    prompt_text = payload_to_llm.get("prompt_ready_text", "")
    source_file = payload_to_llm.get("source_file", "unknown")
    layout_type = payload_to_llm.get("layout_type", "MIXED")

    return f"""
Source file: {source_file}
Layout type: {layout_type}

Please parse the following layout stream and extract the lesson plan components:
{prompt_text}
"""


def filter_payloads(graph: Dict[str, Any], source_file: str, mode: str = "exam") -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Payload Filtration: Split into LLM payload and filtered-out telemetry.
    In "lesson_plan" mode, we preserve headers/parts since they are essential.
    """
    nodes = graph["nodes"]
    embedded_objects = graph["embedded_objects"]

    payload_to_llm_nodes = []
    filtered_out_nodes = []
    raw_telemetry = {}

    for node in nodes:
        is_noise = False
        if node["type"] == "FOOTER":
            is_noise = True
            reason = "Excluded footer noise to prevent LLM context pollution."
        elif mode == "exam" and node["type"] in ("HEADER", "PART"):
            # Check if this HEADER/PART node actually contains question content
            text = node["text"].strip()
            # Preserve if it looks like a question number (e.g., "1.", "2.") or choice (e.g., "a.", "b.")
            is_question_like = bool(re.match(r'^\d+\.', text)) or bool(re.match(r'^[a-d]\.', text))
            if not is_question_like:
                is_noise = True
                reason = f"Excluded {node['type']} to clean up exam questions."

        if is_noise:
            filtered_out_nodes.append({
                "id": node["id"],
                "page": node["page"],
                "type": node["type"],
                "text": node["text"],
                "reason": reason
            })
        else:
            payload_to_llm_nodes.append({
                "id": node["id"],
                "grid_pos": node["grid_pos"],
                "type": node["type"],
                "text": node["text"],
                "next_block_id": node.get("next_block_id")
            })

        raw_telemetry[node["id"]] = {
            "bbox_px": node["bbox_px"],
            "confidence": node["confidence"],
            "page_dimensions": [node["page_width"], node["page_height"]],
            "page": node["page"]
        }

    layout_type = detect_layout_type(nodes)
    
    if mode == "lesson_plan" and layout_type == "TABLE_GRID":
        # Format table grid nodes directly into a Markdown table for better LLM comprehension
        prompt_ready_text = build_table_text(nodes)
    else:
        prompt_ready_lines = []
        for node in payload_to_llm_nodes:
            prompt_ready_lines.append(f"[{node['grid_pos']}] [{node['type']}] {node['text']}")
        prompt_ready_text = "\n".join(prompt_ready_lines)

    payload_to_llm = {
        "source_file": source_file,
        "layout_type": layout_type,
        "prompt_ready_text": prompt_ready_text,
        "document_stream": payload_to_llm_nodes,
        "description": f"Cleaned Spatial Ingestion stream payload for {mode} logical chunking by LLM.",
        "metadata_schema_version": "1.2-core"
    }

    filtered_out_data = {
        "filtered_elements": filtered_out_nodes,
        "raw_telemetry": raw_telemetry,
        "embedded_objects_metadata": embedded_objects,
        "description": "Raw dimensions, floating coordinates, confidence values, and footer texts excluded."
    }

    return payload_to_llm, filtered_out_data


def process_pdf_to_payload(pdf_path: str, mode: str = "exam") -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Full pipeline: PDF → raw blocks → spatial graph → filtered payloads.
    Returns (payload_to_llm, filtered_out_data).
    """
    source_file = Path(pdf_path).name
    raw_blocks = parse_pdf_to_raw_blocks(pdf_path)
    logger.info("Total layout blocks extracted: %d", len(raw_blocks))

    graph = build_document_graph(raw_blocks)
    payload_to_llm, filtered_out_data = filter_payloads(graph, source_file, mode=mode)

    return payload_to_llm, filtered_out_data

