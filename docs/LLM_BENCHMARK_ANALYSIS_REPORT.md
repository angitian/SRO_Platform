# รายงานการวิเคราะห์และวางระบบทดสอบประสิทธิภาพ LLM (Cloud APIs Only)
**โครงการ: SRO Platform V2**
**วันที่ปรับปรุง: 30 กรกฎาคม 2026**

---

## 1. บทนำและวัตถุประสงค์ (Executive Summary)

ระบบ **SRO Platform V2** ใช้เทคโนโลยีปัญญาประดิษฐ์และโมเดลภาษาขนาดใหญ่ (LLMs) ใน 4 โมดูลหลัก ได้แก่:
1. **AI Student Diagnostics & Classroom Profile**: การวิเคราะห์ผลสัมฤทธิ์รายบุคคล และการออกข้อเสนอแนะลงเล่ม **วPA** ของครูผู้สอน
2. **Lesson Plan SRO Extraction**: การสกัดโครงสร้างความรู้ (Subject-Relationship-Object triples) จากแผนการจัดการเรียนรู้และหลักสูตรแกนกลาง
3. **Exam & Item Quality Analysis**: การจำแนกข้อสอบตามระดับพฤติกรรม Bloom's Taxonomy และตัวชี้วัด สพฐ. (OBEC)
4. **Knowledge Graph RAG Agent**: ระบบค้นหาและตอบคำถามเชิงลึกเกี่ยวกับพัฒนาการของนักเรียน

รายงานฉบับนี้ถูกปรับปรุงโดย **ตัดการทดสอบ Local LLM (Ollama, Local vLLM, OpenThaiGPT local server) ออกไปก่อน** ตามข้อกำหนด และมุ่งเน้นการวิเคราะห์และทดสอบ **Cloud API LLMs** (Google Gemini, OpenAI GPT-4o, และ SCB 10X Typhoon Cloud API) เพื่อกำหนดตัวชี้วัด (Speed, Cost, Accuracy/Quality) และเสนอระบบการให้คะแนน (Scoring Methodology) สำหรับใช้ในระบบ Production

---

## 2. รายการ API และ API Key ที่จำเป็นต้องใช้ (Required Cloud APIs & Environment Setup)

ในการติดตั้งและรันชุดทดสอบ LLM Benchmark Framework ระบบต้องใช้ **API Keys และ Endpoints** ของบริการ Cloud ทั้งหมด 3 - 4 รายการ ดังนี้:

| บริการ / Provider | Environment Variable Key | API Endpoint URL | โมเดลที่ใช้ทดสอบ (Candidate Models) | หน้าที่และวัตถุประสงค์ในระบบ |
| :--- | :--- | :--- | :--- | :--- |
| **1. Google Gemini API** | `GEMINI_API_KEY` | `https://generativelanguage.googleapis.com/v1beta` | - `gemini-2.5-flash-lite`<br>- `gemini-2.5-flash`<br>- `gemini-1.5-pro` | **โมเดลหลัก (Default Production)** ราคาถูกมาก ความเร็วสูง JSON Adherence รัดกุม |
| **2. OpenAI API** | `OPENAI_API_KEY` | `https://api.openai.com/v1` | - `gpt-4o-mini`<br>- `gpt-4o` | **โมเดลเปรียบเทียบมาตรฐาน** และเป็น **LLM-as-a-Judge** ในการประเมินคุณภาพภาษา |
| **3. SCB 10X Typhoon API** | `TYPHOON_API_KEY` | `https://api.opentyphoon.ai/v1` | - `typhoon-v1.5-instruct`<br>- `typhoon-2-instruct` | **โมเดลภาษาไทยเฉพาะทาง** เด่นเรื่องสำนวนภาษาไทยทางการและการศึกษาไทย |
| **4. Anthropic Claude API** *(ตัวเลือกเสริม)* | `ANTHROPIC_API_KEY` | `https://api.anthropic.com/v1` | - `claude-3-5-sonnet`<br>- `claude-3-haiku` | *ตัวเลือกเสริม* สำหรับการเปรียบเทียบเชิงเหตุผลวิชาการขั้นสูง |

> 📌 **หมายเหตุการยกเว้น (Exclusion Notice)**: 
> การทดสอบ Local LLM เช่น Ollama (Llama 3.2, OpenThaiGPT local) หรือการตั้ง Server vLLM ภายใน ถูกตัดออกจากการทดสอบในเฟสนี้เพื่อความสะดวกรวดเร็วในการประเมินผลผ่าน Cloud API

---

## 3. การวิเคราะห์โครงสร้างระบบ LLM ของโปรเจค (Current LLM Architecture Analysis)

