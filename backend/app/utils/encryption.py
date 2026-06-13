"""
Encryption utility for SRO App V2

Provides encryption/decryption for sensitive data like API keys
using Fernet symmetric encryption.
"""

from cryptography.fernet import Fernet
import os
import base64
from typing import Optional


class EncryptionManager:
    """Manages encryption and decryption of sensitive data"""
    
    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize encryption manager
        
        Args:
            encryption_key: 32-byte base64-encoded encryption key.
                          If None, reads from ENCRYPTION_KEY env variable.
                          If not set, generates a new key (not recommended for production).
        """
        if encryption_key:
            self.key = encryption_key.encode() if isinstance(encryption_key, str) else encryption_key
        else:
            env_key = os.getenv('ENCRYPTION_KEY')
            if env_key:
                self.key = env_key.encode()
            else:
                # Generate a new key (for development only)
                self.key = Fernet.generate_key()
                print("WARNING: Generated new encryption key. Set ENCRYPTION_KEY in production!")
        
        try:
            self.cipher = Fernet(self.key)
        except Exception as e:
            raise ValueError(f"Invalid encryption key: {e}")
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext string
        
        Args:
            plaintext: String to encrypt
            
        Returns:
            Base64-encoded encrypted string
        """
        if not plaintext:
            return ""
        
        encrypted_bytes = self.cipher.encrypt(plaintext.encode())
        return encrypted_bytes.decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """
        Decrypt encrypted string
        
        Args:
            ciphertext: Base64-encoded encrypted string
            
        Returns:
            Decrypted plaintext string
            
        Raises:
            ValueError: If decryption fails
        """
        if not ciphertext:
            return ""
        
        try:
            decrypted_bytes = self.cipher.decrypt(ciphertext.encode())
            return decrypted_bytes.decode()
        except Exception as e:
            raise ValueError(f"Decryption failed: {e}")
    
    def is_encrypted(self, value: str) -> bool:
        """
        Check if a value appears to be encrypted
        
        Args:
            value: String to check
            
        Returns:
            True if value appears to be encrypted (base64-encoded)
        """
        if not value:
            return False
        
        try:
            # Try to decode as base64
            decoded = base64.b64decode(value)
            # Check if it's valid encrypted data
            self.cipher.decrypt(decoded)
            return True
        except:
            return False


# Global encryption manager instance
_encryption_manager: Optional[EncryptionManager] = None


def get_encryption_manager() -> EncryptionManager:
    """
    Get or create the global encryption manager instance
    
    Returns:
        EncryptionManager instance
    """
    global _encryption_manager
    if _encryption_manager is None:
        _encryption_manager = EncryptionManager()
    return _encryption_manager


def encrypt_api_key(api_key: str) -> str:
    """
    Encrypt an API key using the global encryption manager
    
    Args:
        api_key: API key to encrypt
        
    Returns:
        Encrypted API key
    """
    return get_encryption_manager().encrypt(api_key)


def decrypt_api_key(encrypted_key: str) -> str:
    """
    Decrypt an API key using the global encryption manager
    
    Args:
        encrypted_key: Encrypted API key
        
    Returns:
        Decrypted API key
    """
    return get_encryption_manager().decrypt(encrypted_key)


def generate_encryption_key() -> str:
    """
    Generate a new Fernet encryption key
    
    Returns:
        Base64-encoded encryption key
    """
    return Fernet.generate_key().decode()
