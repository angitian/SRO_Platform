# Student Anonymization & PDPA Compliance — แผนการออกแบบระบบปกป้องข้อมูลนักเรียน

> **Purpose:** ออกแบบระบบแปลงชื่อ/รหัสนักเรียนเป็นรหัสโคดสำหรับเก็บใน DB พร้อมระบบจัดการ Key สำหรับถอดรหัส เพื่อปฏิบัติตาม PDPA  
> **Created:** 2026-05-24  
> **Status:** Planning

---

## 1. ความต้องการ

| ความต้องการ | รายละเอียด |
|---|---|
| **Anonymization in DB** | เก็บข้อมูลนักเรียนใน DB ด้วยรหัสโคด (ไม่ใช้ชื่อจริง) |
| **Teacher-Level Key (Default Mode)** | แต่ละครูมี master key ของตัวเอง (ช่วงแรกไม่มี school mode) |
| **School-Level Key (School Mode)** | เมื่อเปิด school mode → ครูในโรงเรียนเดียวกันใช้ master key เดียวกัน |
| **Key Migration** | เมื่อเปิด school mode → migrate ข้อมูลจาก teacher key → school key |
| **Key Storage** | Key เก็บใน browser (localStorage) ไม่ต้องอัปโหลดทุกรอบ |
| **Key Sharing** | Key สามารถแชร์ให้ครูคนอื่นในโรงเรียนเดียวกันได้ (เมื่อเปิด school mode) |
| **Decryption** | ครูต้องมี key ถึงจะถอดรหัสชื่อนักเรียนได้ |
| **PDPA Compliance** | ปกป้องข้อมูลส่วนบุคคลตามกฎหมาย PDPA |

---

## 2. สถาปัตยกรรมระบบ

### 2.1 Default Mode (Teacher-Level Keys)

```
┌─────────────────────────────────────────────────────────────────┐
│  DATA ENTRY (Frontend)                                          │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ 1. Teacher อัปโหลดไฟล์นักเรียน (CSV)                            │ │
│  │ 2. Frontend encrypt ชื่อ/รหัส → anonymized_id               │ │
│  │    (ใช้ teacher master key ของตัวเอง)                         │ │
│  │ 3. ส่ง anonymized_id + encrypted data → Backend              │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  BACKEND (Database)                                             │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ students table:                                              │ │
│  │ - id: UUID (PK)                                              │ │
│  │ - anonymized_id: VARCHAR(50) UNIQUE  ← เก็บรหัสโคด          │ │
│  │ - encrypted_name: TEXT (AES-256 encrypted)                   │ │
│  │ - encrypted_student_id: TEXT (AES-256 encrypted)             │ │
│  │ - teacher_id: UUID FK ← บอกว่า encrypt ด้วย key ของใคร    │ │
│  │ - school_id: UUID FK                                         │ │
│  │ - classroom: VARCHAR(20)                                      │ │
│  │ - other_fields: ... (non-sensitive)                          │ │
│  │                                                             │ │
│  │ teacher_encryption_keys table:                                │ │
│  │ - teacher_id: UUID PK                                        │ │
│  │ - key_hash: VARCHAR(64) (hash ของ key สำหรับ verify)        │ │
│  │ - key_version: INTEGER                                      │ │
│  │ - created_at: TIMESTAMP                                     │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  KEY MANAGEMENT (Frontend)                                      │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ Browser Storage (localStorage):                              │ │
│  │ - teacher_encryption_keys: {                                 │ │
│  │     teacher_id: {                                            │ │
│  │       key: "base64_encoded_key",                            │ │
│  │       key_version: 1,                                        │ │
│  │       imported_at: timestamp                                 │ │
│  │     }                                                        │ │
│  │   }                                                          │ │
│  │                                                             │ │
│  │ Key Operations:                                              │ │
│  │ - Upload key file → store in localStorage                   │ │
│  │ - Export key file → download .key file                      │ │
│  │ - Verify key → check hash with backend                      │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  DATA VIEW (Frontend)                                           │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ 1. Fetch data from Backend (anonymized_id + encrypted)      │ │
│  │ 2. Check if teacher key exists in localStorage                │ │
│  │ 3. If key exists → decrypt → show real name                  │ │
│  │ 4. If key missing → show anonymized_id + "🔒 Locked"        │ │
│  │ 5. Option to upload key file to unlock                      │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 School Mode (School-Level Keys)

```
┌─────────────────────────────────────────────────────────────────┐
│  KEY MIGRATION (One-time when enabling school mode)             │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ 1. Admin generates school master key                         │ │
│  │ 2. Backend re-encrypts all student data:                     │ │
│  │    - Decrypt with teacher key → encrypt with school key      │ │
│  │ 3. Update students.teacher_id → NULL (now uses school key)   │ │
│  │ 4. Notify all teachers to import new school key               │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  BACKEND (Database) - After Migration                           │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ students table:                                              │ │
│  │ - teacher_id: NULL (no longer needed)                        │ │
│  │ - school_encryption_key_version: INTEGER ← school key version│ │
│  │                                                             │ │
│  │ school_encryption_keys table:                                │ │
│  │ - school_id: UUID PK                                         │ │
│  │ - key_hash: VARCHAR(64)                                     │ │
│  │ - key_version: INTEGER                                      │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  KEY MANAGEMENT (Frontend) - School Mode                        │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ Browser Storage (localStorage):                              │ │
│  │ - school_encryption_keys: {                                  │ │
│  │     school_id: {                                             │ │
│  │       key: "base64_encoded_key",                            │ │
│  │       key_version: 1,                                        │ │
│  │       imported_at: timestamp                                 │ │
│  │     }                                                        │ │
│  │   }                                                          │ │
│  │                                                             │ │
│  │ Key Sharing:                                                 │ │
│  │ - Admin exports school key file                              │ │
│  │ - Distributes to all teachers in school                      │ │
│  │ - Teachers import key file → can now decrypt all students    │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. การเลือก Algorithm การเข้ารหัส

### 3.1 Algorithm ที่เลือก: AES-256-GCM

| เหตุผล | คำอธิบาย |
|---|---|
| **ความปลอดภัย** | AES-256 เป็น standard ที่เข้ารหัสที่แข็งแกร่งที่สุด |
| **Performance** | GCM mode รวม authentication ไว้ในตัว รวดเร็ว |
| **Key Size** | 256-bit key = 32 bytes ปลอดภัยเพียงพอ |
| **Browser Support** | Web Crypto API รองรับ native |
| **Deterministic** | สามารถทำให้เป็น deterministic (เดียวกัน → เดียวกัน) ถ้าต้องการ |

### 3.2 Key Derivation

**Default Mode (Teacher-Level):**
```
Teacher Master Key (per teacher) → HKDF-SHA256 → AES-256 Key
```
- แต่ละครูมี Master Key 1 อัน
- Master Key ใช้ derive เป็น AES key สำหรับ encrypt/decrypt
- Key versioning สำหรับ rotation

**School Mode (School-Level):**
```
School Master Key (per school) → HKDF-SHA256 → AES-256 Key
```
- แต่ละโรงเรียนมี Master Key 1 อัน
- ครูทุกคนในโรงเรียนใช้ key เดียวกัน
- Migration จาก teacher key → school key เมื่อเปิด school mode

