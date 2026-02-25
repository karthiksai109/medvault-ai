"""MedVault AI — Main Clinical Agent Loop

Autonomous agent that processes clinical cases through a privacy-first pipeline:
1. Load clinical case (demo mode or API submission)
2. Route to Venice (PHI-sensitive) or AkashML (structured output) via Smart Router
3. Run full multimodal analysis using all 5 Venice endpoints
4. Encrypt all results before storage
5. Repeat autonomously
"""
import os
import time
import structlog

from agent.config import AgentConfig
from agent.router import ClinicalRouter
from agent.crypto import EncryptedPHIStore
from agent.case_db import CaseDatabase
from agent.demo_cases import DEMO_CASES
from agent import venice_clinical

logger = structlog.get_logger()


class MedVaultAgent:
    def __init__(self):
        self.config = AgentConfig()
        self.router = ClinicalRouter(self.config)
        self.crypto = EncryptedPHIStore()
        self.db = CaseDatabase(self.config.state_dir)
        self.processed_ids = {c.get("case_id") for c in self.db.get_cases()}
        logger.info(
            "medvault_initialized",
            name=self.config.name,
            existing_cases=len(self.processed_ids),
            demo_mode=self.config.demo_mode,
            restart=self.db.stats.get("restart_count", 1),
        )

    def process_case(self, case: dict):
        """Process a single clinical case through the full pipeline."""
        case_id = case["case_id"]
        severity = case.get("severity", "MODERATE")
        self.db.update_state(f"processing {case_id}")
        logger.info("processing_case", case_id=case_id, severity=severity)

        report = {
            "case_id": case_id,
            "severity": severity,
            "patient_summary": case["patient_summary"],
            "symptoms": case["symptoms"],
            "medications": ", ".join(case.get("medications", [])),
            "clinical_question": case.get("clinical_question", ""),
            "why_privacy_matters": case.get("why_privacy_matters", ""),
            "venice_endpoints_used": [],
            "routed_tasks": [],
        }

        # ── Step 1: Symptom Analysis via Venice Chat (PHI → Venice) ──────────
        route = self.router.route("symptom_analysis")
        report["routed_tasks"].append({
            "task": "symptom_analysis", "provider": route["provider"], "reason": route["reason"]
        })
        analysis = venice_clinical.analyze_symptoms(
            client=route["client"],
            model=route["model"],
            patient_summary=case["patient_summary"],
            symptoms=case["symptoms"],
            medications=", ".join(case.get("medications", [])),
        )
        report["venice_analysis"] = analysis
        if "unavailable" not in analysis:
            report["venice_endpoints_used"].append("chat/completions")
            self.db.record_venice_endpoint("chat/completions")

        # ── Step 2: Drug Interaction Check via Venice Chat (PHI → Venice) ────
        if case.get("proposed_new_drug") and case.get("medications"):
            route = self.router.route("drug_interaction_check")
            report["routed_tasks"].append({
                "task": "drug_interaction_check", "provider": route["provider"], "reason": route["reason"]
            })
            interactions = venice_clinical.check_drug_interactions(
                client=route["client"],
                model=route["model"],
                medications=case["medications"],
                new_drug=case["proposed_new_drug"],
            )
            report["drug_interactions"] = interactions
            report["proposed_drug"] = case["proposed_new_drug"]

        # ── Step 3: Treatment Protocol via AkashML (no PHI, just medical knowledge) ──
        route = self.router.route("treatment_protocol")
        report["routed_tasks"].append({
            "task": "treatment_protocol", "provider": route["provider"], "reason": route["reason"]
        })
        try:
            resp = route["client"].chat.completions.create(
                model=route["model"],
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a clinical protocol generator. Given a diagnosis, "
                            "provide a structured treatment protocol including:\n"
                            "1. First-line treatment\n2. Monitoring schedule\n"
                            "3. Target values (BP, HbA1c, etc.)\n4. Follow-up timeline\n"
                            "5. Red flags for escalation\n"
                            "Output as a structured protocol, not a conversation."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Generate treatment protocol for: {case.get('clinical_question', case['symptoms'])}\n"
                            f"Severity: {severity}"
                        ),
                    },
                ],
                max_tokens=1200,
                temperature=0.3,
            )
            report["akashml_protocol"] = resp.choices[0].message.content
            logger.info("akashml_protocol_ok", case_id=case_id)
        except Exception as e:
            report["akashml_protocol"] = f"[Protocol generation unavailable: {str(e)[:100]}]"
            logger.error("akashml_protocol_fail", case_id=case_id, error=str(e))

        # ── Step 4: ICD-10 Coding via AkashML (no PHI) ──────────────────────
        route = self.router.route("icd10_coding")
        report["routed_tasks"].append({
            "task": "icd10_coding", "provider": route["provider"], "reason": route["reason"]
        })
        try:
            resp = route["client"].chat.completions.create(
                model=route["model"],
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical coder. Given symptoms and diagnosis, return the top 3 most relevant ICD-10 codes with descriptions. Format: CODE — Description",
                    },
                    {"role": "user", "content": f"Symptoms: {case['symptoms']}"},
                ],
                max_tokens=300,
                temperature=0.1,
            )
            report["icd10_codes"] = resp.choices[0].message.content
            logger.info("akashml_icd10_ok", case_id=case_id)
        except Exception as e:
            report["icd10_codes"] = "[ICD-10 coding unavailable]"
            logger.error("akashml_icd10_fail", error=str(e))

        # ── Step 5: Venice Embeddings — Index for similarity search ──────────
        embed_text = f"{case['symptoms']} {case.get('clinical_question', '')} {analysis[:500]}"
        embedding = venice_clinical.embed_case(self.config, embed_text)
        if embedding:
            self.db.store_embedding(case_id, embedding)
            report["venice_endpoints_used"].append("embeddings")
            self.db.record_venice_endpoint("embeddings")
            report["embedding_dims"] = len(embedding)

            # Find similar cases if we have history
            all_embs = self.db.get_all_embeddings()
            if len(all_embs) > 1:
                similar = venice_clinical.find_similar_cases(
                    self.config, embed_text,
                    {k: v for k, v in all_embs.items() if k != case_id},
                    top_k=2,
                )
                report["similar_cases"] = similar
                logger.info("similar_cases_found", case_id=case_id, matches=len(similar))

        # ── Step 6: Venice Image Gen — Clinical summary card ─────────────────
        img_bytes = venice_clinical.generate_clinical_card(
            self.config, case_id, case.get("clinical_question", ""), severity
        )
        if img_bytes:
            img_path = os.path.join(self.config.state_dir, f"{case_id}_card.png")
            with open(img_path, "wb") as f:
                f.write(img_bytes)
            report["clinical_card_path"] = img_path
            report["venice_endpoints_used"].append("images/generations")
            self.db.record_venice_endpoint("images/generations")

        # ── Step 7: Venice Audio — Patient-friendly explanation ───────────────
        patient_explanation = (
            f"Hello. Your doctor has reviewed your case. "
            f"Based on your symptoms, here is what we found: "
            f"{analysis[:300] if 'unavailable' not in analysis else case.get('clinical_question', '')}. "
            f"Your doctor will discuss the next steps with you. "
            f"Please don't hesitate to ask questions."
        )
        audio_bytes = venice_clinical.generate_patient_audio(
            self.config, case_id, patient_explanation
        )
        if audio_bytes:
            audio_path = os.path.join(self.config.state_dir, f"{case_id}_audio.mp3")
            with open(audio_path, "wb") as f:
                f.write(audio_bytes)
            report["patient_audio_path"] = audio_path
            report["venice_endpoints_used"].append("audio/speech")
            self.db.record_venice_endpoint("audio/speech")

        # ── Step 8: Encrypt and store ────────────────────────────────────────
        encrypted_report = self.crypto.encrypt_case(report)
        self.db.store_case(encrypted_report)
        self.db.update_router_stats(self.router.get_stats())

        endpoints_count = len(report["venice_endpoints_used"])
        logger.info(
            "case_processed",
            case_id=case_id,
            severity=severity,
            venice_endpoints=endpoints_count,
            routed_venice=sum(1 for t in report["routed_tasks"] if t["provider"] == "venice"),
            routed_akashml=sum(1 for t in report["routed_tasks"] if t["provider"] == "akashml"),
            encrypted=True,
        )

    def run_demo_cycle(self):
        """Process all demo cases that haven't been processed yet."""
        new_cases = [c for c in DEMO_CASES if c["case_id"] not in self.processed_ids]
        if not new_cases:
            logger.info("all_demo_cases_processed", total=len(DEMO_CASES))
            return

        logger.info("demo_cycle_started", new_cases=len(new_cases))
        self.db.record_scan()

        for case in new_cases:
            try:
                self.process_case(case)
                self.processed_ids.add(case["case_id"])
            except Exception as e:
                logger.error("case_processing_error", case_id=case["case_id"], error=str(e))
            time.sleep(3)  # Rate limit between cases

        self.db.update_state("idle")
        self.db.update_router_stats(self.router.get_stats())
        logger.info("demo_cycle_complete", total_processed=len(self.processed_ids))

    def run(self, interval: int = 180):
        """Main autonomous loop."""
        logger.info("medvault_loop_started", interval=interval)
        while True:
            try:
                if self.config.demo_mode:
                    self.run_demo_cycle()
                self.db.update_state("idle — waiting for next cycle")
                time.sleep(interval)
            except KeyboardInterrupt:
                logger.info("medvault_shutdown")
                break
            except Exception as e:
                logger.error("medvault_loop_error", error=str(e))
                time.sleep(30)
