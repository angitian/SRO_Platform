# SRO App V2 - API Documentation

## Overview

SRO App V2 เป็นระบบจัดการเอกสารและโครงการที่พัฒนาด้วย FastAPI และ PostgreSQL รองรับการทำงานแบบ Asynchronous พร้อมระบบ Authentication และ Authorization ที่ปลอดภัย

## Base URL

```
Development: http://localhost:8000
Production: https://api.sro-app.com
```

## Authentication

ระบบใช้ JWT Bearer Token สำหรับการ Authentication:

```http
Authorization: Bearer <your-jwt-token>
```

## API Endpoints

### Authentication Endpoints

#### Register User
```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "username": "username",
  "password": "StrongPassword123!",
  "full_name": "User Full Name"
}
```

**Response:**
```json
{
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "username": "username",
    "full_name": "User Full Name",
    "is_active": true,
    "created_at": "2024-01-01T00:00:00Z"
  },
  "access_token": "jwt-token",
  "refresh_token": "jwt-refresh-token",
  "token_type": "bearer"
}
```

#### Login
```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "identifier": "user@example.com", // หรือ username
  "password": "StrongPassword123!"
}
```

**Response:**
```json
{
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "username": "username",
    "full_name": "User Full Name",
    "is_active": true,
    "is_superuser": false,
    "last_login": "2024-01-01T00:00:00Z"
  },
  "access_token": "jwt-token",
  "refresh_token": "jwt-refresh-token",
  "token_type": "bearer"
}
```

#### Refresh Token
```http
POST /api/v1/auth/refresh
Content-Type: application/json
Authorization: Bearer <refresh-token>

{
  "refresh_token": "jwt-refresh-token"
}
```

**Response:**
```json
{
  "access_token": "new-jwt-token",
  "token_type": "bearer"
}
```

#### Get Current User
```http
GET /api/v1/auth/me
Authorization: Bearer <access-token>
```

**Response:**
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "username": "username",
  "full_name": "User Full Name",
  "is_active": true,
  "is_superuser": false,
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "last_login": "2024-01-01T00:00:00Z"
}
```

#### Change Password
```http
PUT /api/v1/auth/change-password
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "current_password": "OldPassword123!",
  "new_password": "NewPassword123!"
}
```

**Response:**
```json
{
  "message": "Password changed successfully"
}
```

#### Logout
```http
POST /api/v1/auth/logout
Authorization: Bearer <access-token>
```

**Response:**
```json
{
  "message": "Successfully logged out"
}
```

### User Management Endpoints

#### Get Users (Admin Only)
```http
GET /api/v1/users?page=1&size=20&search=keyword
Authorization: Bearer <access-token>
```

**Response:**
```json
{
  "users": [
    {
      "id": "uuid",
      "email": "user@example.com",
      "username": "username",
      "full_name": "User Full Name",
      "is_active": true,
      "is_superuser": false,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ],
  "total": 100,
  "page": 1,
  "size": 20,
  "pages": 5
}
```

#### Get User by ID
```http
GET /api/v1/users/{user_id}
Authorization: Bearer <access-token>
```

#### Update User
```http
PUT /api/v1/users/{user_id}
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "email": "newemail@example.com",
  "username": "newusername",
  "full_name": "New Full Name"
}
```

#### Delete User (Admin Only)
```http
DELETE /api/v1/users/{user_id}
Authorization: Bearer <access-token>
```

### Project Management Endpoints

#### Create Project
```http
POST /api/v1/projects
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "name": "Project Name",
  "description": "Project Description",
  "plugin_type": "KRU",
  "settings": {}
}
```

**Response:**
```json
{
  "id": "uuid",
  "name": "Project Name",
  "description": "Project Description",
  "plugin_type": "KRU",
  "status": "ACTIVE",
  "owner_id": "uuid",
  "settings": {},
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z"
}
```

#### Get Projects
```http
GET /api/v1/projects?page=1&size=20&status=ACTIVE
Authorization: Bearer <access-token>
```

#### Get Project by ID
```http
GET /api/v1/projects/{project_id}
Authorization: Bearer <access-token>
```

#### Update Project
```http
PUT /api/v1/projects/{project_id}
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "name": "Updated Project Name",
  "description": "Updated Description",
  "status": "ACTIVE"
}
```

#### Delete Project
```http
DELETE /api/v1/projects/{project_id}
Authorization: Bearer <access-token>
```

### Document Management Endpoints

#### Upload Document
```http
POST /api/v1/documents/upload
Content-Type: multipart/form-data
Authorization: Bearer <access-token>

