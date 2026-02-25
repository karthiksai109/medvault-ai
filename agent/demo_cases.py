"""MedVault AI — Demo Clinical Cases

Realistic clinical scenarios for hackathon demonstration.
NO real patient data. These are synthetic cases designed to showcase
every Venice AI endpoint in a meaningful clinical context.
"""

DEMO_CASES = [
    {
        "case_id": "MV-2026-001",
        "patient_summary": "67-year-old male, Type 2 diabetes (12 years), hypertension, "
                           "stage 3 CKD (eGFR 42), BMI 31. Previous MI in 2022.",
        "symptoms": "New onset chest tightness (3 days), worse with exertion. "
                    "Occasional dizziness when standing. Bilateral ankle edema, "
                    "increasing over past week. Fatigue, reduced exercise tolerance.",
        "medications": ["Metformin 1000mg BID", "Lisinopril 20mg daily",
                       "Atorvastatin 40mg daily", "Aspirin 81mg daily",
                       "Amlodipine 5mg daily"],
        "proposed_new_drug": "Empagliflozin 10mg daily",
        "severity": "HIGH",
        "clinical_question": "Evaluate cardiac vs renal decompensation. "
                           "Check if SGLT2 inhibitor is safe given current renal function.",
        "why_privacy_matters": "Cardiac + renal + diabetes history = comprehensive PHI. "
                              "If leaked, reveals complete health profile. Insurance discrimination risk.",
    },
    {
        "case_id": "MV-2026-002",
        "patient_summary": "34-year-old female, generalized anxiety disorder, "
                           "recently diagnosed bipolar II. History of substance use disorder (alcohol, "
                           "in remission 8 months). BMI 24.",
        "symptoms": "Severe insomnia (sleeping 2-3 hours/night for 2 weeks), "
                    "racing thoughts, increased energy, impulsive spending. "
                    "Reports feeling 'amazing' but partner concerned about behavior changes. "
                    "Denies suicidal ideation.",
        "medications": ["Sertraline 100mg daily", "Lorazepam 0.5mg PRN",
                       "Naltrexone 50mg daily"],
        "proposed_new_drug": "Lamotrigine 25mg daily (titrating up)",
        "severity": "CRITICAL",
        "clinical_question": "Possible hypomanic episode triggered by SSRI. "
                           "Evaluate whether to taper sertraline while starting lamotrigine. "
                           "Lorazepam risk given substance use history.",
        "why_privacy_matters": "Mental health + substance use history = HIGHLY stigmatized PHI. "
                              "Employment discrimination, custody disputes, insurance denial. "
                              "This is exactly the data that MUST NOT be on OpenAI servers.",
    },
    {
        "case_id": "MV-2026-003",
        "patient_summary": "8-year-old male, brought by parents. No significant PMH. "
                           "Up to date on vaccinations. Normal development milestones.",
        "symptoms": "High fever (103.2°F) for 4 days, bilateral conjunctival injection "
                    "without exudate, strawberry tongue, erythematous rash on trunk, "
                    "swollen hands and feet, cervical lymphadenopathy (>1.5cm unilateral).",
        "medications": [],
        "proposed_new_drug": "IVIG 2g/kg + Aspirin 80-100mg/kg/day",
        "severity": "CRITICAL",
        "clinical_question": "Classic Kawasaki disease presentation — meets 5/5 criteria. "
                           "Urgent: need echocardiogram to check coronary artery aneurysm risk. "
                           "Timing critical — IVIG most effective within 10 days of fever onset.",
        "why_privacy_matters": "Pediatric case — minor's health records have extra legal protections "
                              "under HIPAA. Parents have right to restrict disclosure. "
                              "Mishandling pediatric PHI carries enhanced penalties.",
    },
    {
        "case_id": "MV-2026-004",
        "patient_summary": "52-year-old female, recently immigrated, limited English. "
                           "Type 2 diabetes (newly diagnosed, HbA1c 9.8%), obesity BMI 38, "
                           "untreated hypertension (BP 168/98). No prior healthcare records available.",
        "symptoms": "Polyuria, polydipsia, blurred vision for 3 months. Numbness in both feet. "
                    "Unintentional weight loss 15 lbs in 2 months. Recurrent yeast infections.",
        "medications": [],
        "proposed_new_drug": "Metformin 500mg BID + Losartan 50mg daily",
        "severity": "HIGH",
        "clinical_question": "New-onset diabetes with possible neuropathy. HbA1c 9.8% may need "
                           "insulin initiation vs aggressive oral therapy. Check for diabetic "
                           "retinopathy given blurred vision. Cultural/language barrier for patient education.",
        "why_privacy_matters": "Immigration status + health records = extreme sensitivity. "
                              "Patient may avoid care if records are accessible to government systems. "
                              "Audio explanation in simple language is critical for compliance.",
    },
    {
        "case_id": "MV-2026-005",
        "patient_summary": "45-year-old male, HIV+ (well-controlled, CD4 650, undetectable VL), "
                           "on ART for 6 years. Hepatitis C (genotype 1a, treated and cured 2023). "
                           "Depression managed with bupropion.",
        "symptoms": "New persistent cough (6 weeks), night sweats, 10 lb weight loss. "
                    "Low-grade fevers. Lives in urban area. No recent travel. "
                    "Recent exposure to colleague diagnosed with active TB.",
        "medications": ["Biktarvy (bictegravir/emtricitabine/TAF) daily",
                       "Bupropion 150mg XL daily", "Vitamin D 2000 IU daily"],
        "proposed_new_drug": "RIPE therapy (Rifampin + Isoniazid + Pyrazinamide + Ethambutol)",
        "severity": "CRITICAL",
        "clinical_question": "TB workup urgent given HIV status and exposure. "
                           "CRITICAL: Rifampin has MAJOR interaction with Biktarvy — will drop "
                           "bictegravir levels dramatically. Need to switch ART regimen. "
                           "Check hepatotoxicity risk given HCV history.",
        "why_privacy_matters": "HIV status is among THE most protected PHI categories. "
                              "Disclosure can lead to discrimination, relationship damage, "
                              "employment termination. TB contact tracing adds public health dimension. "
                              "This case CANNOT go through OpenAI. Period.",
    },
]
