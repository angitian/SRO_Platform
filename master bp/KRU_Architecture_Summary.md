# 🏗️ KRU v.2 Architecture Summary

## 📋 Overview
KRU v.2 เป็นระบบวิเคราะห์สมรรถนะการเรียนรู้ (Learning Analytics) ที่ออกแบบมาเพื่อสนับสนุนการสกัดตัวชี้วัดทางการศึกษาจากแผนการสอน โดยใช้ระบบ SRO (Subject-Relationship-Object) และ Multi-Agent สำหรับการวิเคราะห์ข้อมูล

---

## 🏛️ Backend Architecture

### 🛠️ Technology Stack
- **Framework**: FastAPI (Python)
- **Database**: SQLite พร้อม SQLAlchemy ORM
- **Architecture**: RESTful API พร้อม Dependency Injection
- **CORS**: รองรับการเชื่อมต่อกับ Next.js Frontend

### 📁 Backend Structure
```
backend/
├── main.py                 # FastAPI Application & Endpoints
├── models.py              # SQLAlchemy Models & Database Setup
├── app/
│   ├── services/
│   │   ├── auth_service.py    # Teacher Registration Logic
│   │   └── school_service.py  # School Management Logic
│   └── utils/              # Utility Functions (Empty)
└── data/
    ├── database/
    │   └── kru_v2.db      # SQLite Database
    ├── reports/           # Generated Reports
    └── uploads/           # File Upload Storage
        ├── exams/
        └── plans/
```

### 🚀 Core API Endpoints

#### 1. School Management
```python
GET /schools
# ดึงรายชื่อโรงเรียนทั้งหมดสำหรับ Dropdown
```

#### 2. Teacher Management
```python
GET /get-teachers
# ดึงรายชื่อครูทั้งหมดในรูปแบบ {id, name}

GET /teacher/{teacher_id}/workspaces
# ดึงรายการ workspace/วิชาของครูคนนั้น
```

#### 3. Subject & Curriculum
```python
GET /get-subjects
# ดึงรายชื่อวิชา (ตัวอย่างข้อมูล)
```

#### 4. System Setup
```python
POST /setup-teacher
# ลงทะเบียนครูใหม่พร้อมสร้าง workspace
# Input: name, school_name, subject, room, year, term
# Output: teacher_id, school_id, context_id, workspaces
```

### 🔄 Service Layer Architecture

#### AuthService
- จัดการการลงทะเบียนครูแบบ full-flow
- ตรวจสอบครูซ้ำในระบบ
- สร้าง Academic Context และ Workspace
- รองรับการสร้างหลายห้องเรียน (multi-room)

#### SchoolService
- ดึงรายชื่อโรงเรียนทั้งหมด
- ค้นหาหรือสร้างโรงเรียนใหม่ (get-or-create pattern)

---

## 🎨 Frontend Architecture

### 🛠️ Technology Stack
- **Framework**: Next.js 16.1.3 (App Router)
- **Language**: TypeScript
- **Styling**: TailwindCSS v4
- **Icons**: Lucide React
- **State Management**: React Hooks + LocalStorage

### 📁 Frontend Structure
```
frontend/
├── app/
│   ├── layout.tsx          # Root Layout with Navigation
│   ├── page.tsx           # Home Page
│   ├── admin/
│   │   └── page.tsx       # Admin Setup Page
│   ├── upload/
│   │   └── page.tsx       # File Upload Page
│   ├── archive/
│   │   └── page.tsx       # Lesson Plan Archive
│   ├── globals.css        # Global Styles
│   └── favicon.ico
├── public/                # Static Assets
├── package.json           # Dependencies
├── tsconfig.json          # TypeScript Config
└── next.config.ts         # Next.js Config
```

### 🎯 Core Pages & Features

#### 1. Home Page (`/`)
- Landing page พร้อม navigation ไปยังหน้าต่างๆ
- Grid layout สำหรับเข้าถึง Admin และ Upload

#### 2. Admin Setup Page (`/admin`)
- **ฟอร์มลงทะเบียนครู**: 4 sections หลัก
  - ข้อมูลสถานศึกษา (โรงเรียน)
  - ข้อมูลผู้สอน (ครู)
  - รายวิชาและห้องเรียน
  - ปีการศึกษาและเทอม
- **Features**: Auto-complete dropdown, multi-room support, validation
- **API Integration**: Real-time data fetching จาก backend

