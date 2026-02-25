"""MedVault AI — Venice Clinical Multimodal Service

Each Venice endpoint serves a specific clinical purpose:
- chat/completions: Private symptom analysis, drug interaction checks, diagnosis reasoning
- vision: Read handwritten lab reports, analyze medical images
- images/generations: Generate clinical summary cards for patient charts
- audio/speech: Create patient-friendly audio explanations
- embeddings: Semantic similarity search across anonymized case history
"""
import base64
import json
import math
import httpx
import structlog

logger = structlog.get_logger()


# ── 1. VENICE CHAT — Private Clinical Analysis (PHI-safe) ──────────────────

def analyze_symptoms(client, model: str, patient_summary: str, symptoms: str, medications: str) -> str:
    """Use Venice chat to analyze symptoms privately.
    WHY VENICE: Patient symptoms + medications = PHI. Venice has zero data retention.
    OpenAI would store this for 30 days.
    """
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a clinical decision support AI. Analyze the patient's symptoms "
                        "in context of their medical history and current medications. Provide:\n"
                        "1. Preliminary assessment\n"
                        "2. Potential diagnoses (ranked by likelihood)\n"
                        "3. Red flags requiring immediate attention\n"
                        "4. Recommended diagnostic tests\n"
                        "Be thorough but concise. This is for physician reference, not patient-facing."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"**Patient Summary:** {patient_summary}\n\n"
                        f"**Current Symptoms:** {symptoms}\n\n"
                        f"**Current Medications:** {medications}\n\n"
                        "Provide clinical analysis."
                    ),
                },
            ],
            max_tokens=1500,
            temperature=0.3,
        )
        result = resp.choices[0].message.content
        logger.info("venice_symptom_analysis_ok", endpoint="chat/completions", chars=len(result))
        return result
    except Exception as e:
        logger.error("venice_symptom_analysis_fail", error=str(e))
        return f"[Analysis unavailable: {str(e)[:100]}]"


def check_drug_interactions(client, model: str, medications: list[str], new_drug: str) -> str:
    """Use Venice chat to check drug interactions privately.
    WHY VENICE: Medication lists are PHI. Also, Venice is uncensored —
    it will discuss dangerous interactions that OpenAI might hedge on.
    """
    try:
        med_list = ", ".join(medications)
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a clinical pharmacology AI. Check for drug-drug interactions. "
                        "Be direct and specific about risks. Include:\n"
                        "1. Known interactions (with severity: MAJOR/MODERATE/MINOR)\n"
                        "2. Mechanism of interaction\n"
                        "3. Clinical significance\n"
                        "4. Alternative medications if contraindicated\n"
                        "Do NOT hedge or add unnecessary disclaimers. The physician needs facts."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"**Current medications:** {med_list}\n\n"
                        f"**Proposed new medication:** {new_drug}\n\n"
                        "Check all interactions."
                    ),
                },
            ],
            max_tokens=1200,
            temperature=0.2,
        )
        result = resp.choices[0].message.content
        logger.info("venice_drug_interaction_ok", endpoint="chat/completions", chars=len(result))
        return result
    except Exception as e:
        logger.error("venice_drug_interaction_fail", error=str(e))
        return f"[Drug interaction check unavailable: {str(e)[:100]}]"


# ── 2. VENICE VISION — Read Lab Reports & Medical Images ────────────────────