จากการตรวจสอบซอร์สโค้ดใน `backend/app/services/llm/` และ `backend/app/services/ai_diagnostic.py` พบว่าโปรเจคถูกออกแบบไว้ล่วงหน้าอย่างรัดกุมด้วย **Provider Factory Pattern**:

```
backend/app/services/llm/
├── base.py              # LLMProvider Base Interface (chat, extract_sros)
├── factory.py           # get_provider("gemini" | "openai" | "custom")
├── gemini_provider.py   # Google Gemini API + Retry Mechanism (httpx) + Token Tracking
├── openai_provider.py   # OpenAI GPT-4o / GPT-4o-mini Integration
└── custom_provider.py   # รองรับ Typhoon Cloud API (OpenAI-compatible REST API format)
```

### จุดแข็งของสถาปัตยกรรมปัจจุบัน:
1. **Multi-Provider Flexibility**: สามารถสลับ Provider ได้ผ่าน Config หรือ Environment Variables โดยไม่ต้องแก้โค้ดหลัก
2. **Retry with Exponential Backoff**: ใน `gemini_provider.py` มีระบบ `_post_with_retry` รองรับ Status Code 429, 500, 502, 503, 504 ทำให้ระบบทนทานต่อ API Peak load
3. **Usage Metadata Collection**: มีการดึง `usageMetadata` (Input/Output token count) เพื่อบันทึกต้นทุนในแต่ละ Request
4. **Strict Qualitative Guidelines**: ใน `ai_diagnostic.py` มี System Prompt ที่ควบคุมไม่ให้ LLM อ่านทวนตัวเลขคะแนนดิบ/เปอร์เซ็นต์ซ้ำซ้อนกับกราฟ UI (Zero-Raw-Score Rule)

---

## 4. ตารางเปรียบเทียบและวิเคราะห์โมเดล Cloud APIs (Candidate Models Matrix)

| Provider / Family | Model Name | Context Window | Input Cost ($/1M tokens) | Output Cost ($/1M tokens) | ต้นทุนเฉลี่ย/ห้องเรียน (30 คน) | ความเร็ว Latency ( Target ) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Google Gemini** | `gemini-2.5-flash-lite` | 1,000,000 | $0.075 (~2.7 บาท) | $0.30 (~10.8 บาท) | **~0.04 - 0.06 บาท** | **เร็วที่สุด (< 1.5s)** |
| **Google Gemini** | `gemini-2.5-flash` | 1,000,000 | $0.150 (~5.4 บาท) | $0.60 (~21.6 บาท) | **~0.08 - 0.12 บาท** | **เร็วมาก (< 2.5s)** |
| **Google Gemini** | `gemini-1.5-pro` | 2,000,000 | $1.250 (~45 บาท) | $5.00 (~180 บาท) | **~0.60 - 0.90 บาท** | **ปานกลาง (< 4.5s)** |
| **OpenAI** | `gpt-4o-mini` | 128,000 | $0.150 (~5.4 บาท) | $0.60 (~21.6 บาท) | **~0.08 - 0.12 บาท** | **เร็ว (< 2.0s)** |
| **OpenAI** | `gpt-4o` | 128,000 | $2.500 (~90 บาท) | $10.00 (~360 บาท) | **~2.50 - 3.20 บาท** | **ปานกลาง (< 3.5s)** |
| **SCB 10X Typhoon** | `typhoon-2-instruct` | 32,000 | $0.150 (~5.4 บาท) | $0.60 (~21.6 บาท) | **~0.08 - 0.14 บาท** | **เร็ว (< 2.5s)** |

---

## 5. มิติตัวชี้วัดการทดสอบ (Evaluation Dimensions & Metrics)

ระบบทดสอบจะประเมิน LLM ใน **4 มิติหลัก** ดังนี้:

### มิติที่ 1: ความเร็วและเวลาตอบสนอง (Speed & Latency Metrics)
- **Time to First Token (TTFT)**: เวลาตั้งแต่ส่ง Request จนถึงการเริ่มตอบกลับ token แรก (เป้าหมาย: < 800 ms)
- **Tokens Per Second (TPS)**: ความเร็วในการสร้างเนื้อหาคำตอบ (เป้าหมาย: > 30-50 tokens/s)
- **Total Latency ($T_{total}$)**: เวลารวมในการสร้างรายงาน 1 ห้องเรียน (เป้าหมาย: < 5.0 วินาที เพื่อ UX ที่ดี)

### มิติที่ 2: ต้นทุนการประมวลผล (Cost Analysis Metrics)
- **Average Tokens per Classroom Diagnostic**: 
  - Input: ~3,500 - 4,500 tokens (สถิติ + ข้อสอบ + รายชื่อนักเรียน 30 คน)
  - Output: ~2,000 - 3,000 tokens (บทวิเคราะห์ + วPA + รายบุคคล 30 รายการ)
