"""
Encryption Service for Student Data Anonymization

Uses AES-256-GCM for encrypting student data.
Separate from app/utils/encryption.py which is for API keys.
"""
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
    
    def encrypt(self, plaintext: str, key: bytes, aad: bytes = None) -> dict:
        """Encrypt plaintext using AES-256-GCM.

        Phase 4.2: Optional AAD (Additional Authenticated Data) binds the
        ciphertext to a context (e.g. `key_version || student_id`) so the
        same ciphertext cannot be replayed in a different context.
        """
        nonce = os.urandom(self.nonce_length)
        aesgcm = AESGCM(key)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode('utf-8'), aad)

        return {
            'ciphertext': base64.b64encode(ciphertext).decode('utf-8'),
            'nonce': base64.b64encode(nonce).decode('utf-8')
        }

    def decrypt(self, ciphertext: str, nonce: str, key: bytes, aad: bytes = None) -> str:
        """Decrypt ciphertext using AES-256-GCM.

        Phase 4.2: AAD must match the value used during encryption, otherwise
        decryption fails with an `InvalidTag` exception.
        """
        aesgcm = AESGCM(key)
        decrypted = aesgcm.decrypt(
            base64.b64decode(nonce),
            base64.b64decode(ciphertext),
            aad
        )
        return decrypted.decode('utf-8')

    @staticmethod
    def build_aad(key_version: int, student_id: str) -> bytes:
        """Build the standard AAD payload: `key_version || student_id`.

        This binds each encrypted student field to its key version and student
        identity, preventing ciphertext swapping across students or versions.
        """
        return f"{key_version}|{student_id}".encode("utf-8")

    # ── Phase 4.6: Versioned ciphertext format ──────────────────────────────
    #
    # Standard format: `v1:{ciphertext_b64}:{nonce_b64}`
    # The version prefix enables future format migrations without breaking
    # existing stored data. The legacy JSON format `{ct, nonce}` is still
    # accepted by `decrypt_versioned` for backward compatibility.

    CIPHERTEXT_VERSION = "v1"

    def encrypt_versioned(self, plaintext: str, key: bytes, aad: bytes = None) -> str:
        """Encrypt and return a versioned string: `v1:{ct_b64}:{nonce_b64}`."""
        result = self.encrypt(plaintext, key, aad)
        return f"{self.CIPHERTEXT_VERSION}:{result['ciphertext']}:{result['nonce']}"

    def decrypt_versioned(self, versioned_str: str, key: bytes, aad: bytes = None) -> str:
        """Decrypt a versioned string or legacy JSON format.

        Accepts:
        - `v1:{ct_b64}:{nonce_b64}` (new standard format)
        - `{"ct": "...", "nonce": "..."}` (legacy JSON format)
        - `{"ciphertext": "...", "nonce": "..."}` (ClientEncryption format)

        Format-tolerance note: an earlier frontend/backend convention wrote
        `v1:{nonce_b64}:{ct_b64}` (swapped). GCM authentication uniquely
        identifies the correct order, so both are attempted — canonical first,
        swapped as fallback. New writers MUST use the canonical order.
        """
        if versioned_str.startswith(f"{self.CIPHERTEXT_VERSION}:"):
            parts = versioned_str.split(":", 2)
            if len(parts) != 3:
                raise ValueError("Invalid versioned ciphertext format")
            try:
                return self.decrypt(parts[1], parts[2], key, aad)
            except Exception:
                # Swapped-order legacy writer: v1:{nonce}:{ciphertext}
                return self.decrypt(parts[2], parts[1], key, aad)

        # Legacy JSON format
        import json
        payload = json.loads(versioned_str)
        ct = payload.get("ct") or payload.get("ciphertext")
        nonce = payload.get("nonce") or payload.get("iv")
        if not ct or not nonce:
            raise ValueError("Invalid encrypted payload format")
        return self.decrypt(ct, nonce, key, aad)
    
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