file: <document-file>
project_id: "uuid"
description: "Document Description"
```

**Response:**
```json
{
  "id": "uuid",
  "filename": "document.pdf",
  "original_filename": "original.pdf",
  "file_size": 1024000,
  "mime_type": "application/pdf",
  "project_id": "uuid",
  "description": "Document Description",
  "status": "UPLOADED",
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### Get Documents
```http
GET /api/v1/documents?project_id=uuid&page=1&size=20
Authorization: Bearer <access-token>
```

#### Get Document by ID
```http
GET /api/v1/documents/{document_id}
Authorization: Bearer <access-token>
```

#### Download Document
```http
GET /api/v1/documents/{document_id}/download
Authorization: Bearer <access-token>
```

#### Delete Document
```http
DELETE /api/v1/documents/{document_id}
Authorization: Bearer <access-token>
```

### RBAC Endpoints

#### Get All Users (Admin / School Admin — scoped read-only)
```http
GET /api/v1/admin/users
Authorization: Bearer <access-token>
```

**Roles:** `admin` sees all non-deleted users. `school_admin` sees only users
in their own school (scoped via `_resolve_school_filter`; if no Teacher profile,
returns `[]` to prevent leaking other schools' users). Mutations (create/edit/
delete/role) remain admin-only.

**Response:**
```json
{
  "users": [
    {
      "id": "uuid",
      "email": "user@example.com",
      "role": "teacher",
      "school_id": "uuid",
      "school_name": "School Name"
    }
  ]
}
```

#### Update User Role (Admin Only)
```http
PUT /api/v1/admin/users/{user_id}/role
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "role": "admin|school_admin|teacher|viewer"
}
```

#### Admin Overview (Admin/School Admin)
```http
GET /api/v1/admin/overview?days=30
Authorization: Bearer <access-token>
```
Returns KPI cards (users, schools, classrooms, LLM requests/cost/tokens, files, queue) + attention list (inactive users, failed files/LLM/logins). `school_admin` is scoped to their own school.

#### LLM Usage Time-Series (Admin/School Admin)
```http
GET /api/v1/admin/usage/time-series?days=30
Authorization: Bearer <access-token>
```
Returns `[{date, requests, tokens_in, tokens_out, total_tokens, cost_thb, success, failed}]` grouped by **Asia/Bangkok** local date (via `_local_date_expr` — naive UTC grouping would shift the 00:00–07:00 ICT bucket into the previous day).

#### File Activity Summary (Admin/School Admin)
```http
GET /api/v1/admin/usage/file-activity-summary?days=30
Authorization: Bearer <access-token>
```
Returns `by_date: [{date, action, count}]` and `by_action: [{action, count}]` for Bar + Donut charts.

#### Auth Audit Summary (Admin/School Admin)
```http
GET /api/v1/admin/usage/auth-audit-summary?days=30
Authorization: Bearer <access-token>
```
Returns `by_date: [{date, success_count, failed_count}]` and `by_event: [{event, success, failed, total}]` for Line + Donut charts.

#### Create Teacher-Classroom Assignment
```http
POST /api/v1/teacher-classroom-assignments
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "teacher_id": "uuid",
  "classroom_id": "uuid"
}
```

#### Update School Mode
```http
PUT /api/v1/schools/{school_id}/mode
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "mode": "teacher|school"
}
```

### Encryption Endpoints

#### Generate Teacher Key
```http
POST /api/v1/encryption/teacher-key/generate
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "teacher_id": "uuid"
}
```

**Response:**
```json
{
  "key_id": "uuid",
  "public_key": "base64-encoded-public-key",
  "private_key": "base64-encoded-private-key"
}
```

#### Verify Teacher Key
```http
POST /api/v1/encryption/teacher-key/verify
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "teacher_id": "uuid",
  "public_key": "base64-encoded-public-key"
}
```

**Response:**
```json
{
  "valid": true
}
```

#### Generate School Key
```http
POST /api/v1/encryption/school-key/generate
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "school_id": "uuid"
}
```

**Response:**
```json
{
  "key_id": "uuid",
  "public_key": "base64-encoded-public-key",
  "private_key": "base64-encoded-private-key"
}
```

#### Migrate to School Mode
```http
POST /api/v1/encryption/migrate-to-school-mode
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "school_id": "uuid"
}
```

**Response:**
```json
{
  "message": "Migration started",
  "migration_id": "uuid"
}
```

### Curriculum Endpoints

#### Import OBEC Standards
```http
POST /api/v1/curriculum/import/obec
Content-Type: multipart/form-data
Authorization: Bearer <access-token>

file: <csv-file>
```

**Response:**
```json
{
  "status": "processing",
  "import_id": "uuid",
  "total_standards": 150
}
```

#### Import MOE Standards
```http
POST /api/v1/curriculum/import/moe
Content-Type: multipart/form-data
Authorization: Bearer <access-token>

file: <json-file>
```

**Response:**
```json
{
  "status": "processing",
  "import_id": "uuid",
  "total_standards": 200
}
```

#### Get Import Status
```http
GET /api/v1/curriculum/status
Authorization: Bearer <access-token>
```

**Response:**
```json
{
  "imports": [
    {
      "id": "uuid",
      "standard_body": "OBEC",
      "status": "completed",
      "total_standards": 150,
      "imported_standards": 150,
      "failed_standards": 0,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

#### Set School Preferences
```http
POST /api/v1/curriculum/school-preferences
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "school_id": "uuid",
  "default_standards": ["OBEC", "MOE"]
}
```

**Response:**
```json
{
  "message": "Preferences updated"
}
```

### Analytics Endpoints

#### Get Hard Statistics
```http
GET /api/v1/analytics/hard-stats/{course_id}
Authorization: Bearer <access-token>
```

**Response:**
```json
{
  "mean": 75.5,
  "sd": 12.3,
  "pass_rate": 85.0,
  "red_zone": 5
}
```

#### Get Bloom Heatmap
```http
GET /api/v1/analytics/bloom-heatmap/{course_id}
Authorization: Bearer <access-token>
```

**Response:**
```json
[
  {
    "level": "Remember",
    "count": 15
  },
  {
    "level": "Understand",
    "count": 20
  },
  {
    "level": "Apply",
    "count": 25
  },
  {
    "level": "Analyze",
    "count": 18
  },
  {
    "level": "Evaluate",
    "count": 12
  },
  {
    "level": "Create",
    "count": 10
  }
]
```

#### Get Curriculum Alignment
```http
GET /api/v1/analytics/curriculum-alignment/{course_id}
Authorization: Bearer <access-token>
```

**Response:**
```json
{
  "alignment_score": 85,
  "aligned_standards": ["OBEC-MATH-001", "OBEC-MATH-002"],
  "misaligned_objectives": []
}
```

#### Get Item Analysis
```http
GET /api/v1/analytics/item-analysis/{assessment_id}
Authorization: Bearer <access-token>
```

**Response:**
```json
[
  {
    "item_id": "uuid",
    "p_value": 0.65,
    "r_value": 0.42,
    "difficulty": "Medium",
    "discrimination": "Good"
  }
]
```

#### Get Behavioral Scatter
```http
GET /api/v1/analytics/behavioral-scatter/{assessment_id}
Authorization: Bearer <access-token>
```

**Response:**
```json
[
  {
    "student_id": "uuid",
    "time_taken_minutes": 25,
    "percentage": 78,
    "attempts": 2,
    "behavior": "normal"
  }
]
```

#### Get Assessment Gap
```http
GET /api/v1/analytics/assessment-gap/{course_id}
Authorization: Bearer <access-token>
```

**Response:**
```json
{
  "course_id": "uuid",
  "gaps": [
    {
      "objective_id": "uuid",
      "objective_description": "Understand fractions",
      "expected_mastery": 80,
      "actual_mastery": 55,
      "gap": 25
    }
  ]
}
```

#### Get Knowledge Map
```http
GET /api/v1/analytics/knowledge-map/{course_id}
Authorization: Bearer <access-token>
```

**Response:**
```json
{
  "nodes": [
    { "id": "uuid", "label": "Fractions", "type": "concept" },
    { "id": "uuid", "label": "Division", "type": "prerequisite" }
  ],
  "edges": [
    { "source": "uuid", "target": "uuid", "relationship": "prerequisite_of" }
  ]
}
```

## Error Responses

ระบบจะส่งกลับ error responses ในรูปแบบ:

```json
{
  "detail": "Error message description"
}
```

### Common HTTP Status Codes

- `200 OK` - คำขอสำเร็จ
- `201 Created` - สร้างข้อมูลสำเร็จ
- `400 Bad Request` - คำขอไม่ถูกต้อง
- `401 Unauthorized` - ไม่มีสิทธิ์เข้าถึง
- `403 Forbidden` - ถูกปฏิเสธการเข้าถึง
- `404 Not Found` - ไม่พบข้อมูล
- `422 Unprocessable Entity` - ข้อมูลไม่ถูกต้องตามรูปแบบ
- `500 Internal Server Error` - เกิดข้อผิดพลาดภายในเซิร์ฟเวอร์

## Rate Limiting

ระบบมีการจำกัดจำนวนคำขอ:
- 100 คำขอต่อนาทีต่อ IP
- 1000 คำขอต่อนาทีต่อ User

## Data Validation

### Password Requirements
- ความยาวอย่างน้อย 8 ตัวอักษร
- ต้องมีตัวอักษรพิมพ์ใหญ่อย่างน้อย 1 ตัว
- ต้องมีตัวอักษรพิมพ์เล็กอย่างน้อย 1 ตัว
- ต้องมีตัวเลขอย่างน้อย 1 ตัว
- ต้องมีอักขระพิเศษอย่างน้อย 1 ตัว
- ไม่สามารถใช้รหัสผ่านที่อ่อนแอ (password, 12345678, etc.)
- ไม่สามารถใช้ลำดับตัวอักษรที่ต่อเนื่องกัน (abcd1234, etc.)

### Email Format
- ต้องเป็น email ที่ถูกต้องตามรูปแบบมาตรฐาน

### Username Requirements
- ความยาว 3-50 ตัวอักษร
- สามารถใช้ตัวอักษร ตัวเลข และ underscore
- ต้องไม่ซ้ำกับผู้ใช้อื่น

## OpenAPI/Swagger Documentation

สามารถเข้าถึง Interactive API Documentation ได้ที่:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## Examples

### Complete Authentication Flow

```python
import requests