def analyze_lab_image(config, image_base64: str, context: str = "") -> str:
    """Use Venice vision to read a lab report image or medical scan.
    WHY VENICE: Lab images contain patient identifiers, values = PHI.
    Vision model processes the image with zero retention.
    """
    try:
        headers = {
            "Authorization": f"Bearer {config.venice.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": config.venice.vision_model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "You are a clinical lab analyst AI. Extract all values from this "
                                "lab report image. For each value, indicate:\n"
                                "- Test name\n- Result value with units\n"
                                "- Reference range\n- Flag if ABNORMAL (H/L/Critical)\n\n"
                                f"Additional context: {context}" if context else
                                "Extract all lab values from this image and flag abnormal results."
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"},
                        },
                    ],
                }
            ],
            "max_tokens": 1500,
        }
        with httpx.Client(timeout=60.0) as http:
            resp = http.post(
                f"{config.venice.base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            result = resp.json()["choices"][0]["message"]["content"]
            logger.info("venice_vision_lab_ok", endpoint="vision", chars=len(result))
            return result
    except Exception as e:
        logger.error("venice_vision_lab_fail", error=str(e))
        return f"[Lab image analysis unavailable: {str(e)[:100]}]"


# ── 3. VENICE IMAGE GEN — Clinical Summary Cards ────────────────────────────

def generate_clinical_card(config, case_id: str, diagnosis: str, severity: str) -> bytes | None:
    """Use Venice image gen to create a visual clinical summary card.
    WHY VENICE: The card shows diagnosis info — generated privately,
    attached to patient chart without exposing data to third parties.
    """
    severity_colors = {
        "CRITICAL": "deep red",
        "HIGH": "orange",
        "MODERATE": "yellow",
        "LOW": "green",
    }
    color = severity_colors.get(severity, "blue")

    prompt = (
        f"A clean, professional medical dashboard card with {color} accent color. "
        f"Clinical severity indicator showing '{severity}' level. "
        f"Modern healthcare UI design, dark background, minimal, "
        f"with medical cross icon. Digital health technology aesthetic. "
        f"No text, no words, abstract medical data visualization."
    )

    try:
        headers = {
            "Authorization": f"Bearer {config.venice.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": config.venice.image_model,
            "prompt": prompt,
            "n": 1,
            "size": "512x512",
            "response_format": "b64_json",
        }
        with httpx.Client(timeout=45.0) as http:
            resp = http.post(
                f"{config.venice.base_url}/images/generations",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            data = resp.json()
            b64_img = data["data"][0].get("b64_json")
            if b64_img:
                img_bytes = base64.b64decode(b64_img)
            else:
                url = data["data"][0].get("url", "")
                if url:
                    img_resp = http.get(url)
                    img_bytes = img_resp.content
                else:
                    return None
            logger.info("venice_clinical_card_ok", case=case_id, endpoint="images/generations")
            return img_bytes
    except Exception as e:
        logger.error("venice_clinical_card_fail", case=case_id, error=str(e))
        return None


# ── 4. VENICE AUDIO/TTS — Patient-Friendly Audio Explanations ───────────────

def generate_patient_audio(config, case_id: str, explanation: str) -> bytes | None:
    """Use Venice TTS to create patient-friendly audio explanation.
    WHY VENICE: The audio contains diagnosis and treatment info = PHI.
    Venice generates it with zero retention — no voice recording stored upstream.
    Useful for: elderly patients, visually impaired, low-literacy populations.
    """
    try:
        headers = {
            "Authorization": f"Bearer {config.venice.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": config.venice.audio_model,
            "input": explanation[:4096],
            "voice": "af_sky",
        }
        with httpx.Client(timeout=30.0) as http:
            resp = http.post(
                f"{config.venice.base_url}/audio/speech",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            logger.info("venice_patient_audio_ok", case=case_id, endpoint="audio/speech")
            return resp.content
    except Exception as e:
        logger.error("venice_patient_audio_fail", case=case_id, error=str(e))
        return None


# ── 5. VENICE EMBEDDINGS — Case Similarity Search ───────────────────────────

def embed_case(config, text: str) -> list[float] | None:
    """Use Venice embeddings to index a clinical case for similarity search.
    WHY VENICE: Case text contains diagnosis + treatment = PHI.
    Embeddings allow finding similar historical cases WITHOUT storing
    the original patient data at the embedding provider.
    """
    try:
        headers = {
            "Authorization": f"Bearer {config.venice.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": config.venice.embedding_model,
            "input": text[:8000],
        }
        with httpx.Client(timeout=20.0) as http:
            resp = http.post(
                f"{config.venice.base_url}/embeddings",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            embedding = resp.json()["data"][0]["embedding"]
            logger.info("venice_embed_ok", endpoint="embeddings", dims=len(embedding))
            return embedding
    except Exception as e:
        logger.error("venice_embed_fail", error=str(e))
        return None


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two embedding vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def find_similar_cases(config, query_text: str, case_embeddings: dict, top_k: int = 3) -> list[dict]:
    """Find most similar historical cases using Venice embeddings.
    Returns list of {case_id, similarity_score}.
    """
    query_emb = embed_case(config, query_text)
    if not query_emb:
        return []

    results = []
    for case_id, emb in case_embeddings.items():
        sim = cosine_similarity(query_emb, emb)
        results.append({"case_id": case_id, "similarity": round(sim, 4)})

    results.sort(key=lambda x: x["similarity"], reverse=True)
    return results[:top_k]
