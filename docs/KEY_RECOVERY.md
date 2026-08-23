# Encryption Key Recovery Guide

**SRO Platform V2** — Last updated: 2026-08-11

## 1. Overview

SRO Platform V2 uses a **zero-knowledge encryption model**:

- Student names and IDs are encrypted client-side (browser) using AES-256-GCM.
- Encryption keys are stored in the browser's `localStorage` under
  `kru_versioned_keyrings` — they are **never** sent to the server.
- The server stores only ciphertext and cannot decrypt student data.

This means **key recovery is the user's responsibility**. If keys are lost,
encrypted student data becomes permanently unreadable.

## 2. Key Storage Architecture

```
Browser localStorage:
  kru_versioned_keyrings = {
    "<teacher_id>": {
      "keys": {
        1: { key: "<base64>", importedAt: "<iso>" },
        2: { key: "<base64>", importedAt: "<iso>" }
      },
      "latest_version": 2
    }
  }
```

- Each teacher can have multiple key versions (for rotation).
- The `latest_version` is used for new encryptions.
- Older versions are retained for decrypting legacy records.

## 3. Preventive Measures

### 3.1 Key Export (Recommended)

Users should export their keyring regularly:

1. Go to **Admin → Encryption Key Management**.
2. Click **Export Keyring** — this downloads a password-protected file
   (PBKDF2 + AES-256-GCM).
3. Store the exported file in a secure location (e.g., password manager,
   encrypted USB drive).

### 3.2 School-Mode Key Management

In school mode, the school admin can generate a shared school key:

1. Admin generates school key via **Admin → Encryption Key Management**.
2. Key is distributed to teachers via secure channel (out-of-band).
3. Teachers import the school key to decrypt school-wide student data.

## 4. Recovery Scenarios

### Scenario A: Browser storage cleared, key export available

1. Go to **Admin → Encryption Key Management**.
2. Click **Import Keyring** and upload the password-protected export file.
3. Enter the password used during export.
4. The keyring is restored to `localStorage`.
5. Student data can now be decrypted.

### Scenario B: Browser storage cleared, no key export

**This is a critical data loss scenario.** Without the encryption key:

- Student names and IDs **cannot be recovered**.
- The anonymized IDs and performance scores remain accessible.
- The teacher must re-import the student roster with new encryption.

**Recovery steps:**

1. Acknowledge that encrypted names/IDs are permanently lost.
2. Re-upload the student roster (CSV/Excel) to create new encrypted records.
3. Use the lookup matrix to map old anonymized IDs to new records where
   possible (manual matching by classroom/grade).
4. Run the key re-encryption pipeline (`lib/reencryption.ts`) if migrating
   to a new key version.

### Scenario C: Key rotation (planned)

Use the client-side re-encryption pipeline (Phase 2.6):

1. Generate a new AES-256 key.
2. Import the new key into the keyring (new version number).
3. Call `keyring.migrateDataToNewVersion(teacherId, oldKey, newKey, oldVersion, newVersion)`.
4. The pipeline decrypts each student record with the old key, re-encrypts
  with the new key, and updates the backend.
5. Verify all records migrated successfully before removing the old key.

### Scenario D: School key lost

1. School admin generates a new school key.
2. All teachers import the new school key.
3. Student data encrypted with the old school key is lost (same as Scenario B).
4. Re-upload student rosters with the new school key.

## 5. Best Practices

| Practice | Why |
|---|---|
| Export keyring after each key import/generation | Ensures backup exists before any data is encrypted |
| Use a strong password for key export | PBKDF2 (100k iterations) protects the export file |
| Store exports in 2 locations | Redundancy against single-point failure |
| Document key version history | Helps track which version was used for which academic year |
| Test key import on a different browser | Validates the export is usable |
| Never share keys via email/chat | Use out-of-band secure channels |

## 6. Technical Reference

- Key format: Base64-encoded 32-byte (256-bit) AES key
- Encryption: AES-256-GCM with 12-byte nonce
- Key derivation (export): PBKDF2-SHA256, 100,000 iterations
- Keyring storage: `localStorage["kru_versioned_keyrings"]`
- Re-encryption pipeline: `frontend/lib/reencryption.ts`
- Keyring management: `frontend/lib/keyring.ts`
- Backend encryption service: `backend/app/services/encryption.py`
