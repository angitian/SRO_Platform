"""Unit tests for the student encryption / anonymization service."""

import pytest

from app.services.encryption import EncryptionService


class TestEncryptionService:
    def test_encrypt_decrypt_roundtrip(self):
        service = EncryptionService()
        key = service.generate_key()
        plaintext = "นักเรียน ก"
        encrypted = service.encrypt(plaintext, key)

        assert "ciphertext" in encrypted
        assert "nonce" in encrypted

        decrypted = service.decrypt(encrypted["ciphertext"], encrypted["nonce"], key)
        assert decrypted == plaintext

    def test_anonymized_id_deterministic(self):
        service = EncryptionService()
        key = b"a" * 32
        student_id = "STD-001"

        id1 = service.generate_anonymized_id(student_id, key)
        id2 = service.generate_anonymized_id(student_id, key)
        assert id1 == id2

    def test_anonymized_id_different_keys(self):
        service = EncryptionService()
        student_id = "STD-001"

        key1 = b"a" * 32
        key2 = b"b" * 32

        id1 = service.generate_anonymized_id(student_id, key1)
        id2 = service.generate_anonymized_id(student_id, key2)
        assert id1 != id2

    def test_anonymized_id_format(self):
        service = EncryptionService()
        key = b"a" * 32
        student_id = "STD-001"

        anon_id = service.generate_anonymized_id(student_id, key)
        # Base32 length of 10 bytes is 16 characters
        assert len(anon_id) == 16
        assert anon_id.isupper()

    def test_hash_key_verify(self):
        service = EncryptionService()
        key = b"test-key" * 4  # 32 bytes
        key_hash = service.hash_key(key)
        assert service.verify_key(key, key_hash) is True
        assert service.verify_key(b"wrong-key", key_hash) is False
