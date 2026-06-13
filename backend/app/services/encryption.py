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