# 1. Register user
register_response = requests.post("http://localhost:8000/api/v1/auth/register", json={
    "email": "test@example.com",
    "username": "testuser",
    "password": "StrongPassword123!",
    "full_name": "Test User"
})

tokens = register_response.json()
access_token = tokens["access_token"]

# 2. Use token for authenticated requests
headers = {"Authorization": f"Bearer {access_token}"}

# Get current user info
user_response = requests.get("http://localhost:8000/api/v1/auth/me", headers=headers)
print(user_response.json())

# 3. Create project
project_response = requests.post("http://localhost:8000/api/v1/projects", 
    headers=headers, json={
        "name": "My Project",
        "description": "Project Description",
        "plugin_type": "KRU"
    })
```

## Security Endpoints

### CSP Violation Report
```http
POST /api/v1/csp-report
Content-Type: application/json

{
  "csp-report": {
    "violated-directive": "script-src",
    "blocked-uri": "https://evil.com/script.js",
    "source-file": "https://your-domain.com/page",
    "line-number": 42
  }
}
```
Receives Content-Security-Policy violation reports from the browser. Returns HTTP 204. This endpoint is exempt from CSRF protection.

### AI Narrative Generation
```http
POST /api/v1/kru/generate-ai-narrative
Authorization: Bearer <token>
X-CSRF-Token: <csrf-token>
Content-Type: application/json

