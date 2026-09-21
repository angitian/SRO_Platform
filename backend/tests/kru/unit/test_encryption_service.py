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


class TestVersionedCiphertext:
    """Phase 4.6 versioned format + both-order tolerance (v1:{ct}:{nonce}).

    Production currently has NO v1: rows (verified against the 2026-09-20
    backup — students use legacy {ct,nonce} JSON), so this is a prevention
    guard: the NEXT v1: value written must be readable by every decoder no
    matter which historical convention produced it.
    """

    def test_encrypt_versioned_roundtrip(self):
        service = EncryptionService()
        key = service.generate_key()
        plaintext = "นักเรียน ป.4"
        enc = service.encrypt_versioned(plaintext, key)
        assert enc.startswith("v1:")
        assert service.decrypt_versioned(enc, key) == plaintext

    def test_decrypt_versioned_canonical_order(self):
        service = EncryptionService()
        key = b"k" * 32
        result = service.encrypt("สวัสดี", key)
        versioned = f"v1:{result['ciphertext']}:{result['nonce']}"  # ct:nonce
        assert service.decrypt_versioned(versioned, key) == "สวัสดี"

    def test_decrypt_versioned_swapped_order(self):
        """Legacy writers emitted v1:{nonce}:{ciphertext} — must still read."""
        service = EncryptionService()
        key = b"k" * 32
        result = service.encrypt("สวัสดี", key)
        versioned = f"v1:{result['nonce']}:{result['ciphertext']}"  # nonce:ct
        assert service.decrypt_versioned(versioned, key) == "สวัสดี"

    def test_decrypt_versioned_legacy_json_still_works(self):
        service = EncryptionService()
        key = b"k" * 32
        result = service.encrypt("ชื่อเดิม", key)
        legacy_json = f'{{"ct": "{result["ciphertext"]}", "nonce": "{result["nonce"]}"}}'
        assert service.decrypt_versioned(legacy_json, key) == "ชื่อเดิม"

    def test_decrypt_versioned_client_json_still_works(self):
        service = EncryptionService()
        key = b"k" * 32
        result = service.encrypt("ชื่อใหม่", key)
        client_json = (
            f'{{"ciphertext": "{result["ciphertext"]}", "nonce": "{result["nonce"]}"}}'
        )
        assert service.decrypt_versioned(client_json, key) == "ชื่อใหม่"


class TestDecryptStudentNameBothOrders:
    """score_extractor.decrypt_student_name must read both v1: field orders.

    The score-upload path decrypts encrypted student names; the next value
    written as v1: (by either convention) must never silently degrade to an
    empty name on upload.
    """

    def _b64(self, data: bytes) -> str:
        import base64

        return base64.b64encode(data).decode("utf-8")

    def test_canonical_order(self):
        from app.services.score_extractor import decrypt_student_name

        service = EncryptionService()
        key = service.generate_key()
        result = service.encrypt("นักเรียน ก", key)
        versioned = f"v1:{result['ciphertext']}:{result['nonce']}"
        assert decrypt_student_name(versioned, self._b64(key)) == "นักเรียน ก"

    def test_swapped_order(self):
        from app.services.score_extractor import decrypt_student_name

        service = EncryptionService()
        key = service.generate_key()
        result = service.encrypt("นักเรียน ข", key)
        versioned = f"v1:{result['nonce']}:{result['ciphertext']}"
        assert decrypt_student_name(versioned, self._b64(key)) == "นักเรียน ข"

    def test_legacy_json_order(self):
        from app.services.score_extractor import decrypt_student_name

        service = EncryptionService()
        key = service.generate_key()
        result = service.encrypt("นักเรียน ค", key)
        legacy = f'{{"ct": "{result["ciphertext"]}", "nonce": "{result["nonce"]}"}}'
        assert decrypt_student_name(legacy, self._b64(key)) == "นักเรียน ค"

    def test_wrong_key_returns_empty(self):
        from app.services.score_extractor import decrypt_student_name

        service = EncryptionService()
        key = service.generate_key()
        result = service.encrypt("นักเรียน ง", key)
        versioned = f"v1:{result['ciphertext']}:{result['nonce']}"
        assert decrypt_student_name(versioned, self._b64(b"x" * 32)) == ""