#### 3. Upload Page (`/upload`)
- อัปโหลดแผนการสอน PDF
- เลือกครูและวิชา (cascading dropdown)
- File upload พร้อม progress indicator
- Integration กับ backend API

#### 4. Archive Page (`/archive`)
- แสดงรายการแผนการสอนทั้งหมด
- **Features**: 
  - Search/Filter functionality
  - Status badges (สกัดข้อมูลแล้ว/รอการสกัด)
  - AI extraction preview & edit
  - Modal system สำหรับดูรายละเอียด
- **API Integration**: 
  - `GET /get-all-plans`
  - `POST /preview-analyze/{planId}`
  - `POST /confirm-save-graph/{planId}`

### 🎨 UI/UX Design System
- **Color Palette**: Blue primary, Slate neutral, semantic colors
- **Typography**: Geist fonts, bold hierarchy
- **Components**: Rounded corners, shadow effects, hover states
- **Responsive**: Mobile-first design with Tailwind

---

## 🗄️ Database Schema

### 📊 Core Models & Relationships

#### 1. Organization Layer
```sql
schools (id, name, school_type, details_json, created_at, updated_at)
└── teachers (id, school_id, full_name, preferences, last_login, created_at)
    └── workspaces (id, teacher_id, context_id, layout_data, synthesis_cache, updated_at)

academic_contexts (id, year, semester, is_current, start_date, end_date)
```

#### 2. Content Layer
```sql
lesson_plans (id, context_id, title, file_path, file_hash, sro_data, last_analyzed, created_at)
```

#### 3. Assessment Layer
```sql
exam_contents (id, content_type, body_text, context_sro)
└── exam_items (id, content_id, group_id, question_text, sro_item, correct_answer, item_type)

scoring_groups (id, max_score, linked_items, weight_logic)
```

#### 4. Performance Layer
```sql
student_performance (id, student_hash_id, item_id, context_id, test_date, raw_score, calc_score, sro_analysis, updated_at)
```

### 🔗 Key Relationships
- **Schools** → **Teachers** (One-to-Many)
- **Teachers** → **Workspaces** (One-to-Many)
- **AcademicContexts** → **Workspaces** (One-to-Many)
- **ExamContents** → **ExamItems** (One-to-Many)
- **ScoringGroups** → **ExamItems** (One-to-Many)

### 📈 SRO Data Structure
- **sro_data**: JSON field สำหรับเก็บผลการสกัด SRO จากแผนการสอน
- **context_sro**: SRO ภาพรวมของเนื้อหาอ้างอิง
- **sro_item**: SRO รายข้อย่อยสำหรับข้อสอบ
- **sro_analysis**: SRO ผลวิเคราะห์พฤติกรรมนักเรียน

---

## 🔌 API Integration Patterns

### 🌐 Communication Protocol
- **Base URL**: `http://127.0.0.1:8000`
- **Content-Type**: `application/json` (สำหรับ POST requests)
- **CORS**: Enabled for all origins (development mode)

### 🔄 Data Flow Patterns

#### 1. Admin Setup Flow
```
Frontend Form → POST /setup-teacher → 
Backend Validation → Database Operations → 
Response with IDs → LocalStorage Storage → UI Update
```

#### 2. File Upload Flow
```
File Selection → FormData Creation → 
POST /upload-lesson-plan → File Storage → 
Response Status → UI Feedback
```

#### 3. AI Analysis Flow
```
Plan Selection → POST /preview-analyze/{id} → 
AI Processing → Preview Modal → 
User Edit → POST /confirm-save-graph/{id} → 
Database Storage → UI Refresh
```

### 📱 Frontend State Management
- **LocalStorage**: สำหรับเก็บ teacher session data
- **React State**: Component-level state management
- **API Calls**: Direct fetch พร้อม error handling
- **Loading States**: UI feedback ระหว่างการทำงาน

---

## 🚀 SRO & Multi-Agent Architecture (Future Enhancement)

### 🧠 SRO Extraction System
- **Subject-Relationship-Object**: โครงสร้างการสกัดตัวชี้วัด
- **AI Processing**: ใช้ AI วิเคราะห์แผนการสอน PDF
- **Knowledge Graph**: เก็บความสัมพันธ์ระหว่างตัวชี้วัด
- **Caching**: synthesis_cache สำหรับเก็บผลวิเคราะห์ล่าสุด

