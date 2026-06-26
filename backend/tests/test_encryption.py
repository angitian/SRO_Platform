"""
Encryption Service Unit Tests
"""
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
