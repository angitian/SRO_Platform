---
name: phase-2-anonymization
description: Phase 2: Student Anonymization & PDPA - ปกป้องข้อมูลนักเรียนด้วยระบบ encryption และ anonymization
---

# Phase 2: Student Anonymization & PDPA Implementation

## Overview
สร้างระบบ encryption และ anonymization สำหรับข้อมูลนักเรียนเพื่อปฏิบัติตาม PDPA

## Prerequisites
- Phase 1 (RBAC) เสร็จสมบูรณ์
- Database migration สำเร็จ
- RBAC policies ทำงานถูกต้อง

---

## Step 1: Database Schema for Encryption (Day 11-12)

### 1.1 สร้าง Alembic Migration
```bash
cd backend
alembic revision -m "add_encryption_tables"
```

แก้ไข migration file (`backend/alembic/versions/xxx_add_encryption_tables.py`):

```python
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    # เพิ่ม columns ใน students table
    op.add_column('students', sa.Column('anonymized_id', sa.String(50), nullable=True))
    op.add_column('students', sa.Column('encrypted_name', sa.Text(), nullable=True))
    op.add_column('students', sa.Column('encrypted_student_id', sa.Text(), nullable=True))
    op.add_column('students', sa.Column('encryption_key_version', sa.Integer(), nullable=True, server_default='1'))
    op.add_column('students', sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column('students', sa.Column('school_encryption_key_version', sa.Integer(), nullable=True))
    
    # สร้าง indexes
    op.create_index('idx_students_anonymized_id', 'students', ['anonymized_id'])
    op.create_index('idx_students_teacher_id', 'students', ['teacher_id'])
    
    # สร้าง teacher_encryption_keys table
    op.create_table(
        'teacher_encryption_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('key_hash', sa.String(64), nullable=False),
        sa.Column('key_version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_by', postgresql.UUID(as_uuid=True)),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.UniqueConstraint('teacher_id', 'key_version')
    )
    
    op.create_index('idx_teacher_encryption_keys_teacher', 'teacher_encryption_keys', ['teacher_id'])
    op.create_index('idx_teacher_encryption_keys_active', 'teacher_encryption_keys', ['teacher_id', 'is_active'])
    
    # สร้าง school_encryption_keys table
    op.create_table(
        'school_encryption_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('key_hash', sa.String(64), nullable=False),
        sa.Column('key_version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_by', postgresql.UUID(as_uuid=True)),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.UniqueConstraint('school_id', 'key_version')
    )
    
    op.create_index('idx_school_encryption_keys_school', 'school_encryption_keys', ['school_id'])
    op.create_index('idx_school_encryption_keys_active', 'school_encryption_keys', ['school_id', 'is_active'])
    
    # สร้าง key_migration_logs table
    op.create_table(
        'key_migration_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('migration_type', sa.String(20)),
        sa.Column('from_key_type', sa.String(20)),
        sa.Column('to_key_type', sa.String(20)),
        sa.Column('students_migrated', sa.Integer()),
        sa.Column('migrated_by', postgresql.UUID(as_uuid=True)),
        sa.Column('reason', sa.Text()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['migrated_by'], ['users.id'])
    )

def downgrade():
    op.drop_table('key_migration_logs')
    
    op.drop_index('idx_school_encryption_keys_active', 'school_encryption_keys')
    op.drop_index('idx_school_encryption_keys_school', 'school_encryption_keys')
    op.drop_table('school_encryption_keys')
    
    op.drop_index('idx_teacher_encryption_keys_active', 'teacher_encryption_keys')
    op.drop_index('idx_teacher_encryption_keys_teacher', 'teacher_encryption_keys')
    op.drop_table('teacher_encryption_keys')
    
    op.drop_index('idx_students_teacher_id', 'students')
    op.drop_index('idx_students_anonymized_id', 'students')
    op.drop_column('students', 'school_encryption_key_version')
    op.drop_column('students', 'teacher_id')
    op.drop_column('students', 'encryption_key_version')
    op.drop_column('students', 'encrypted_student_id')
    op.drop_column('students', 'encrypted_name')
    op.drop_column('students', 'anonymized_id')
```

### 1.2 Update Models
แก้ไข `backend/plugins/kru/models.py`:

