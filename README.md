# MedVault AI — Privacy-First Clinical Intelligence Agent

> **Autonomous clinical decision support that keeps patient data private.**
> Built on Venice AI (zero data retention) + Akash Network (decentralized compute).

## Why This Exists

Every day, doctors need AI help with drug interactions, diagnosis reasoning, and treatment protocols. But patient health information (PHI) **cannot** go through OpenAI — they retain data for 30 days, charge $100K+/yr for HIPAA BAAs, and their content policies block discussion of overdose thresholds and abuse scenarios.

**MedVault AI solves this** by routing all PHI-sensitive analysis through Venice AI (zero retention, uncensored) and structured medical knowledge tasks through AkashML (cost-efficient), all running autonomously on decentralized Akash compute.

## Venice AI Endpoints — Each With a Clinical Purpose

| Endpoint | Clinical Use | Why Venice (Not OpenAI) |
|----------|-------------|------------------------|
| **chat/completions** | Symptom analysis, drug interaction checks | PHI in prompt — needs zero retention |
| **vision** | Read handwritten lab reports, analyze medical images | Lab images contain patient identifiers |
| **images/generations** | Clinical summary cards for patient charts | Diagnosis info generated privately |
| **audio/speech** | Patient-friendly audio explanations | For elderly, visually impaired, low-literacy patients |
| **embeddings** | Find similar historical cases | Case matching without storing original PHI upstream |

## Smart Clinical Router

Not every task needs the expensive private model:

- **PHI-sensitive** (symptoms, medications, diagnosis) → **Venice AI** (zero retention)
- **Structured output** (treatment protocols, ICD-10 codes, dosage math) → **AkashML** (cheaper, no PHI in prompt)

## Architecture

```
Patient Case → Smart Router → Venice AI (PHI analysis, zero retention)
                            → AkashML (protocols, coding, no PHI)
                            → Venice Embeddings (case similarity)
                            → Venice Image Gen (clinical cards)
                            → Venice TTS (patient audio)
                            → Encrypted Storage (Akash persistent)
```

## Quick Start

```bash
cp .env.example .env
# Fill in API keys
pip install -r requirements.txt
python main.py
# Dashboard at http://localhost:8080
```

## Docker

```bash
docker build -t medvault-ai .
docker run -d -p 8080:8080 \
  -e AKASHML_API_KEY=your_key \
  -e VENICE_API_KEY=your_key \
  medvault-ai
```

## Deploy to Akash

```bash
docker push your-username/medvault-ai:latest
# Use deploy.sdl.yml in Akash Console
```

## Demo Cases

The system includes 5 realistic clinical scenarios covering:
- Cardiac/renal decompensation in diabetic patient
- Bipolar episode with substance use history (mental health PHI)
- Pediatric Kawasaki disease (minor's protected records)
- New immigrant with uncontrolled diabetes (cultural/language barriers)
- HIV+ patient with TB exposure (highest PHI sensitivity)

Each case demonstrates WHY privacy matters for that specific scenario.

## Built For

**Akash x Venice AI Open Agents Hackathon 2026**
- Venice Track: Best Private Multimodal System
- Akash Track: Best Autonomous Agent on Decentralized Compute

Built by Karthik Ramadugu