- **Estimated Cost Breakdown**:
  - `gemini-2.5-flash-lite`: **~0.04 - 0.06 บาท / ห้องเรียน**
  - `gemini-2.5-flash` / `gpt-4o-mini` / `typhoon-2`: **~0.08 - 0.12 บาท / ห้องเรียน**
  - `gpt-4o`: **~2.50 - 3.20 บาท / ห้องเรียน**

### มิติที่ 3: ประสิทธิภาพและความถูกต้องเชิงวิชาการ (Quality & Accuracy Metrics)
1. **JSON Schema Compliance Rate (100% Mandatory)**:
   - ตรวจสอบว่า Output เป็น Valid JSON และมี Field ครบถ้วนตาม Spec (`classroom_learning_profile`, `wpa_teaching_adjustments`, `student_diagnostics`)
2. **Zero-Raw-Score Compliance Rate (Rule Enforcement)**:
   - ใช้ Regex ตรวจจับว่าหลุดใส่ตัวเลขคะแนนดิบ (เช่น 15/20) หรือเปอร์เซ็นต์ (เช่น 75%) หรือเลขข้อสอบ (เช่น ข้อ 4, 8) ในบทวิเคราะห์หรือไม่ (ต้องได้ 100%)
3. **วPA Pedagogical Actionability (1.0 - 5.0)**:
   - ตรวจสอบว่าข้อเสนอแนะซ่อมเสริมปฏิบัติได้จริงและสอดคล้องกับหลักเกณฑ์การประเมิน วPA ของกระทรวงศึกษาธิการ
4. **Bloom's Taxonomy & OBEC Indicator Precision**:
   - ความแม่นยำในการระบุจุดแข็ง/จุดอ่อนตามระดับความรู้ Bloom และตัวชี้วัด สพฐ.

---

## 6. เกณฑ์และสูตรการให้คะแนนแต่ละโมเดล (Scoring & Rating Methodology)

เรากำหนดสูตร **Weighted Overall Quality Score (WOQS)** สเกล 0 - 100 คะแนน ดังนี้:

$$\text{WOQS} = (W_{\text{Quality}} \times S_{\text{Quality}}) + (W_{\text{Format}} \times S_{\text{Format}}) + (W_{\text{Cost}} \times S_{\text{Cost}}) + (W_{\text{Speed}} \times S_{\text{Speed}})$$

### สัดส่วนน้ำหนักคะแนน (Weights Breakdown):
- **Academic Quality ($W_{\text{Quality}} = 40\%$)**: ประเมินความลึกเชิงวิชาการ การเสนอแผน วPA และบริบทการศึกษาไทย (ประเมินโดย LLM-as-a-Judge เช่น GPT-4o/Gemini 1.5 Pro ร่วมกับ Expert Rubrics)
- **Format & Rule Adherence ($W_{\text{Format}} = 25\%$)**: ตรวจสอบโครงสร้าง JSON และกฎ Zero-Number แบบ Automated Script (100 คะแนนเต็ม หัก 50 ถ้ามี Markdown Leaks, หัก 100 ถ้าผิด Schema/มีคะแนนดิบ)
- **Cost Efficiency ($W_{\text{Cost}} = 20\%$)**: คำนวณคะแนนตามความคุ้มค่าเทียบกับงบประมาณ:
  $$S_{\text{Cost}} = \max\left(0, 100 \times \left(1 - \frac{\text{Cost}_{\text{Model}}}{\text{Cost}_{\text{Benchmark\_Max}}}\right)\right)$$
- **Speed & Latency ($W_{\text{Speed}} = 15\%$)**: คำนวณคะแนนตามเวลาตอบสนอง:
  $$S_{\text{Speed}} = \max\left(0, 100 \times \left(1 - \frac{\text{Total Latency (s)}}{10.0\text{s}}\right)\right)$$

---

## 7. สรุปข้อเสนอแนะและการดำเนินการ (Action Plan & Recommendation)

1. **API Keys ที่ต้องจัดเตรียม**:
   - `GEMINI_API_KEY` (หลัก)
   - `OPENAI_API_KEY` (สำรอง / Judge)
   - `TYPHOON_API_KEY` (ทดสอบภาษาไทยเฉพาะทาง)
2. **โมเดลที่แนะนำสูงสุด (Top Recommendation)**:
   - **`gemini-2.5-flash-lite`** เป็นตัวเลือกหลักอันดับ 1 สำหรับ Production เพราะถูกที่สุด (~0.05 บาท/ห้องเรียน) ความเร็วดีเยี่ยม และ JSON Schema Adherence แม่นยำ
3. **ขั้นตอนถัดไป**:
   - พัฒนา CLI benchmark runner `.benchmarks/run_benchmark.py` เพื่อดึงข้อมูลผ่าน Cloud APIs ทั้งหมดและสรุปคะแนนอัตโนมัติ