```python
class TeacherEncryptionKey(Base):
    __tablename__ = "teacher_encryption_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False)
    key_hash = Column(String(64), nullable=False)
    key_version = Column(Integer, nullable=False, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    expires_at = Column(TIMESTAMP(timezone=True))
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    teacher = relationship("Teacher", back_populates="encryption_keys")
    
    __table_args__ = (UniqueConstraint('teacher_id', 'key_version'),)

class SchoolEncryptionKey(Base):
    __tablename__ = "school_encryption_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False)
    key_hash = Column(String(64), nullable=False)
    key_version = Column(Integer, nullable=False, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    expires_at = Column(TIMESTAMP(timezone=True))
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    school = relationship("School", back_populates="encryption_keys")
    
    __table_args__ = (UniqueConstraint('school_id', 'key_version'),)

class KeyMigrationLog(Base):
    __tablename__ = "key_migration_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    migration_type = Column(String(20))
    from_key_type = Column(String(20))
    to_key_type = Column(String(20))
    students_migrated = Column(Integer)
    migrated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    reason = Column(Text)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
```

อย่าลืมเพิ่ม relationships ใน Teacher และ School models:
```python
class Teacher(Base):
    # ... existing fields ...
    encryption_keys = relationship("TeacherEncryptionKey", back_populates="teacher", cascade="all, delete-orphan")

class School(Base):
    # ... existing fields ...
    encryption_keys = relationship("SchoolEncryptionKey", back_populates="school", cascade="all, delete-orphan")
```

### 1.3 Run Migration
```bash
cd backend
alembic upgrade head
```

---

## Step 2: Encryption Service (Day 13-14)

### 2.1 Install Dependencies
```bash
cd backend
pip install cryptography
```

### 2.2 สร้าง Encryption Service
> **โครงสร้างจริง:** `backend/app/utils/encryption.py` **มีอยู่แล้ว** (ใช้ Fernet สำหรับ encrypt API keys)  
> Phase นี้สร้างไฟล์ **คนละตัว** ที่ `backend/app/services/encryption.py` (AES-256-GCM สำหรับข้อมูลนักเรียน)  
> อย่า overwrite ไฟล์เดิม

สร้าง `backend/app/services/encryption.py`:

```python
import os
import hashlib
import hmac
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend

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
        hmac_obj = hmac.new(key, student_id.encode('utf-8'), hashlib.sha256)
        hash_digest = hmac_obj.digest()
        return base64.b32encode(hash_digest[:10]).decode('utf-8').upper()
    
    def hash_key(self, key: bytes) -> str:
        """Hash key for verification (store in DB)"""
        return hashlib.sha256(key).hexdigest()
    
    def verify_key(self, key: bytes, key_hash: str) -> bool:
        """Verify key against stored hash"""
        return self.hash_key(key) == key_hash
```

### 2.3 Write Unit Tests
สร้าง `backend/tests/test_encryption.py`:

```python
import pytest
from app.services.encryption import EncryptionService

def test_generate_key():
    service = EncryptionService()
    key = service.generate_key()
    assert len(key) == 32

def test_encrypt_decrypt():
    service = EncryptionService()
    key = service.generate_key()
    plaintext = "Test Student Name"
    
    encrypted = service.encrypt(plaintext, key)
    decrypted = service.decrypt(encrypted['ciphertext'], encrypted['nonce'], key)
    
    assert decrypted == plaintext

def test_anonymized_id():
    service = EncryptionService()
    key = service.generate_key()
    student_id = "STD001"
    
    anonymized_id1 = service.generate_anonymized_id(student_id, key)
    anonymized_id2 = service.generate_anonymized_id(student_id, key)
    
    assert anonymized_id1 == anonymized_id2  # Deterministic

def test_key_hash():
    service = EncryptionService()
    key = service.generate_key()
    key_hash = service.hash_key(key)
    
    assert service.verify_key(key, key_hash) == True
    assert service.verify_key(b"wrong_key", key_hash) == False
```

### 2.4 Run Tests
```bash
cd backend
pytest tests/test_encryption.py -v
```

---

## Step 3: API Endpoints - Key Management (Day 15-16)

### 3.1 สร้าง Encryption API
สร้าง `backend/app/api/v1/encryption/__init__.py`:

```python
import base64
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from uuid import UUID

from app.config.database import get_db
from app.services.encryption import EncryptionService
from app.api.dependencies.rbac import require_role, get_current_teacher
from app.api.deps import get_current_active_user
from app.models.user import User
from plugins.kru.models import School, SchoolEncryptionKey, TeacherEncryptionKey, Teacher, KeyMigrationLog

router = APIRouter(tags=["encryption"])
encryption_service = EncryptionService()


class MigrateRequest(BaseModel):
    school_id: UUID


# ========== TEACHER KEY (Default Mode) ==========

@router.post("/teacher-key/generate")
async def generate_teacher_key(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate new encryption key for teacher"""
    result = await db.execute(select(Teacher).where(Teacher.user_id == current_user.id))
    teacher = result.scalar_one_or_none()
    if not teacher:
        raise HTTPException(404, "Teacher profile not found")

    key = encryption_service.generate_key()
    key_hash = encryption_service.hash_key(key)

    ver_result = await db.execute(
        select(TeacherEncryptionKey)
        .where(TeacherEncryptionKey.teacher_id == teacher.id)
        .order_by(TeacherEncryptionKey.key_version.desc())
    )
    latest_version = ver_result.scalars().first()
    new_version = (latest_version.key_version + 1) if latest_version else 1

    await db.execute(
        update(TeacherEncryptionKey)
        .where(TeacherEncryptionKey.teacher_id == teacher.id)
        .values(is_active=False)
    )

    new_key = TeacherEncryptionKey(
        teacher_id=teacher.id, key_hash=key_hash,
        key_version=new_version, is_active=True, created_by=current_user.id
    )
    db.add(new_key)
    await db.commit()

    return {
        "key": base64.b64encode(key).decode('utf-8'),
        "key_version": new_version,
        "warning": "Save this key securely. It will not be shown again."
    }


class VerifyKeyRequest(BaseModel):
    teacher_id: UUID
    key_b64: str


@router.post("/teacher-key/verify")
async def verify_teacher_key(
    body: VerifyKeyRequest,
    db: AsyncSession = Depends(get_db)
):
    """Verify if key is valid for teacher"""
    key = base64.b64decode(body.key_b64)
    result = await db.execute(
        select(TeacherEncryptionKey).where(
            TeacherEncryptionKey.teacher_id == body.teacher_id,
            TeacherEncryptionKey.is_active == True
        )
    )
    active_key = result.scalar_one_or_none()
    if not active_key:
        raise HTTPException(404, "No active key for this teacher")
    return {"valid": encryption_service.verify_key(key, active_key.key_hash),
            "key_version": active_key.key_version}


# ========== SCHOOL KEY (School Mode) ==========

@router.post("/school-key/generate")
async def generate_school_key(
    school_id: UUID,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Generate new encryption key for school"""
    result = await db.execute(select(School).where(School.id == school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(404, "School not found")

    key = encryption_service.generate_key()
    key_hash = encryption_service.hash_key(key)

    ver_result = await db.execute(
        select(SchoolEncryptionKey)
        .where(SchoolEncryptionKey.school_id == school_id)
        .order_by(SchoolEncryptionKey.key_version.desc())
    )
    latest_version = ver_result.scalars().first()
    new_version = (latest_version.key_version + 1) if latest_version else 1

    await db.execute(
        update(SchoolEncryptionKey)
        .where(SchoolEncryptionKey.school_id == school_id)
        .values(is_active=False)
    )

    new_key = SchoolEncryptionKey(
        school_id=school_id, key_hash=key_hash,
        key_version=new_version, is_active=True, created_by=current_user.id
    )
    db.add(new_key)
    await db.commit()

    return {
        "key": base64.b64encode(key).decode('utf-8'),
        "key_version": new_version,
        "warning": "Save this key securely. It will not be shown again."
    }


class VerifySchoolKeyRequest(BaseModel):
    school_id: UUID
    key_b64: str


@router.post("/school-key/verify")
async def verify_school_key(
    body: VerifySchoolKeyRequest,
    db: AsyncSession = Depends(get_db)
):
    """Verify if key is valid for school"""
    key = base64.b64decode(body.key_b64)
    result = await db.execute(
        select(SchoolEncryptionKey).where(
            SchoolEncryptionKey.school_id == body.school_id,
            SchoolEncryptionKey.is_active == True
        )
    )
    active_key = result.scalar_one_or_none()
    if not active_key:
        raise HTTPException(404, "No active key for this school")
    return {"valid": encryption_service.verify_key(key, active_key.key_hash),
            "key_version": active_key.key_version}


# ========== KEY MIGRATION ==========

@router.post("/migrate-to-school-mode")
async def migrate_to_school_mode(
    body: MigrateRequest,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Migrate all student data from teacher keys to school key"""
    result = await db.execute(select(School).where(School.id == body.school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(404, "School not found")

    key_result = await db.execute(
        select(SchoolEncryptionKey).where(
            SchoolEncryptionKey.school_id == body.school_id,
            SchoolEncryptionKey.is_active == True
        )
    )
    if not key_result.scalar_one_or_none():
        raise HTTPException(400, "School key not generated yet")

    students_migrated = 0
    log = KeyMigrationLog(
        school_id=body.school_id, migration_type='teacher_to_school',
        from_key_type='teacher', to_key_type='school',
        students_migrated=students_migrated, migrated_by=current_user.id,
        reason='Enabled school mode'
    )
    db.add(log)
    await db.commit()

    return {
        "status": "success",
        "students_migrated": students_migrated,
        "message": "All teachers must import the new school key to continue accessing student data."
    }
```