### 🤖 Multi-Agent System (Planned)
- **Agent 1**: Document Analysis Agent - วิเคราะห์เอกสารแผนการสอน
- **Agent 2**: SRO Extraction Agent - สกัดตัวชี้วัด SRO
- **Agent 3**: Quality Assurance Agent - ตรวจสอบคุณภาพข้อมูล
- **Agent 4**: Analytics Agent - วิเคราะห์ผลการเรียนรู้
- **Agent 5**: Recommendation Agent - ให้คำแนะนำการปรับปรุง

### 📊 Data Processing Pipeline
```
PDF Upload → Text Extraction → 
Agent 1: Document Analysis → 
Agent 2: SRO Extraction → 
Agent 3: Quality Check → 
Database Storage → 
Agent 4: Analytics → 
Agent 5: Recommendations
```

---

## 🔧 Technical Implementation Details

### 🗃️ Database Configuration
```python
DATABASE_URL = "sqlite:///./data/database/kru_v2.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
```

### 🔐 Authentication & Session
- **Session Management**: LocalStorage-based
- **Teacher Context**: teacher_id, teacher_name, school_name, context_id
- **Workspace Isolation**: แยกข้อมูลตามครูและห้องเรียน

### 📁 File Management
- **Upload Path**: `./data/uploads/plans/`
- **File Types**: PDF (แผนการสอน)
- **Hash Verification**: file_hash สำหรับตรวจสอบไฟล์ซ้ำ

### 🎯 Performance Considerations
- **Database Indexing**: student_hash_id, test_date, context_id
- **JSON Caching**: synthesis_cache สำหรับลด token usage
- **Lazy Loading**: Component-level data fetching
- **Error Handling**: Comprehensive try-catch patterns

---

## 🚀 Deployment & Scaling

### 📦 Current Setup
- **Development**: Local SQLite + FastAPI dev server
- **Frontend**: Next.js dev server (localhost:3000)
- **Backend**: FastAPI dev server (localhost:8000)

### 🏗️ Production Recommendations
1. **Database**: PostgreSQL หรือ MySQL สำหรับ production
2. **API Gateway**: Nginx สำหรับ load balancing
3. **Containerization**: Docker สำหรับ deployment
4. **CDN**: สำหรับ static assets
5. **Monitoring**: Logging และ performance monitoring

### 🔒 Security Considerations
- **CORS**: Configure specific origins in production
- **Input Validation**: Server-side validation สำหรับทุก input
- **File Upload**: File type validation และ size limits
- **Authentication**: JWT-based authentication สำหรับ production

---

## 📋 Development Guidelines

### 🎯 Best Practices
1. **Code Organization**: Service layer pattern สำหรับ business logic
2. **Error Handling**: Consistent error responses พร้อม HTTP status codes
3. **Type Safety**: TypeScript ใน frontend, Pydantic ใน backend
4. **Testing**: Unit tests สำหรับ services และ API endpoints
5. **Documentation**: API documentation พร้อม OpenAPI/Swagger

### 🔄 Development Workflow
1. **Backend First**: Define models and API endpoints
2. **Frontend Integration**: Build UI components พร้อม API integration
3. **Testing**: End-to-end testing สำหรับ critical flows
4. **Deployment**: Staging environment testing ก่อน production

---

## 🎯 Next Steps for New Version

### 🚀 Immediate Enhancements
1. **Complete API Implementation**: เพิ่ม endpoints สำหรับ AI analysis
2. **File Processing**: PDF text extraction และ parsing
3. **AI Integration**: เชื่อมต่อกับ AI models สำหรับ SRO extraction
4. **Error Handling**: Improve error messages และ user feedback

### 🤖 Multi-Agent Implementation
1. **Agent Architecture**: Design agent communication protocols
2. **Task Queue**: Implement Celery หรือ Redis สำหรับ async tasks
3. **Model Integration**: Connect to AI/ML models
4. **Monitoring**: Agent performance tracking

### 📊 Analytics & Reporting
1. **Dashboard**: Real-time analytics dashboard
2. **Reports**: Automated report generation
3. **Visualization**: Chart integration สำหรับ data insights
4. **Export**: Multiple export formats (PDF, Excel, JSON)

---

*This document serves as a comprehensive guide for understanding and rebuilding the KRU v.2 system with enhanced SRO extraction and multi-agent capabilities.*