---

## 4. Database Schema เพิ่มเติม

### 4.1 แก้ไข `students` table

```sql
ALTER TABLE students ADD COLUMN anonymized_id VARCHAR(50) UNIQUE;
ALTER TABLE students ADD COLUMN encrypted_name TEXT;
ALTER TABLE students ADD COLUMN encrypted_student_id TEXT;
ALTER TABLE students ADD COLUMN encryption_key_version INTEGER DEFAULT 1;
ALTER TABLE students ADD COLUMN teacher_id UUID REFERENCES teachers(id);  -- NULL when using school key
ALTER TABLE students ADD COLUMN school_encryption_key_version INTEGER;  -- NULL when using teacher key

-- Index สำหรับ anonymized_id
CREATE INDEX idx_students_anonymized_id ON students(anonymized_id);
CREATE INDEX idx_students_teacher_id ON students(teacher_id);
```

### 4.2 สร้าง `teacher_encryption_keys` table (Default Mode)

```sql
CREATE TABLE teacher_encryption_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    teacher_id UUID NOT NULL REFERENCES teachers(id) ON DELETE CASCADE,
    key_hash VARCHAR(64) NOT NULL,  -- SHA-256 hash ของ key สำหรับ verify
    key_version INTEGER NOT NULL DEFAULT 1,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,
    created_by UUID REFERENCES users(id),
    
    UNIQUE(teacher_id, key_version)
);

CREATE INDEX idx_teacher_encryption_keys_teacher ON teacher_encryption_keys(teacher_id);
CREATE INDEX idx_teacher_encryption_keys_active ON teacher_encryption_keys(teacher_id, is_active);
```

### 4.3 สร้าง `school_encryption_keys` table (School Mode)

```sql
CREATE TABLE school_encryption_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    school_id UUID NOT NULL REFERENCES schools(id) ON DELETE CASCADE,
    key_hash VARCHAR(64) NOT NULL,  -- SHA-256 hash ของ key สำหรับ verify
    key_version INTEGER NOT NULL DEFAULT 1,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,
    created_by UUID REFERENCES users(id),
    
    UNIQUE(school_id, key_version)
);

CREATE INDEX idx_school_encryption_keys_school ON school_encryption_keys(school_id);
CREATE INDEX idx_school_encryption_keys_active ON school_encryption_keys(school_id, is_active);
```

### 4.4 สร้าง `key_migration_logs` table (audit)

```sql
CREATE TABLE key_migration_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    school_id UUID NOT NULL REFERENCES schools(id),
    migration_type VARCHAR(20),  -- 'teacher_to_school' or 'school_to_teacher'
    from_key_type VARCHAR(20),  -- 'teacher' or 'school'
    to_key_type VARCHAR(20),    -- 'teacher' or 'school'
    students_migrated INTEGER,
    migrated_by UUID REFERENCES users(id),
    reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

---

## 5. Backend Implementation

### 5.1 ไฟล์ใหม่: `backend/app/services/encryption_service.py`

```python
import os
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
import base64

class EncryptionService:
    def __init__(self):
        self.key_length = 32  # 256 bits
        self.nonce_length = 12  # 96 bits for GCM
    
    def generate_key(self) -> bytes:
        """Generate random AES-256 key"""
        return os.urandom(self.key_length)
    
    def derive_key(self, master_key: bytes, salt: bytes = None) -> bytes:
        """Derive AES key from master key using HKDF"""
        if salt is None:
            salt = os.urandom(16)
        
        kdf = HKDF(
            algorithm=hashes.SHA256(),
            length=self.key_length,
            salt=salt,
            info=b'sro-student-encryption',
            backend=default_backend()
        )
        return kdf.derive(master_key)
    
    def encrypt(self, plaintext: str, key: bytes) -> dict:
        """Encrypt plaintext using AES-256-GCM"""
        nonce = os.urandom(self.nonce_length)
        aesgcm = AESGCM(key)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
        
        return {
            'ciphertext': base64.b64encode(ciphertext).decode('utf-8'),
            'nonce': base64.b64encode(nonce).decode('utf-8')
        }
    
    def decrypt(self, ciphertext: str, nonce: str, key: bytes) -> str:
        """Decrypt ciphertext using AES-256-GCM"""
        aesgcm = AESGCM(key)
        decrypted = aesgcm.decrypt(
            base64.b64decode(nonce),
            base64.b64decode(ciphertext),
            None
        )
        return decrypted.decode('utf-8')
    
    def generate_anonymized_id(self, student_id: str, key: bytes) -> str:
        """Generate deterministic anonymized ID from student ID"""
        import hmac
        hmac_obj = hmac.new(key, student_id.encode('utf-8'), hashlib.sha256)
        hash_digest = hmac_obj.digest()
        import base64
        return base64.b32encode(hash_digest[:10]).decode('utf-8').upper()
    
    def hash_key(self, key: bytes) -> str:
        """Hash key for verification (store in DB)"""
        return hashlib.sha256(key).hexdigest()
    
    def verify_key(self, key: bytes, key_hash: str) -> bool:
        """Verify key against stored hash"""
        return self.hash_key(key) == key_hash