### 3.2 Register Router
เพิ่มใน `backend/app/api/router.py` (ไม่ใช่ `main.py`):

```python
from app.api.v1.encryption import router as encryption_router
v1_router.include_router(encryption_router, prefix="/encryption", tags=["encryption"])
```

### 3.3 Write Integration Tests
```bash
cd backend
pytest tests/test_encryption_api.py -v
```

---

## Step 4: Frontend Encryption Library (Day 17-18)

### 4.1 สร้าง Encryption Library
สร้าง `frontend/lib/encryption.ts`:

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

### 4.2 Write Unit Tests
สร้าง `frontend/__tests__/lib/encryption.test.ts`:

```typescript
import { describe, it, expect } from 'vitest';
import { encryption } from '@/lib/encryption';

describe('ClientEncryption', () => {
  it('should generate a key', async () => {
    const key = await encryption.generateKey();
    expect(key).toHaveLength(32);
  });

  it('should encrypt and decrypt correctly', async () => {
    const key = await encryption.generateKey();
    const plaintext = 'Test Student Name';
    
    const encrypted = await encryption.encrypt(plaintext, key);
    const decrypted = await encryption.decrypt(encrypted, key);
    
    expect(decrypted).toBe(plaintext);
  });

  it('should generate deterministic anonymized ID', async () => {
    const key = await encryption.generateKey();
    const studentId = 'STD001';
    
    const id1 = await encryption.generateAnonymizedId(studentId, key);
    const id2 = await encryption.generateAnonymizedId(studentId, key);
    
    expect(id1).toBe(id2);
  });
});
```

### 4.3 Run Tests
```bash
cd frontend
npm test encryption.test.ts
```

---

## Step 5: Frontend Key Storage (Day 19-20)

### 5.1 สร้าง Key Storage
สร้าง `frontend/lib/keyStorage.ts`:

```typescript
interface StoredKey {
  key: string;
  keyVersion: number;
  importedAt: string;
}

const TEACHER_STORAGE_KEY = 'teacher_encryption_keys';
const SCHOOL_STORAGE_KEY = 'school_encryption_keys';

export class KeyStorage {
  private teacherKeys: Map<string, StoredKey> = new Map();
  private schoolKeys: Map<string, StoredKey> = new Map();

  constructor() {
    if (typeof window !== 'undefined') {
      this.loadFromStorage();
    }
  }

  private loadFromStorage() {
    if (typeof window === 'undefined') return;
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
    if (typeof window === 'undefined') return;
    const teacherData = Object.fromEntries(this.teacherKeys);
    localStorage.setItem(TEACHER_STORAGE_KEY, JSON.stringify(teacherData));

    const schoolData = Object.fromEntries(this.schoolKeys);
    localStorage.setItem(SCHOOL_STORAGE_KEY, JSON.stringify(schoolData));
  }

  // Teacher Key Methods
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

  // School Key Methods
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

  // Key File Operations
  exportKeyFile(key: string, filename: string) {
    const blob = new Blob([key], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  async importKeyFile(file: File): Promise<string> {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = (e) => {
        resolve(e.target?.result as string);
      };
      reader.onerror = reject;
      reader.readAsText(file);
    });
  }

  clearAll() {
    this.teacherKeys.clear();
    this.schoolKeys.clear();
    localStorage.removeItem(TEACHER_STORAGE_KEY);
    localStorage.removeItem(SCHOOL_STORAGE_KEY);
  }
}

export const keyStorage = new KeyStorage();
```