{
  "composite_token": "STD-999-G1-C1-Y2569-MATH",
  "student_id": "student-uuid",
  "academic_context_id": "optional-context-id"
}
```
Generates an AI narrative report for a single student using Gemini LLM. Fetches student performance data, builds a prompt, calls the LLM, and stores the anonymized narrative. Rate limited at 30 requests/minute.

**Response:**
```json
{
  "narrative_text": "บทวิเคราะห์รายบุคคล...",
  "narrative_id": "uuid",
  "anonymized": true,
  "usage_metadata": {}
}
```

### AI Narrative Dataset
```http
POST /api/v1/ai-narrative-dataset/
GET /api/v1/ai-narrative-dataset/
GET /api/v1/ai-narrative-dataset/export
```
Store, list, and bulk export anonymized AI narratives for ThaiLLM training. All narratives are automatically anonymized (PII redacted) before storage.

### PDPA Endpoints
```http
GET /api/v1/auth/export-data
DELETE /api/v1/auth/delete-account
POST /api/v1/auth/logout
```
- **export-data**: Export all data held about the current user (PDPA Right to Access)
- **delete-account**: Permanently delete user account (PDPA Right to Erasure)
- **logout**: Clear httpOnly auth cookies

## Authentication Notes

### Cookie-Based Auth (Phase 2.1+)
JWT tokens are stored in httpOnly cookies (`sro_access_token`, `sro_refresh_token`) with `Secure`, `SameSite=Lax` flags. The API client uses `credentials: 'include'` to automatically send cookies.

### CSRF Protection (Phase 2.2)
All state-changing requests (POST/PUT/PATCH/DELETE) must include the `X-CSRF-Token` header matching the `sro_csrf_token` cookie value (double-submit pattern). Auth endpoints (login/register/refresh) are exempt.

## Support

สำหรับข้อมูลเพิ่มเติมหรือปัญหาการใช้งาน กรุณาติดต่อ:
- Email: support@sro-app.com
- Documentation: https://docs.sro-app.com
- GitHub Issues: https://github.com/sro-app/sro-app-v2/issues