```

### 5.2 ไฟล์ใหม่: `backend/app/api/v1/encryption/__init__.py`

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.app.services.encryption_service import EncryptionService
from backend.app.api.dependencies.rbac import require_role, get_current_teacher
from backend.plugins.kru.models import School, SchoolEncryptionKey, TeacherEncryptionKey, Teacher
from backend.app.auth.dependencies import get_current_user
from backend.plugins.kru.models import User

router = APIRouter(prefix="/encryption", tags=["encryption"])
encryption_service = EncryptionService()

# ========== TEACHER KEY (Default Mode) ==========

@router.post("/teacher-key/generate")
async def generate_teacher_key(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate new encryption key for teacher (auto-generated on first login)"""
    teacher = db.query(Teacher).filter_by(user_id=current_user.id).first()
    if not teacher:
        raise HTTPException(404, "Teacher profile not found")
    
    key = encryption_service.generate_key()
    key_hash = encryption_service.hash_key(key)
    
    latest_version = db.query(TeacherEncryptionKey).filter_by(
        teacher_id=teacher.id
    ).order_by(TeacherEncryptionKey.key_version.desc()).first()
    new_version = (latest_version.key_version + 1) if latest_version else 1
    
    db.query(TeacherEncryptionKey).filter_by(
        teacher_id=teacher.id
    ).update({'is_active': False})
    
    new_key = TeacherEncryptionKey(
        teacher_id=teacher.id,
        key_hash=key_hash,
        key_version=new_version,
        is_active=True,
        created_by=current_user.id
    )
    db.add(new_key)
    db.commit()
    
    import base64
    key_b64 = base64.b64encode(key).decode('utf-8')
    
    return {
        "key": key_b64,
        "key_version": new_version,
        "warning": "Save this key securely. It will not be shown again."
    }

@router.post("/teacher-key/verify")
async def verify_teacher_key(
    teacher_id: str,
    key_b64: str,
    db: Session = Depends(get_db)
):
    """Verify if key is valid for teacher"""
    import base64
    key = base64.b64decode(key_b64)
    
    active_key = db.query(TeacherEncryptionKey).filter_by(
        teacher_id=teacher_id,
        is_active=True
    ).first()
    
    if not active_key:
        raise HTTPException(404, "No active key for this teacher")
    
    is_valid = encryption_service.verify_key(key, active_key.key_hash)
    
    return {
        "valid": is_valid,
        "key_version": active_key.key_version
    }

# ========== SCHOOL KEY (School Mode) ==========

@router.post("/school-key/generate")
async def generate_school_key(
    school_id: str,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: Session = Depends(get_db)
):
    """Generate new encryption key for school (admin/school_admin only)"""
    school = db.query(School).filter_by(id=school_id).first()
    if not school:
        raise HTTPException(404, "School not found")
    
    key = encryption_service.generate_key()
    key_hash = encryption_service.hash_key(key)
    
    latest_version = db.query(SchoolEncryptionKey).filter_by(
        school_id=school_id
    ).order_by(SchoolEncryptionKey.key_version.desc()).first()
    new_version = (latest_version.key_version + 1) if latest_version else 1
    
    db.query(SchoolEncryptionKey).filter_by(
        school_id=school_id
    ).update({'is_active': False})
    
    new_key = SchoolEncryptionKey(
        school_id=school_id,
        key_hash=key_hash,
        key_version=new_version,
        is_active=True,
        created_by=current_user.id
    )
    db.add(new_key)
    db.commit()
    
    import base64
    key_b64 = base64.b64encode(key).decode('utf-8')
    
    return {
        "key": key_b64,
        "key_version": new_version,
        "warning": "Save this key securely. It will not be shown again."
    }

@router.post("/school-key/verify")
async def verify_school_key(
    school_id: str,
    key_b64: str,
    db: Session = Depends(get_db)
):
    """Verify if key is valid for school"""
    import base64
    key = base64.b64decode(key_b64)
    
    active_key = db.query(SchoolEncryptionKey).filter_by(
        school_id=school_id,
        is_active=True
    ).first()
    
    if not active_key:
        raise HTTPException(404, "No active key for this school")
    
    is_valid = encryption_service.verify_key(key, active_key.key_hash)
    
    return {
        "valid": is_valid,
        "key_version": active_key.key_version
    }

# ========== KEY MIGRATION (Teacher → School) ==========

@router.post("/migrate-to-school-mode")
async def migrate_to_school_mode(
    school_id: str,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: Session = Depends(get_db)
):
    """Migrate all student data from teacher keys to school key"""
    school = db.query(School).filter_by(id=school_id).first()
    if not school:
        raise HTTPException(404, "School not found")
    
    # Check if school key exists
    school_key = db.query(SchoolEncryptionKey).filter_by(
        school_id=school_id,
        is_active=True
    ).first()
    if not school_key:
        raise HTTPException(400, "School key not generated yet. Generate school key first.")
    
    # Get all teachers in school
    teachers = db.query(Teacher).filter_by(school_id=school_id).all()
    
    students_migrated = 0
    
    for teacher in teachers:
        # Get teacher key
        teacher_key = db.query(TeacherEncryptionKey).filter_by(
            teacher_id=teacher.id,
            is_active=True
        ).first()
        
        if not teacher_key:
            continue
        
        # Get students encrypted with this teacher's key
        students = db.query(Student).filter_by(
            teacher_id=teacher.id
        ).all()
        
        for student in students:
            # Decrypt with teacher key (need actual key - this is simplified)
            # In real implementation, need to retrieve actual key from secure storage
            # or ask teacher to provide key temporarily
            
            # Re-encrypt with school key
            # encrypted_new = encryption_service.encrypt(decrypted_name, school_key)
            
            # Update student record
            student.teacher_id = None
            student.school_encryption_key_version = school_key.key_version
            # student.encrypted_name = encrypted_new['ciphertext']
            # student.encrypted_name_nonce = encrypted_new['nonce']
            
            students_migrated += 1
    
    db.commit()
    
    # Log migration
    from backend.plugins.kru.models import KeyMigrationLog
    log = KeyMigrationLog(
        school_id=school_id,
        migration_type='teacher_to_school',
        from_key_type='teacher',
        to_key_type='school',
        students_migrated=students_migrated,
        migrated_by=current_user.id,
        reason='Enabled school mode'
    )
    db.add(log)
    db.commit()
    
    return {
        "status": "success",
        "students_migrated": students_migrated,
        "message": "All teachers must import the new school key to continue accessing student data."
    }
```

---

## 6. Frontend Implementation

### 6.1 ไฟล์ใหม่: `frontend/lib/encryption.ts`

```typescript
export interface EncryptedData {
  ciphertext: string;
  nonce: string;
}

export class ClientEncryption {
  private key: Uint8Array | null = null;
  private keyVersion: number | null = null;

  async generateKey(): Promise<Uint8Array> {
    return crypto.getRandomValues(new Uint8Array(32));
  }

  async importKey(base64Key: string): Promise<Uint8Array> {
    const binaryString = atob(base64Key);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }
    this.key = bytes;
    return bytes;
  }

  exportKey(key: Uint8Array): string {
    return btoa(String.fromCharCode(...key));
  }

  async encrypt(plaintext: string, key: Uint8Array): Promise<EncryptedData> {
    const nonce = crypto.getRandomValues(new Uint8Array(12));
    const encoder = new TextEncoder();
    const data = encoder.encode(plaintext);
    
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      key,
      { name: 'AES-GCM' },
      false,
      ['encrypt']
    );
    
    const encrypted = await crypto.subtle.encrypt(
      { name: 'AES-GCM', iv: nonce },
      cryptoKey,
      data
    );
    
    return {
      ciphertext: btoa(String.fromCharCode(...new Uint8Array(encrypted))),
      nonce: btoa(String.fromCharCode(...nonce))
    };
  }

  async decrypt(encrypted: EncryptedData, key: Uint8Array): Promise<string> {
    const ciphertext = Uint8Array.from(atob(encrypted.ciphertext), c => c.charCodeAt(0));
    const nonce = Uint8Array.from(atob(encrypted.nonce), c => c.charCodeAt(0));
    
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      key,
      { name: 'AES-GCM' },
      false,
      ['decrypt']
    );
    
    const decrypted = await crypto.subtle.decrypt(
      { name: 'AES-GCM', iv: nonce },
      cryptoKey,
      ciphertext
    );
    
    const decoder = new TextDecoder();
    return decoder.decode(decrypted);
  }

  async generateAnonymizedId(studentId: string, key: Uint8Array): Promise<string> {
    const encoder = new TextEncoder();
    const data = encoder.encode(studentId);
    
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      key,
      { name: 'HMAC', hash: 'SHA-256' },
      false,
      ['sign']
    );
    
    const signature = await crypto.subtle.sign('HMAC', cryptoKey, data);
    const hash = new Uint8Array(signature);
    const bytes = hash.slice(0, 10);
    return this.base32Encode(bytes);
  }

  private base32Encode(bytes: Uint8Array): string {
    const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
    let result = '';
    let bits = 0;
    let value = 0;
    
    for (const byte of bytes) {
      value = (value << 8) | byte;
      bits += 8;
      
      while (bits >= 5) {
        result += alphabet[(value >>> (bits - 5)) & 31];
        bits -= 5;
      }
    }
    
    if (bits > 0) {
      result += alphabet[(value << (5 - bits)) & 31];
    }
    
    return result;
  }

  setKey(key: Uint8Array, version: number) {
    this.key = key;
    this.keyVersion = version;
  }

  getKey(): { key: Uint8Array; version: number } | null {
    if (!this.key) return null;
    return { key: this.key, version: this.keyVersion! };
  }

  clearKey() {
    this.key = null;
    this.keyVersion = null;
  }
}

export const encryption = new ClientEncryption();
```

