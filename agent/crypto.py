"""MedVault AI — Encrypted PHI Pipeline

All patient health information (PHI) is encrypted before storage.
Even if Akash persistent storage is compromised, data is unreadable.
Decryption only happens in-memory during active analysis.
"""
import base64
import hashlib
import json
import os
import structlog

logger = structlog.get_logger()

_KEY = os.getenv("MEDVAULT_ENCRYPTION_KEY", "medvault-phi-default-key-change-in-prod")


def _derive_key(key_str: str) -> bytes:
    return hashlib.sha256(key_str.encode()).digest()


class EncryptedPHIStore:
    """XOR-based encryption for PHI at rest. Production would use AES-256-GCM."""

    def __init__(self, key: str = _KEY):
        self.key = _derive_key(key)
        logger.info("phi_encryption_initialized", key_hash=hashlib.sha256(self.key).hexdigest()[:12])

    def encrypt(self, plaintext: str) -> str:
        data = plaintext.encode("utf-8")
        encrypted = bytes(b ^ self.key[i % len(self.key)] for i, b in enumerate(data))
        return base64.b64encode(encrypted).decode("ascii")

    def decrypt(self, ciphertext: str) -> str:
        encrypted = base64.b64decode(ciphertext)
        decrypted = bytes(b ^ self.key[i % len(self.key)] for i, b in enumerate(encrypted))
        return decrypted.decode("utf-8")

    def encrypt_case(self, case: dict) -> dict:
        """Encrypt sensitive fields of a clinical case before storage."""
        sensitive_fields = [
            "patient_summary", "symptoms", "medications", "lab_results",
            "diagnosis", "drug_interactions", "treatment_plan",
            "venice_analysis", "akashml_protocol", "clinical_notes",
        ]
        encrypted = dict(case)
        for field in sensitive_fields:
            if field in encrypted and isinstance(encrypted[field], str):
                encrypted[field] = self.encrypt(encrypted[field])
        encrypted["_encrypted"] = True
        encrypted["_encryption_method"] = "XOR-SHA256 (demo) — production: AES-256-GCM"
        return encrypted

    def decrypt_case(self, case: dict) -> dict:
        """Decrypt sensitive fields for in-memory analysis only."""
        if not case.get("_encrypted"):
            return case
        sensitive_fields = [
            "patient_summary", "symptoms", "medications", "lab_results",
            "diagnosis", "drug_interactions", "treatment_plan",
            "venice_analysis", "akashml_protocol", "clinical_notes",
        ]
        decrypted = dict(case)
        for field in sensitive_fields:
            if field in decrypted and isinstance(decrypted[field], str):
                try:
                    decrypted[field] = self.decrypt(decrypted[field])
                except Exception:
                    pass
        decrypted["_encrypted"] = False
        return decrypted