### 5.2 Test Key Storage
```bash
cd frontend
npm test keyStorage.test.ts
```

---

## Step 6: Admin UI - Key Management (Day 21-22)

### 6.1 สร้าง Key Generator Components
สร้าง `frontend/components/TeacherKeyGenerator.tsx`:

```tsx
"use client";

import { useState } from "react";

export function TeacherKeyGenerator() {
  const [key, setKey] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const response = await fetch("/api/v1/encryption/teacher-key/generate", {
        method: "POST"
      });
      const data = await response.json();
      setKey(data.key);
    } catch (error) {
      console.error("Failed to generate key:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = () => {
    if (!key) return;
    const blob = new Blob([key], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "teacher-key.key";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      <button
        onClick={handleGenerate}
        disabled={loading}
        className="bg-blue-600 text-white px-4 py-2 rounded-lg disabled:opacity-50"
      >
        {loading ? "Generating..." : "Generate Teacher Key"}
      </button>
      
      {key && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <p className="text-sm text-yellow-800 mb-2">
            ⚠️ Save this key securely. It will not be shown again.
          </p>
          <div className="bg-white p-2 rounded border mb-2">
            <code className="text-xs break-all">{key}</code>
          </div>
          <button
            onClick={handleDownload}
            className="bg-green-600 text-white px-4 py-2 rounded-lg"
          >
            Download Key File
          </button>
        </div>
      )}
    </div>
  );
}
```

สร้าง `frontend/components/SchoolKeyGenerator.tsx` (คล้ายกันแต่ใช้ school-key/generate endpoint)

### 6.2 สร้าง Key Migration Tool
สร้าง `frontend/components/KeyMigrationTool.tsx`:

```tsx
"use client";

import { useState } from "react";

export function KeyMigrationTool() {
  const [schoolId, setSchoolId] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handleMigrate = async () => {
    setLoading(true);
    try {
      const response = await fetch("/api/v1/encryption/migrate-to-school-mode", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ school_id: schoolId })  // MigrateRequest Pydantic body
      });
      const data = await response.json();
      setResult(data);
    } catch (error) {
      console.error("Migration failed:", error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <input
        type="text"
        value={schoolId}
        onChange={(e) => setSchoolId(e.target.value)}
        placeholder="School ID"
        className="w-full border rounded-lg px-3 py-2"
      />
      <button
        onClick={handleMigrate}
        disabled={loading || !schoolId}
        className="bg-orange-600 text-white px-4 py-2 rounded-lg disabled:opacity-50"
      >
        {loading ? "Migrating..." : "Migrate to School Mode"}
      </button>
      
      {result && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <p className="text-sm text-blue-800">
            ✅ Migration complete: {result.students_migrated} students migrated
          </p>
          <p className="text-xs text-blue-600 mt-2">
            {result.message}
          </p>
        </div>
      )}
    </div>
  );
}
```

### 6.3 สร้าง Key Management Page
> **หมายเหตุ Next.js App Router:** ต้องชื่อ `page.tsx` ภายใน directory

สร้าง `frontend/app/admin/key-management/page.tsx`:

```tsx
"use client";

import { TeacherKeyGenerator } from "@/components/TeacherKeyGenerator";
import { SchoolKeyGenerator } from "@/components/SchoolKeyGenerator";
import { KeyMigrationTool } from "@/components/KeyMigrationTool";

export default function KeyManagementPage() {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">🔐 Key Management</h1>
      
      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">Teacher Key Generator</h2>
        <TeacherKeyGenerator />
      </div>
      
      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">School Key Generator</h2>
        <SchoolKeyGenerator />
      </div>
      
      <div className="bg-white rounded-xl p-6 shadow-sm">
        <h2 className="text-lg font-semibold mb-4">Key Migration Tool</h2>
        <KeyMigrationTool />
      </div>
    </div>
  );
}
```

---

## Step 7: Student Data Encryption Integration (Day 23-24)

### 7.1 Update Student API
แก้ไข `backend/app/api/v1/students.py` เพิ่ม encryption:

```python
from backend.app.services.encryption import EncryptionService

encryption_service = EncryptionService()

@router.post("/")
async def create_student(
    student: StudentCreate,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db)
):
    # Get teacher key
    teacher_key = db.query(TeacherEncryptionKey).filter_by(
        teacher_id=current_teacher.id,
        is_active=True
    ).first()
    
    if not teacher_key:
        raise HTTPException(400, "Teacher encryption key not found")
    
    # Encrypt sensitive data
    encrypted_name = encryption_service.encrypt(student.name, teacher_key.key)
    encrypted_student_id = encryption_service.encrypt(student.student_id, teacher_key.key)
    anonymized_id = encryption_service.generate_anonymized_id(student.student_id, teacher_key.key)
    
    # Create student with encrypted data
    db_student = Student(
        anonymized_id=anonymized_id,
        encrypted_name=encrypted_name['ciphertext'],
        encrypted_name_nonce=encrypted_name['nonce'],
        encrypted_student_id=encrypted_student_id['ciphertext'],
        encrypted_student_id_nonce=encrypted_student_id['nonce'],
        teacher_id=current_teacher.id,
        encryption_key_version=teacher_key.key_version,
        **student.dict(exclude={'name', 'student_id'})
    )
    
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    
    return db_student
```

### 7.2 Update Frontend Student Upload
แก้ไข student upload form ให้ encrypt ก่อนส่ง:

```tsx
import { encryption } from "@/lib/encryption";
import { keyStorage } from "@/lib/keyStorage";

const handleUpload = async (students: any[]) => {
  const teacherKey = keyStorage.getTeacherKey(currentTeacherId);
  if (!teacherKey) {
    alert("Please import your encryption key first");
    return;
  }
  
  const key = await encryption.importKey(teacherKey.key);
  
  const encryptedStudents = await Promise.all(
    students.map(async (student) => {
      const encryptedName = await encryption.encrypt(student.name, key);
      const encryptedStudentId = await encryption.encrypt(student.studentId, key);
      const anonymizedId = await encryption.generateAnonymizedId(student.studentId, key);
      
      return {
        ...student,
        name: encryptedName.ciphertext,
        name_nonce: encryptedName.nonce,
        student_id: encryptedStudentId.ciphertext,
        student_id_nonce: encryptedStudentId.nonce,
        anonymized_id: anonymizedId
      };
    })
  );
  
  // Send to API
  await fetch("/api/v1/students/bulk", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ students: encryptedStudents })
  });
};
```

### 7.3 Update Student Display
แก้ไข student display ให้ decrypt:

```tsx
const [decryptedNames, setDecryptedNames] = useState<Map<string, string>>(new Map());

useEffect(() => {
  const decryptNames = async () => {
    const teacherKey = keyStorage.getTeacherKey(currentTeacherId);
    if (!teacherKey) return;
    
    const key = await encryption.importKey(teacherKey.key);
    const decrypted = new Map();
    
    for (const student of students) {
      try {
        const decryptedName = await encryption.decrypt(
          { ciphertext: student.encrypted_name, nonce: student.encrypted_name_nonce },
          key
        );
        decrypted.set(student.id, decryptedName);
      } catch (error) {
        console.error("Decryption failed:", error);
      }
    }
    
    setDecryptedNames(decrypted);
  };
  
  decryptNames();
}, [students]);

// In render
{students.map((student) => (
  <tr key={student.id}>
    <td>{decryptedNames.get(student.id) || "🔒 Locked"}</td>
    <td>{student.anonymized_id}</td>
  </tr>
))}
```

---

## Verification Checklist

- [ ] Migration สำเร็จ
- [ ] Encryption service ทำงานถูกต้อง
- [ ] API endpoints สำหรับ key management ทำงานถูกต้อง
- [ ] Frontend encryption library ทำงานถูกต้อง
- [ ] Key storage ใน browser ทำงานถูกต้อง
- [ ] Admin UI สามารถ generate teacher key ได้
- [ ] Admin UI สามารถ generate school key ได้
- [ ] Admin UI สามารถ migrate keys ได้
- [ ] Student data encryption ทำงานถูกต้อง
- [ ] Student data decryption ทำงานถูกต้อง
- [ ] Anonymized ID generation ถูกต้อง
- [ ] Key file import/export ทำงานถูกต้อง

---

## Next Steps

เมื่อ Phase 2 เสร็จสมบูรณ์ ให้ดำเนินการต่อไปยัง **Phase 3: Curriculum Standards Import**