### 6.2 ไฟล์ใหม่: `frontend/lib/keyStorage.ts`

```typescript
interface StoredKey {
  key: string;
  keyVersion: number;
  importedAt: string;
}

interface TeacherKeys {
  teacherId: string;
  key: StoredKey;
}

interface SchoolKeys {
  schoolId: string;
  key: StoredKey;
}

const TEACHER_STORAGE_KEY = 'teacher_encryption_keys';
const SCHOOL_STORAGE_KEY = 'school_encryption_keys';

export class KeyStorage {
  private teacherKeys: Map<string, StoredKey> = new Map();
  private schoolKeys: Map<string, StoredKey> = new Map();

  constructor() {
    this.loadFromStorage();
  }

  private loadFromStorage() {
    const teacherStored = localStorage.getItem(TEACHER_STORAGE_KEY);
    if (teacherStored) {
      const data = JSON.parse(teacherStored);
      this.teacherKeys = new Map(Object.entries(data));
    }

    const schoolStored = localStorage.getItem(SCHOOL_STORAGE_KEY);
    if (schoolStored) {
      const data = JSON.parse(schoolStored);
      this.schoolKeys = new Map(Object.entries(data));
    }
  }

  private saveToStorage() {
    const teacherData = Object.fromEntries(this.teacherKeys);
    localStorage.setItem(TEACHER_STORAGE_KEY, JSON.stringify(teacherData));

    const schoolData = Object.fromEntries(this.schoolKeys);
    localStorage.setItem(SCHOOL_STORAGE_KEY, JSON.stringify(schoolData));
  }

  // Teacher Key Methods (Default Mode)
  storeTeacherKey(teacherId: string, key: string, keyVersion: number) {
    this.teacherKeys.set(teacherId, {
      key,
      keyVersion,
      importedAt: new Date().toISOString()
    });
    this.saveToStorage();
  }

  getTeacherKey(teacherId: string): StoredKey | undefined {
    return this.teacherKeys.get(teacherId);
  }

  removeTeacherKey(teacherId: string) {
    this.teacherKeys.delete(teacherId);
    this.saveToStorage();
  }

  hasTeacherKey(teacherId: string): boolean {
    return this.teacherKeys.has(teacherId);
  }

  // School Key Methods (School Mode)
  storeSchoolKey(schoolId: string, key: string, keyVersion: number) {
    this.schoolKeys.set(schoolId, {
      key,
      keyVersion,
      importedAt: new Date().toISOString()
    });
    this.saveToStorage();
  }

  getSchoolKey(schoolId: string): StoredKey | undefined {
    return this.schoolKeys.get(schoolId);
  }

  removeSchoolKey(schoolId: string) {
    this.schoolKeys.delete(schoolId);
    this.saveToStorage();
  }

  hasSchoolKey(schoolId: string): boolean {
    return this.schoolKeys.has(schoolId);
  }

  clearAll() {
    this.teacherKeys.clear();
    this.schoolKeys.clear();
    localStorage.removeItem(TEACHER_STORAGE_KEY);
    localStorage.removeItem(SCHOOL_STORAGE_KEY);
  }

  exportTeacherKeyFile(teacherId: string): void {
    const keyData = this.getTeacherKey(teacherId);
    if (!keyData) {
      throw new Error('No teacher key found');
    }

    const fileContent = JSON.stringify({
      type: 'teacher',
      teacherId,
      key: keyData.key,
      keyVersion: keyData.keyVersion,
      exportedAt: new Date().toISOString()
    }, null, 2);

    const blob = new Blob([fileContent], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sro-teacher-key-${teacherId}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  exportSchoolKeyFile(schoolId: string): void {
    const keyData = this.getSchoolKey(schoolId);
    if (!keyData) {
      throw new Error('No school key found');
    }

    const fileContent = JSON.stringify({
      type: 'school',
      schoolId,
      key: keyData.key,
      keyVersion: keyData.keyVersion,
      exportedAt: new Date().toISOString()
    }, null, 2);

    const blob = new Blob([fileContent], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sro-school-key-${schoolId}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  async importKeyFile(file: File): Promise<{ type: string; id: string; key: string; keyVersion: number }> {
    const content = await file.text();
    const data = JSON.parse(content);
    
    if (!data.type || !data.key || !data.keyVersion) {
      throw new Error('Invalid key file format');
    }

    if (data.type === 'teacher') {
      if (!data.teacherId) throw new Error('Missing teacherId');
      
      const response = await fetch(`/api/v1/encryption/teacher-key/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          teacher_id: data.teacherId,
          key_b64: data.key
        })
      });

      const result = await response.json();
      if (!result.valid) {
        throw new Error('Invalid teacher key');
      }

      this.storeTeacherKey(data.teacherId, data.key, data.keyVersion);
      return { type: 'teacher', id: data.teacherId, key: data.key, keyVersion: data.keyVersion };
    } else if (data.type === 'school') {
      if (!data.schoolId) throw new Error('Missing schoolId');
      
      const response = await fetch(`/api/v1/encryption/school-key/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          school_id: data.schoolId,
          key_b64: data.key
        })
      });

      const result = await response.json();
      if (!result.valid) {
        throw new Error('Invalid school key');
      }

      this.storeSchoolKey(data.schoolId, data.key, data.keyVersion);
      return { type: 'school', id: data.schoolId, key: data.key, keyVersion: data.keyVersion };
    } else {
      throw new Error('Unknown key type');
    }
  }
}

export const keyStorage = new KeyStorage();
```

### 6.3 ไฟล์ใหม่: `frontend/components/KeyManagement.tsx`

```tsx
import { useState } from 'react';
import { keyStorage } from '@/lib/keyStorage';

interface KeyManagementProps {
  teacherId?: string;
  schoolId?: string;
  schoolModeEnabled?: boolean;
}

export function KeyManagement({ teacherId, schoolId, schoolModeEnabled }: KeyManagementProps) {
  const [hasTeacherKey, setHasTeacherKey] = useState(teacherId ? keyStorage.hasTeacherKey(teacherId) : false);
  const [hasSchoolKey, setHasSchoolKey] = useState(schoolId ? keyStorage.hasSchoolKey(schoolId) : false);
  const [teacherKeyVersion, setTeacherKeyVersion] = useState<number | null>(
    teacherId ? keyStorage.getTeacherKey(teacherId)?.keyVersion || null : null
  );
  const [schoolKeyVersion, setSchoolKeyVersion] = useState<number | null>(
    schoolId ? keyStorage.getSchoolKey(schoolId)?.keyVersion || null : null
  );

  const handleImport = async (file: File) => {
    try {
      const result = await keyStorage.importKeyFile(file);
      if (result.type === 'teacher') {
        setHasTeacherKey(true);
        setTeacherKeyVersion(result.keyVersion);
      } else if (result.type === 'school') {
        setHasSchoolKey(true);
        setSchoolKeyVersion(result.keyVersion);
      }
      alert('Key imported successfully');
    } catch (error) {
      alert('Failed to import key: ' + error);
    }
  };

  const handleExportTeacherKey = () => {
    if (!teacherId) return;
    try {
      keyStorage.exportTeacherKeyFile(teacherId);
    } catch (error) {
      alert('Failed to export teacher key: ' + error);
    }
  };

  const handleExportSchoolKey = () => {
    if (!schoolId) return;
    try {
      keyStorage.exportSchoolKeyFile(schoolId);
    } catch (error) {
      alert('Failed to export school key: ' + error);
    }
  };

  const handleRemoveTeacherKey = () => {
    if (!teacherId) return;
    if (confirm('Are you sure you want to remove your teacher key?')) {
      keyStorage.removeTeacherKey(teacherId);
      setHasTeacherKey(false);
      setTeacherKeyVersion(null);
    }
  };

  const handleRemoveSchoolKey = () => {
    if (!schoolId) return;
    if (confirm('Are you sure you want to remove the school key?')) {
      keyStorage.removeSchoolKey(schoolId);
      setHasSchoolKey(false);
      setSchoolKeyVersion(null);
    }
  };

  return (
    <div className="bg-white rounded-xl p-6 shadow-sm">
      <h3 className="text-lg font-semibold mb-4">🔐 Encryption Key Management</h3>
      
      {/* Teacher Key Section (Default Mode) */}
      {!schoolModeEnabled && teacherId && (
        <div className="mb-6 p-4 border rounded-lg">
          <h4 className="font-medium mb-3">👤 Teacher Key (Default Mode)</h4>
          
          {hasTeacherKey ? (
            <div className="space-y-4">
              <div className="flex items-center gap-2 text-green-600">
                <span className="text-2xl">✓</span>
                <span>Teacher key loaded (Version {teacherKeyVersion})</span>
              </div>
              
              <div className="flex gap-2">
                <button onClick={handleExportTeacherKey} className="px-4 py-2 bg-blue-600 text-white rounded-lg">
                  Export Teacher Key
                </button>
                <button onClick={handleRemoveTeacherKey} className="px-4 py-2 bg-red-600 text-white rounded-lg">
                  Remove Key
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center gap-2 text-yellow-600">
                <span className="text-2xl">🔒</span>
                <span>No teacher key - Student names will be hidden</span>
              </div>
              
              <div>
                <label className="block text-sm font-medium mb-2">Import Teacher Key File</label>
                <input
                  type="file"
                  accept=".json"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) handleImport(file);
                  }}
                  className="border rounded-lg px-4 py-2"
                />
              </div>
            </div>
          )}
        </div>
      )}

      {/* School Key Section (School Mode) */}
      {schoolModeEnabled && schoolId && (
        <div className="p-4 border rounded-lg">
          <h4 className="font-medium mb-3">🏫 School Key (School Mode)</h4>
          
          {hasSchoolKey ? (
            <div className="space-y-4">
              <div className="flex items-center gap-2 text-green-600">
                <span className="text-2xl">✓</span>
                <span>School key loaded (Version {schoolKeyVersion})</span>
              </div>
              
              <div className="flex gap-2">
                <button onClick={handleExportSchoolKey} className="px-4 py-2 bg-blue-600 text-white rounded-lg">
                  Export School Key
                </button>
                <button onClick={handleRemoveSchoolKey} className="px-4 py-2 bg-red-600 text-white rounded-lg">
                  Remove Key
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center gap-2 text-yellow-600">
                <span className="text-2xl">🔒</span>
                <span>No school key - Student names will be hidden</span>
              </div>
              
              <div>
                <label className="block text-sm font-medium mb-2">Import School Key File</label>
                <input
                  type="file"
                  accept=".json"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) handleImport(file);
                  }}
                  className="border rounded-lg px-4 py-2"
                />
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
```

---

## 7. Data Upload Workflow (Option A - Recommended)

### 7.1 Default Mode: Teacher Key + Student Master List

```
Step 1: First Login - Key Generation
┌─────────────────────────────────────────────────────────────────┐
│ 1. ครู login ครั้งแรก                                              │
│ 2. System auto-generates teacher key                             │
│ 3. Key file downloaded automatically (sro-teacher-key-{id}.json)│
│ 4. Teacher saves key file securely                              │
│ 5. Key stored in browser localStorage                           │
└─────────────────────────────────────────────────────────────────┘

Step 2: Upload Student Master List
┌─────────────────────────────────────────────────────────────────┐
│ 1. ครูอัปโหลดไฟล์นักเรียน (CSV)                                    │
│    Format: student_id, name, classroom, grade_level              │
│ 2. Frontend validates CSV format                                │
│ 3. Frontend encrypts each student:                               │
│    - Generate anonymized_id (HMAC-SHA256 → Base32)               │
│    - Encrypt name with teacher key (AES-256-GCM)                 │
│    - Encrypt student_id with teacher key (AES-256-GCM)           │
│ 4. Send to backend:                                              │
│    {                                                             │
│      anonymized_id: "ABC123XYZ",                                 │
│      encrypted_name: { ciphertext, nonce },                      │
│      encrypted_student_id: { ciphertext, nonce },               │
│      teacher_id: teacher.id,                                     │
│      school_id: teacher.school_id,                               │
│      classroom: "ม.1/1",                                         │
│      grade_level: 1                                              │
│    }                                                             │
│ 5. Backend stores in students table                              │
│ 6. Master list created → available for validation                │
└─────────────────────────────────────────────────────────────────┘

Step 3: Upload Score File
┌─────────────────────────────────────────────────────────────────┐
│ 1. ครูอัปโหลดไฟล์คะแนน (CSV)                                      │
│    Format: student_id, score, assessment_date                     │
│ 2. Frontend reads CSV                                            │
│ 3. For each row:                                                 │
│    a. Lookup student_id in master list (by student_id)           │
│    b. If found → use existing anonymized_id                       │
│    c. If not found → error "Student not in master list"          │
│    d. Encrypt score data if needed (optional)                     │
│ 4. Send to backend:                                              │
│    {                                                             │
│      anonymized_id: "ABC123XYZ",  ← from master list              │
│      score: 85,                                                  │
│      assessment_date: "2026-05-24"                               │
│    }                                                             │
│ 5. Backend stores in student_performances table                  │
└─────────────────────────────────────────────────────────────────┘
```

### 7.2 Benefits of Option A

| ข้อดี | คำอธิบาย |
|---|---|
| **Data Validation** | Master list ใช้ validate ชื่อในไฟล์คะแนน → ป้องกันชื่อผิด/สะกดผิด |
| **Prevent Duplicates** | ไม่สร้างนักเรียนซ้ำ → ข้อมูลสะอาด |
| **Consistent IDs** | anonymized_id คงที่ → ง่ายต่อการ track |
| **PDPA Compliance** | ข้อมูลถูกต้อง → ลดความเสี่ยงด้านกฎหมาย |
| **Better Analytics** | Master list → สามารถวิเคราะห์ประวัตินักเรียนได้ |

### 7.3 CSV Format Examples

**Student Master List (students.csv):**
```csv
student_id,name,classroom,grade_level
10101,สมชาย ใจดี,ม.1/1,1
10102,สมหญิง มีสุข,ม.1/1,1
10103,นาย รักเรียน,ม.1/2,1
```

**Score File (scores.csv):**
```csv
student_id,score,assessment_date,assessment_type
10101,85,2026-05-24,midterm
10102,92,2026-05-24,midterm
10103,78,2026-05-24,midterm
```

---

## 8. Key Sharing Workflow

### 8.1 Default Mode: Teacher Key (No Sharing Required)

```
1. ครู A (First Login):
   - System auto-generates teacher key
   - Key file downloaded automatically
   - Teacher saves key file securely
   - Key stored in browser localStorage

2. ครู A (Subsequent Logins):
   - Key already in localStorage
   - Student names visible automatically
   - No need to re-import key
```

### 8.2 School Mode: School Key Sharing

```
1. Admin:
   - Generate school key for the school
   - Download school key file
   - Distribute to all teachers in school

2. ครู A:
   - Login → Dashboard
   - Click "Import School Key File" → Select sro-school-key-{school_id}.json
   - Backend verifies key hash
   - Key stored in browser localStorage
   - Student names now visible

3. ครู B:
   - Same process as ครู A
   - Import same school key file
   - Can now decrypt all students in school
```

### 8.3 Migration: Teacher Key → School Key

```
1. Admin:
   - Generate school key (if not exists)
   - Click "Migrate to School Mode"
   - Backend re-encrypts all student data
   - Notify all teachers to import new school key

2. ครู A:
   - Receive notification about migration
   - Import new school key file
   - Old teacher key no longer needed
   - Student names still visible (now using school key)
```

---

## 9. UI/UX Requirements

### 9.1 Key Status Badge in Shared Sidebar

**Location:** ด้านบนสุดของ Shared Sidebar (แถบตัวกรองฝั่งซ้าย)

**Default State (No Key Imported):**
```
┌─────────────────────────────────────────┐
│ 🔒 ชื่อนักเรียน: ล็อกรหัสอนิรนาม          │
│ [ 🔑 ปลดล็อกชื่อจริง ]                  │
└─────────────────────────────────────────┘
```
- สีแดง (Red background)
- ไอคอน 🔒
- ข้อความ: "ชื่อนักเรียน: ล็อกรหัสอนิรนาม"
- ปุ่มเล็ก: "[ 🔑 ปลดล็อกชื่อจริง ]" → เปิด modal สำหรับ import key file

**Unlocked State (Key Imported):**
```
┌─────────────────────────────────────────┐
│ 🟢 ชื่อนักเรียน: ถอดรหัสลับแล้ว (Local Only) │
└─────────────────────────────────────────┘
```
- สีเขียว (Green background)
- ไอคอน 🟢
- ข้อความ: "ชื่อนักเรียน: ถอดรหัสลับแล้ว (Local Only)"
- ไม่มีปุ่ม (หรือมีปุ่มล็อกใหม่ถ้าต้องการ)

### 9.2 Dynamic Masking Engine

**Behavior:**

| State | Tab 1 (Student List) | Tab 3 (Individual SRO) | Other Tables |
|---|---|---|---|
| **Locked (Red)** | Show anonymized IDs: "STD-001", "STD-003" | Show anonymized IDs in split-screen | Show anonymized IDs |
| **Unlocked (Green)** | Show real names: "ด.ช. สมชาย ใจดี" | Show real names in split-screen | Show real names |

**Implementation:**

```typescript
// frontend/lib/maskingEngine.ts
export class MaskingEngine {
  private isUnlocked: boolean = false;
  private key: Uint8Array | null = null;

  constructor() {
    this.checkKeyStatus();
  }

  private checkKeyStatus() {
    // Check if teacher or school key exists in localStorage
    const teacherKey = keyStorage.getTeacherKey(currentTeacherId);
    const schoolKey = keyStorage.getSchoolKey(currentSchoolId);
    this.isUnlocked = !!(teacherKey || schoolKey);
  }

  getDisplayName(student: Student): string {
    if (this.isUnlocked && this.key) {
      // Decrypt real name
      return this.decryptName(student.encrypted_name, this.key);
    }
    // Return anonymized ID
    return student.anonymized_id;
  }

  unlock(key: Uint8Array) {
    this.key = key;
    this.isUnlocked = true;
    // Trigger re-render across all tabs
    this.notifyAllTabs();
  }

  lock() {
    this.key = null;
    this.isUnlocked = false;
    // Trigger re-render across all tabs
    this.notifyAllTabs();
  }

  private notifyAllTabs() {
    // Use event bus or context to notify all components
    window.dispatchEvent(new CustomEvent('key-status-changed'));
  }
}

export const maskingEngine = new MaskingEngine();
```

**Component Integration:**

```tsx
// frontend/components/StudentTable.tsx
import { maskingEngine } from '@/lib/maskingEngine';

export function StudentTable({ students }: { students: Student[] }) {
  useEffect(() => {
    const handleKeyChange = () => forceUpdate();
    window.addEventListener('key-status-changed', handleKeyChange);
    return () => window.removeEventListener('key-status-changed', handleKeyChange);
  }, []);

  return (
    <table>
      {students.map(student => (
        <tr key={student.id}>
          <td>{maskingEngine.getDisplayName(student)}</td>
        </tr>
      ))}
    </table>
  );
}
```

### 9.3 Key Recovery System (Passphrase)

**Component:** `frontend/components/KeyRecovery.tsx`

```tsx
export function KeyRecovery() {
  const [passphrase, setPassphrase] = useState('');
  const [isRecovering, setIsRecovering] = useState(false);

  const handleRecover = async () => {
    setIsRecovering(true);
    try {
      // Derive key from 12-word passphrase
      const key = await deriveKeyFromPassphrase(passphrase);
      
      // Verify with backend
      const isValid = await verifyKey(key);
      
      if (isValid) {
        keyStorage.storeTeacherKey(teacherId, key, version);
        alert('Key recovered successfully');
      } else {
        alert('Invalid passphrase');
      }
    } catch (error) {
      alert('Recovery failed: ' + error);
    } finally {
      setIsRecovering(false);
    }
  };

  return (
    <div className="p-4 border rounded-lg">
      <h4 className="font-medium mb-3">🔑 Key Recovery (Passphrase)</h4>
      <p className="text-sm text-gray-600 mb-3">
        Enter your 12-word passphrase to recover your encryption key
      </p>
      <textarea
        value={passphrase}
        onChange={(e) => setPassphrase(e.target.value)}
        placeholder="word1 word2 word3 ... word12"
        className="w-full border rounded-lg p-2 mb-2"
        rows={2}
      />
      <button
        onClick={handleRecover}
        disabled={isRecovering}
        className="px-4 py-2 bg-blue-600 text-white rounded-lg"
      >
        {isRecovering ? 'Recovering...' : 'Recover Key'}
      </button>
    </div>
  );
}
```

**Passphrase Derivation:**

```typescript
// frontend/lib/passphrase.ts
export async function deriveKeyFromPassphrase(passphrase: string): Promise<Uint8Array> {
  const words = passphrase.trim().split(/\s+/);
  if (words.length !== 12) {
    throw new Error('Passphrase must be exactly 12 words');
  }

  // Convert words to entropy (BIP-39 style)
  const entropy = await mnemonicToEntropy(passphrase);
  
  // Derive AES-256 key using PBKDF2
  const key = await crypto.subtle.importKey(
    'raw',
    new TextEncoder().encode(passphrase),
    { name: 'PBKDF2' },
    false,
    ['deriveKey']
  );

  const derivedKey = await crypto.subtle.deriveKey(
    {
      name: 'PBKDF2',
      salt: new TextEncoder().encode('sro-student-encryption'),
      iterations: 100000,
      hash: 'SHA-256'
    },
    key,
    { name: 'AES-GCM', length: 256 },
    true,
    ['encrypt', 'decrypt']
  );

  const rawKey = await crypto.subtle.exportKey('raw', derivedKey);
  return new Uint8Array(rawKey);
}
```

### 9.4 Client-Side Migration (Zero-Knowledge)

**Workflow:**

```
1. Admin triggers "Migrate to School Mode"
2. Backend sends migration request to all teachers
3. Each teacher's browser:
   a. Receives migration request
   b. Decrypts all student data with teacher key (client-side)
   c. Encrypts with school key (client-side)
   d. Sends re-encrypted data to backend
   e. Backend never sees plaintext (Zero-Knowledge)
4. Backend updates students table
5. Notification: Migration complete
```

**Implementation:**

```typescript
// frontend/lib/clientSideMigration.ts
export async function migrateToSchoolMode(
  teacherKey: Uint8Array,
  schoolKey: Uint8Array,
  students: Student[]
): Promise<MigratedStudent[]> {
  const migrated: MigratedStudent[] = [];

  for (const student of students) {
    // Step 1: Decrypt with teacher key (client-side)
    const decryptedName = await encryption.decrypt(
      { ciphertext: student.encrypted_name, nonce: student.encrypted_name_nonce },
      teacherKey
    );
    
    const decryptedStudentId = await encryption.decrypt(
      { ciphertext: student.encrypted_student_id, nonce: student.encrypted_student_id_nonce },
      teacherKey
    );

    // Step 2: Encrypt with school key (client-side)
    const encryptedName = await encryption.encrypt(decryptedName, schoolKey);
    const encryptedStudentId = await encryption.encrypt(decryptedStudentId, schoolKey);

    // Step 3: Generate new anonymized ID with school key
    const newAnonymizedId = await encryption.generateAnonymizedId(decryptedStudentId, schoolKey);

    migrated.push({
      id: student.id,
      anonymized_id: newAnonymizedId,
      encrypted_name: encryptedName.ciphertext,
      encrypted_name_nonce: encryptedName.nonce,
      encrypted_student_id: encryptedStudentId.ciphertext,
      encrypted_student_id_nonce: encryptedStudentId.nonce,
      school_encryption_key_version: schoolKeyVersion
    });
  }

  return migrated;
}

// Usage in component
const handleMigration = async () => {
  const teacherKey = await encryption.importKey(keyStorage.getTeacherKey(teacherId).key);
  const schoolKey = await encryption.importKey(keyStorage.getSchoolKey(schoolId).key);
  
  const students = await fetchStudents();
  const migrated = await migrateToSchoolMode(teacherKey, schoolKey, students);
  
  // Send re-encrypted data to backend (never plaintext)
  await fetch('/api/v1/encryption/migrate-to-school-mode', {
    method: 'POST',
    body: JSON.stringify({ migrated_students: migrated })
  });
};
```

**Backend Endpoint (Zero-Knowledge):**

```python
@router.post("/migrate-to-school-mode")
async def migrate_to_school_mode(
    migration_data: MigrationRequest,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: Session = Depends(get_db)
):
    """
    Zero-Knowledge Migration:
    - Backend receives already re-encrypted data
    - Backend never sees plaintext
    - Backend only updates encrypted data
    """
    for student_data in migration_data.migrated_students:
        student = db.query(Student).filter_by(id=student_data.id).first()
        if student:
            student.anonymized_id = student_data.anonymized_id
            student.encrypted_name = student_data.encrypted_name
            student.encrypted_name_nonce = student_data.encrypted_name_nonce
            student.encrypted_student_id = student_data.encrypted_student_id
            student.encrypted_student_id_nonce = student_data.encrypted_student_id_nonce
            student.teacher_id = None
            student.school_encryption_key_version = student_data.school_encryption_key_version
    
    db.commit()
    
    return {"status": "success", "migrated": len(migration_data.migrated_students)}
```

---

## 10. ขั้นตอนการ Implement

### Phase 1: Database Schema (1 วัน)
- [ ] เพิ่ม columns ใน `students` table (teacher_id, school_encryption_key_version)
- [ ] สร้าง `teacher_encryption_keys` table (Default Mode)
- [ ] สร้าง `school_encryption_keys` table (School Mode)
- [ ] สร้าง `key_migration_logs` table (audit)
- [ ] สร้าง Alembic migration
- [ ] Run migration

### Phase 2: Backend Encryption Service (2 วัน)
- [ ] สร้าง `encryption_service.py`
- [ ] Implement AES-256-GCM encryption/decryption
- [ ] Implement key generation/derivation
- [ ] Implement anonymized ID generation
- [ ] เขียน unit tests

### Phase 3: Backend API - Teacher Keys (2 วัน)
- [ ] สร้าง `/api/v1/encryption/teacher-key/generate` endpoint
- [ ] สร้าง `/api/v1/encryption/teacher-key/verify` endpoint
- [ ] Implement auto-generation on first teacher login
- [ ] เขียน integration tests

### Phase 4: Backend API - School Keys (1 วัน)
- [ ] สร้าง `/api/v1/encryption/school-key/generate` endpoint
- [ ] สร้าง `/api/v1/encryption/school-key/verify` endpoint
- [ ] Implement RBAC (admin/school_admin only)
- [ ] เขียน integration tests

### Phase 5: Backend API - Key Migration (2 วัน)
- [ ] สร้าง `/api/v1/encryption/migrate-to-school-mode` endpoint
- [ ] Implement teacher key → school key migration logic
- [ ] Implement re-encryption of all student data
- [ ] Implement migration logging
- [ ] เขียน integration tests

### Phase 6: Frontend Encryption Library (2 วัน)
- [ ] สร้าง `encryption.ts`
- [ ] Implement Web Crypto API wrapper
- [ ] Implement AES-256-GCM encryption/decryption
- [ ] Implement anonymized ID generation
- [ ] เขียน unit tests

### Phase 7: Frontend Key Storage (1 วัน)
- [ ] สร้าง `keyStorage.ts`
- [ ] Implement teacher key localStorage management
- [ ] Implement school key localStorage management
- [ ] Implement key file export/import (both types)
- [ ] Implement key verification with backend

### Phase 8: Frontend UI Components (3 วัน)
- [ ] สร้าง `KeyManagement.tsx` (supports both modes)
- [ ] สร้าง `KeyStatusBadge.tsx` (Shared Sidebar integration)
- [ ] สร้าง `KeyRecovery.tsx` (12-word passphrase recovery)
- [ ] สร้าง `maskingEngine.ts` (Dynamic Masking Engine)
- [ ] แก้ไข `StudentTable.tsx` ให้รองรับ decryption (both key types)
- [ ] แก้ไข Tab 3 (Individual SRO) ให้รองรับ dynamic masking
- [ ] เพิ่ม key status indicator
- [ ] เพิ่ม warning เมื่อไม่มี key
- [ ] เพิ่ม migration notification UI

### Phase 9: Integration - Default Mode (2 วัน)
- [ ] Test teacher key auto-generation
- [ ] Test teacher key export/import
- [ ] Test encryption/decryption with teacher key
- [ ] Test without teacher key (anonymized view)
- [ ] Performance testing

### Phase 10: Integration - School Mode (2 วัน)
- [ ] Test school key generation
- [ ] Test school key distribution
- [ ] Test key migration (teacher → school)
- [ ] Test encryption/decryption with school key
- [ ] Test multi-teacher access with school key
- [ ] Performance testing

### Phase 11: UI/UX Testing (2 วัน)
- [ ] Test Key Status Badge (red/green states)
- [ ] Test Dynamic Masking Engine (all tabs)
- [ ] Test key unlock/lock workflow
- [ ] Test Key Recovery (12-word passphrase)
- [ ] Test Client-Side Migration (Zero-Knowledge)
- [ ] Test real-time name switching across tabs

### Phase 12: Documentation (1 วัน)
- [ ] Update user manual (both modes)
- [ ] Update admin manual (migration process)
- [ ] Create key management guide
- [ ] Create security best practices guide
- [ ] Create UI/UX guide for key status badge

---

## 11. ไฟล์ที่ต้องสร้าง/แก้ไข

| ไฟล์ | สถานะ | หมายเหตุ |
|---|---|---|
| `backend/alembic/versions/xxx_add_student_encryption.py` | ใหม่ | Migration (teacher + school keys) |
| `backend/app/services/encryption_service.py` | ใหม่ | Encryption service |
| `backend/app/api/v1/encryption/__init__.py` | ใหม่ | Encryption API (teacher + school + migration) |
| `backend/app/api/v1/students.py` | แก้ | Add encryption support (both modes) |
| `backend/plugins/kru/models.py` | แก้ | Add TeacherEncryptionKey, SchoolEncryptionKey, KeyMigrationLog models |
| `backend/plugins/kru/schemas.py` | แก้ | Add encryption schemas (both modes) |
| `frontend/lib/encryption.ts` | ใหม่ | Client encryption library |
| `frontend/lib/keyStorage.ts` | ใหม่ | Key storage management (teacher + school) |
| `frontend/lib/maskingEngine.ts` | ใหม่ | Dynamic Masking Engine |
| `frontend/lib/passphrase.ts` | ใหม่ | Passphrase derivation (12-word recovery) |
| `frontend/lib/clientSideMigration.ts` | ใหม่ | Client-side migration (Zero-Knowledge) |
| `frontend/components/KeyManagement.tsx` | ใหม่ | Key management UI (both modes) |
| `frontend/components/KeyStatusBadge.tsx` | ใหม่ | Key status badge (Shared Sidebar) |
| `frontend/components/KeyRecovery.tsx` | ใหม่ | Key recovery UI (12-word passphrase) |
| `frontend/components/StudentTable.tsx` | แก้ | Add decryption support (both key types) |
| `frontend/components/SharedSidebar.tsx` | แก้ | Add KeyStatusBadge integration |
| `frontend/app/dashboard/[tab]/page.tsx` | แก้ | Integrate maskingEngine for Tab 3 |

---

## 12. Risk Assessment

| Risk | ความเสี่ยง | วิธีลดความเสี่ยง |
|---|---|---|
| Key รั่วจาก browser | กลาง | ใช้ sessionStorage, encrypt key ด้วย user password |
| Key file รั่วระหว่างแชร์ | กลาง | แนะนำ secure channel, สามารถ add password protection |
| Performance impact จาก encryption | ต่ำ | AES-GCM รวดเร็ว, decrypt on-demand |
| Key rotation ซับซ้อน | กลาง | Versioning system, automated re-encryption |
| Browser compatibility | ต่ำ | Web Crypto API รองรับใน modern browsers |
| Passphrase brute force | กลาง | 12-word passphrase (2048 bits entropy), PBKDF2 100k iterations |
| Client-side migration failure | กลาง | Fallback to server-side migration, retry mechanism |
| Real-time masking sync issues | ต่ำ | Event-based notification system, debouncing |
| Key status badge confusion | ต่ำ | Clear visual indicators (red/green), tooltips |

---

## 13. Success Criteria

### Core Functionality
- [ ] Student data stored in DB ด้วย anonymized ID + encrypted name
- [ ] Key ไม่ถูกเก็บใน DB (เก็บเฉพาะ hash)
- [ ] Key เก็บใน browser localStorage
- [ ] ครูสามารถ import/export key file ได้
- [ ] Key สามารถแชร์ให้ครูคนอื่นในโรงเรียนเดียวกันได้ (school mode)
- [ ] ไม่มี key → แสดง anonymized ID + lock icon
- [ ] มี key → แสดงชื่อจริงหลัง decrypt
- [ ] Key rotation ทำงานได้
- [ ] Audit logging บันทึกทุกการ key operation
- [ ] Performance ไม่ลดลงมากกว่า 15% หลังใช้ encryption

### UI/UX Requirements
- [ ] Key Status Badge แสดงใน Shared Sidebar (ด้านบนสุด)
- [ ] สถานะ Locked (แดง): แสดง "🔒 ชื่อนักเรียน: ล็อกรหัสอนิรนาม" + ปุ่มปลดล็อก
- [ ] สถานะ Unlocked (เขียว): แสดง "🟢 ชื่อนักเรียน: ถอดรหัสลับแล้ว (Local Only)"
- [ ] Dynamic Masking Engine ทำงานใน Tab 1 (Student List)
- [ ] Dynamic Masking Engine ทำงานใน Tab 3 (Individual SRO split-screen)
- [ ] Locked state → แสดง anonymized IDs (STD-001, STD-003)
- [ ] Unlocked state → แสดงชื่อจริง (ด.ช. สมชาย ใจดี)
- [ ] Real-time switching ข้ามทุกแท็บเมื่อ unlock/lock
- [ ] Key Recovery ด้วย 12-word passphrase ทำงานได้
- [ ] Client-Side Migration (Zero-Knowledge) ทำงานได้

### Security Requirements
- [ ] Passphrase brute force resistance (12 words, PBKDF2 100k iterations)
- [ ] Zero-Knowledge migration (backend ไม่เห็น plaintext)
- [ ] Key never stored in backend (เก็บเฉพาะ hash)
- [ ] Key file encrypted/secure transfer option |

---

## 14. Dependencies กับ Plan อื่น

| Plan | ความสัมพันธ์ |
|---|---|
| RBAC + School Mode | ต้องการ RBAC เพื่อ control ใครสามารถ generate/import key ได้ |
| Curriculum Standards Import Pipeline | ไม่เกี่ยวข้อง — สามารถ implement แยกกันได้ |
| Analytics Dashboard | ต้องการ decryption logic เพื่อแสดงชื่อนักเรียนใน dashboard |
| Shared Sidebar UI | ต้องการ integration กับ Key Status Badge ใน Shared Sidebar |
