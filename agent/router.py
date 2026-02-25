"""MedVault AI — Smart Clinical Router

Routes clinical tasks to the RIGHT model based on:
1. Privacy sensitivity — PHI analysis MUST go to Venice (zero retention)
2. Task complexity — structured protocols can go to AkashML (cheaper)
3. Modality — images, audio, embeddings have specific Venice endpoints

WHY NOT OPENAI?
- OpenAI retains data for 30 days minimum
- OpenAI's content policy blocks discussion of certain drug interactions/overdose scenarios
- Venice AI = zero data retention + uncensored medical analysis
- Akash = decentralized compute, no single point of data concentration
"""
import structlog
from agent.clients import get_venice_client, get_akashml_client

logger = structlog.get_logger()


# Task types and their routing rules
ROUTING_TABLE = {
    # PHI-sensitive tasks → Venice (zero retention)
    "symptom_analysis": {
        "provider": "venice",
        "reason": "Patient symptoms are PHI — zero data retention required",
        "model_key": "chat_model",
    },
    "drug_interaction_check": {
        "provider": "venice",
        "reason": "Medication data is PHI — needs uncensored drug analysis",
        "model_key": "chat_model",
    },
    "diagnosis_reasoning": {
        "provider": "venice",
        "reason": "Differential diagnosis contains PHI — zero retention required",
        "model_key": "chat_model",
    },
    "lab_image_analysis": {
        "provider": "venice",
        "reason": "Lab images contain PHI — vision analysis with zero retention",
        "model_key": "vision_model",
    },
    "patient_audio_summary": {
        "provider": "venice",
        "reason": "Patient-facing audio — generated privately, no recording stored upstream",
        "model_key": "audio_model",
    },
    "case_similarity_search": {
        "provider": "venice",
        "reason": "Embeddings for case matching — patient data never stored by provider",
        "model_key": "embedding_model",
    },
    "clinical_summary_card": {
        "provider": "venice",
        "reason": "Visual clinical card — generated privately for chart attachment",
        "model_key": "image_model",
    },
    # Structured output tasks → AkashML (cheaper, no PHI in prompt)
    "treatment_protocol": {
        "provider": "akashml",
        "reason": "Generic treatment protocol from diagnosis — no PHI, just medical knowledge",
        "model_key": "model",
    },
    "dosage_calculation": {
        "provider": "akashml",
        "reason": "Formulary math — no patient-specific data needed",
        "model_key": "model",
    },
    "icd10_coding": {
        "provider": "akashml",
        "reason": "ICD-10 code lookup — public medical coding, no PHI",
        "model_key": "model",
    },
}


class ClinicalRouter:
    """Routes clinical tasks to Venice (private) or AkashML (efficient) based on PHI sensitivity."""

    def __init__(self, config):
        self.config = config
        self.venice = get_venice_client(config)
        self.akashml = get_akashml_client(config)
        self.stats = {
            "venice_calls": 0,
            "akashml_calls": 0,
            "phi_protected": 0,
            "tokens_saved_estimate": 0,
        }

    def route(self, task_type: str) -> dict:
        """Return routing decision: provider, client, model, reason."""
        rule = ROUTING_TABLE.get(task_type)
        if not rule:
            # Default: anything unknown goes to Venice for safety
            rule = {
                "provider": "venice",
                "reason": "Unknown task — routing to Venice for PHI safety",
                "model_key": "chat_model",
            }

        provider = rule["provider"]
        reason = rule["reason"]

        if provider == "venice":
            client = self.venice
            model = getattr(self.config.venice, rule["model_key"])
            self.stats["venice_calls"] += 1
            self.stats["phi_protected"] += 1
        else:
            client = self.akashml
            model = getattr(self.config.akashml, rule["model_key"])
            self.stats["akashml_calls"] += 1
            # AkashML is ~60% cheaper per token for structured output
            self.stats["tokens_saved_estimate"] += 500

        logger.info(
            "clinical_routed",
            task=task_type,
            provider=provider,
            model=model,
            reason=reason,
        )
        return {
            "provider": provider,
            "client": client,
            "model": model,
            "reason": reason,
        }

    def get_stats(self) -> dict:
        return dict(self.stats)
