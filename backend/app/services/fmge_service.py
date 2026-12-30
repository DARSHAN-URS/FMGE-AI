from sqlalchemy.orm import Session
from ..models_fmge import (
    FMGESubject,
    FMGEPricingPlan,
    FMGECoupon,
    FMGETestimonial,
    FMGEBlogPost,
    FMGEQuestion,
    FMGEMockTemplate,
    FMGEClinicalCase,
    FMGEImageCase,
    FMGEAdminAIConfig,
    FMGEAdminFeatureFlag,
)


def seed_fmge_data(db: Session):
    """Seeds reference catalog data for FMGE AI if tables are empty (never seeds fake user records)."""
    if db.query(FMGESubject).count() == 0:
        subjects = [
            ("anatomy", "Anatomy", "Pre-Clinical", 17, 1450, ["Neuroanatomy", "Embryology", "Histology", "Head & Neck"], "Brain"),
            ("physiology", "Physiology", "Pre-Clinical", 17, 1320, ["Neurophysiology", "CVS Physiology", "Renal Physiology", "Endocrinology"], "Activity"),
            ("biochemistry", "Biochemistry", "Pre-Clinical", 16, 1210, ["Metabolic Pathways", "Genetics & Mol Bio", "Enzymes", "Vitamins"], "Dna"),
            ("pathology", "Pathology", "Para-Clinical", 13, 1780, ["General Pathology", "Hematology", "Systemic Pathology", "Neoplasia"], "Microscope"),
            ("microbiology", "Microbiology", "Para-Clinical", 13, 1150, ["Bacteriology", "Virology", "Parasitology", "Mycology"], "Bug"),
            ("pharmacology", "Pharmacology", "Para-Clinical", 13, 1850, ["Autonomic Drugs", "CVS Drugs", "Antimicrobials", "CNS Pharmacology"], "Pill"),
            ("forensic-medicine", "Forensic Medicine (FMT)", "Para-Clinical", 10, 950, ["Autopsy & Thanatology", "Toxicology", "Medical Jurisprudence"], "Scale"),
            ("community-medicine", "Community Medicine (PSM)", "Para-Clinical", 15, 1620, ["Epidemiology", "Biostatistics", "National Health Programs", "Immunization"], "Users"),
            ("general-medicine", "General Medicine", "Clinical", 33, 2850, ["Cardiology", "Pulmonology", "Nephrology", "Endocrinology", "Neurology"], "Stethoscope"),
            ("general-surgery", "General Surgery", "Clinical", 32, 2640, ["GI Surgery", "Urology", "Oncosurgery", "Trauma & ATLS", "Hernias"], "Scissors"),
            ("obstetrics-gynecology", "Obstetrics & Gynecology (OBG)", "Clinical", 30, 2400, ["Antenatal Care", "High-Risk Pregnancy", "Gynec Oncology", "Contraception"], "HeartPulse"),
            ("pediatrics", "Pediatrics", "Clinical", 15, 920, ["Neonatology", "Growth & Development", "Pediatric Nutrition", "Genetics"], "Baby"),
            ("orthopedics", "Orthopedics", "Clinical", 10, 850, ["Fractures & Dislocations", "Bone Tumors", "Pediatric Ortho", "Spine"], "Bone"),
            ("ophthalmology", "Ophthalmology", "Clinical", 15, 820, ["Cornea & Cataract", "Retina & Glaucoma", "Refractive Errors"], "Eye"),
            ("ent", "ENT (Otorhinolaryngology)", "Clinical", 15, 800, ["Otology & Hearing Loss", "Rhinology & Sinuses", "Larynx & Voice"], "Ear"),
            ("dermatology", "Dermatology & STD", "Clinical", 7, 650, ["Papulosquamous Disorders", "Leprosy", "STD & Syphilis"], "Sparkles"),
            ("psychiatry", "Psychiatry", "Clinical", 7, 620, ["Schizophrenia & Mood Disorders", "Substance Abuse", "Phobias"], "BrainCircuit"),
            ("radiology", "Radiology", "Clinical", 7, 600, ["X-Ray Sign Interpretations", "CT & MRI Imaging", "Radiation Safety"], "Scan"),
            ("anesthesiology", "Anesthesiology", "Clinical", 7, 580, ["General & Local Anesthesia", "Airway Management", "CPR & ACLS"], "Syringe"),
        ]
        for slug, name, cat, w, tot, topics, icon in subjects:
            db.add(
                FMGESubject(
                    id=slug,
                    name=name,
                    category=cat,
                    weightage_qs=w,
                    total_qs=tot,
                    high_yield_topics=topics,
                    icon=icon,
                )
            )

    if db.query(FMGEPricingPlan).count() == 0:
        plans = [
            FMGEPricingPlan(
                plan_id="free",
                name="Free Starter",
                price_inr=0,
                billing_cycle="Forever Free",
                badge="Trial",
                features=[
                    "100 QBank Practice Questions",
                    "1 Mini NBE Mock Test",
                    "Daily AI Study Planner",
                    "Subject Syllabus Tracker",
                ],
                limitations=["Limited AI Tutor queries", "No full 300-Q Grand Tests"],
                recommended=False,
                cta="Get Started Free",
            ),
            FMGEPricingPlan(
                plan_id="basic",
                name="Basic Aspirant Pass",
                price_inr=2999,
                billing_cycle="One-Time",
                badge="Popular",
                features=[
                    "Full 19-Subject Adaptive QBank",
                    "Full 300-Q NBE CBT Mock Tests",
                    "Distractor Analysis on Every Question",
                    "Spaced Repetition Study Planner",
                ],
                limitations=["No Unlimited Voice Tutor"],
                recommended=False,
                cta="Enroll in Basic",
            ),
            FMGEPricingPlan(
                plan_id="premium",
                name="Pro Clinical Pass",
                price_inr=4999,
                billing_cycle="12 Months Access",
                badge="Best Value",
                features=[
                    "Everything in Basic Pass",
                    "Country-Specific Curriculum Gap Analysis",
                    "Unlimited 24/7 AI Medical Tutor",
                    "PACS Medical Image Interpretation Lab",
                    "AI Clinical Case EMR Simulator",
                    "Pass Probability Predictor & What-If Simulator",
                ],
                limitations=[],
                recommended=True,
                cta="Start Pro Pass",
            ),
            FMGEPricingPlan(
                plan_id="ultimate",
                name="Ultimate Institutional",
                price_inr=8999,
                billing_cycle="18 Months Access",
                badge="Complete Pack",
                features=[
                    "Everything in Pro Clinical Pass",
                    "NExT / NEET PG Transition Modules",
                    "Institution Cohort Benchmarking",
                    "Downloadable GST Invoices & Reports",
                ],
                limitations=[],
                recommended=False,
                cta="Get Ultimate Access",
            ),
        ]
        db.add_all(plans)

    if db.query(FMGECoupon).count() == 0:
        db.add_all(
            [
                FMGECoupon(code="FMGEAI10", discount_percent=0.0, discount_flat_inr=300.0, description="₹300 Instant Discount"),
                FMGECoupon(code="DRSUMIT20", discount_percent=20.0, discount_flat_inr=0.0, description="20% Clinical Faculty Discount"),
            ]
        )

    if db.query(FMGETestimonial).count() == 0:
        db.add_all(
            [
                FMGETestimonial(
                    id="1",
                    name="Ananya Patel, MBBS",
                    college="Tbilisi State Medical University, Georgia",
                    score_before=134,
                    score_after=198,
                    fmge_attempt="Cleared June FMGE (198/300)",
                    quote="The Image-Based Questions and pathology histology explanations made diagnosing lesions intuitive on exam day.",
                    avatar="https://images.unsplash.com/photo-1594824813566-7885347b0682?w=150&auto=format&fit=crop&q=80",
                ),
                FMGETestimonial(
                    id="2",
                    name="Mohammed Nizam, MBBS",
                    college="Davao Medical School Foundation, Philippines",
                    score_before=141,
                    score_after=206,
                    fmge_attempt="Cleared December FMGE (206/300)",
                    quote="Structured NBE Part A + Part B mock simulations built stamina for the full 300-question examination.",
                    avatar="https://images.unsplash.com/photo-1537368910025-700350fe46c7?w=150&auto=format&fit=crop&q=80",
                ),
            ]
        )

    if db.query(FMGEBlogPost).count() == 0:
        db.add_all(
            [
                FMGEBlogPost(
                    slug="fmge-2026-high-yield-topics-19-subjects",
                    title="FMGE Strategy: Must-Know High-Yield Topics Across All 19 Subjects",
                    category="Exam Strategy",
                    author="Dr. S. K. Mehta (Medical Educator)",
                    published_at="2026-07-15",
                    read_time="8 min read",
                    summary="Subject-wise weightage breakdown across Medicine, Surgery, OBG, PSM, and Para-Clinical scoring pillars.",
                    image="https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=600&auto=format&fit=crop&q=80",
                    content=(
                        "# FMGE High-Yield Strategy Across 19 Subjects\n\n"
                        "Clearing FMGE requires crossing 150 out of 300 marks with disciplined clinical reasoning.\n\n"
                        "## Core Weightage Priorities\n"
                        "1. **General Medicine & Surgery (65 Qs combined)**\n"
                        "2. **Obstetrics & Gynecology (30 Qs)**\n"
                        "3. **PSM, Pathology, Pharmacology & Microbiology (54 Qs combined)**\n"
                    ),
                ),
                FMGEBlogPost(
                    slug="how-to-master-image-based-questions-ibqs",
                    title="Mastering Image-Based Questions (IBQs): Radiology & Pathology",
                    category="Medical Concepts",
                    author="FMGE AI Academic Team",
                    published_at="2026-07-20",
                    read_time="6 min read",
                    summary="Systematic approach to Chest X-Rays, 12-lead ECG patterns, CT head trauma signs, and histology slides.",
                    image="https://images.unsplash.com/photo-1516549655169-df83a0774514?w=600&auto=format&fit=crop&q=80",
                    content="# Mastering Image-Based Questions\n\nAlways identify the imaging modality, anatomical view, and hallmark sign before reading choices.",
                ),
                FMGEBlogPost(
                    slug="nmc-next-exam-updates-for-foreign-medical-graduates",
                    title="NMC Guidelines & NExT Preparation Roadmap for Foreign Medical Graduates",
                    category="NMC Announcements",
                    author="Dr. Vikas Verma",
                    published_at="2026-07-28",
                    read_time="5 min read",
                    summary="Preparation framework transitioning clinical problem-solving from FMGE to NExT standards.",
                    image="https://images.unsplash.com/photo-1584515979956-d9f6e5d09982?w=600&auto=format&fit=crop&q=80",
                    content="# NMC & NExT Preparation Roadmap\n\nFocus on bedside vignette diagnosis, integrated investigations, and management protocols.",
                ),
            ]
        )

    if db.query(FMGEQuestion).count() == 0:
        sample_qs = [
            FMGEQuestion(
                id=101,
                subject_slug="general-medicine",
                subject="General Medicine",
                topic="Cardiology",
                difficulty="Hard (NBE Level)",
                estimated_time_seconds=60,
                is_ibq=True,
                image_url="https://images.unsplash.com/photo-1516549655169-df83a0774514?w=800&auto=format&fit=crop&q=80",
                question_stem="A 45-year-old diabetic male presents with acute onset crushing chest pain radiating to his left jaw for 2 hours. ECG demonstrates ST-segment elevation in leads II, III, and aVF with reciprocal depression in I and aVL. Which coronary vessel is acutely occluded?",
                options=[
                    {"id": 0, "text": "Left Anterior Descending Artery (LAD)"},
                    {"id": 1, "text": "Right Coronary Artery (RCA)"},
                    {"id": 2, "text": "Left Circumflex Artery (LCx)"},
                    {"id": 3, "text": "Left Main Coronary Artery (LMCA)"},
                ],
                correct_option=1,
                explanation={
                    "correct_rationale": "ST elevation in leads II, III, and aVF indicates Inferior Wall MI, supplied by the Right Coronary Artery (RCA) in ~85-90% of individuals.",
                    "distractor_analysis": {
                        "A. LAD": "Causes Anterior Wall MI (V1-V4).",
                        "B. RCA": "Supplies inferior LV wall (II, III, aVF) and AV node.",
                        "C. LCx": "Causes Lateral MI (I, aVL, V5-V6).",
                        "D. LMCA": "Causes extensive anterior/lateral ischemia.",
                    },
                    "high_yield_pearl": "Always rule out RV infarction with V3R/V4R before administering nitrates in Inferior MI.",
                    "textbook_reference": "Harrison's Principles of Internal Medicine (21st Ed, Ch 275)",
                },
            ),
            FMGEQuestion(
                id=102,
                subject_slug="pharmacology",
                subject="Pharmacology",
                topic="Antimicrobial Chemotherapy",
                difficulty="Medium",
                estimated_time_seconds=45,
                is_ibq=False,
                question_stem="A 30-year-old pregnant woman at 14 weeks gestation develops acute pyelonephritis. Which of the following antimicrobial agents is safest for empiric parenteral therapy?",
                options=[
                    {"id": 0, "text": "Ciprofloxacin (Fluoroquinolone)"},
                    {"id": 1, "text": "Ceftriaxone (3rd Gen Cephalosporin)"},
                    {"id": 2, "text": "Doxycycline (Tetracycline)"},
                    {"id": 3, "text": "Trimethoprim-Sulfamethoxazole"},
                ],
                correct_option=1,
                explanation={
                    "correct_rationale": "Third-generation cephalosporins such as Ceftriaxone are beta-lactams considered safe across all trimesters of pregnancy for pyelonephritis.",
                    "distractor_analysis": {
                        "A. Ciprofloxacin": "Fluoroquinolones carry cartilage toxicity concerns in pregnancy.",
                        "B. Ceftriaxone": "Safe bactericidal beta-lactam of choice.",
                        "C. Doxycycline": "Tetracyclines stain fetal teeth and inhibit bone growth.",
                        "D. TMP-SMX": "Folate antagonism (1st trimester) and kernicterus risk near term.",
                    },
                    "high_yield_pearl": "Avoid fluoroquinolones and tetracyclines in pregnancy.",
                    "textbook_reference": "Goodman & Gilman's Pharmacological Basis of Therapeutics",
                },
            ),
            FMGEQuestion(
                id=103,
                subject_slug="pathology",
                subject="Pathology",
                topic="Lymphoreticular System",
                difficulty="Hard (NBE Level)",
                estimated_time_seconds=50,
                is_ibq=True,
                image_url="https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=800&auto=format&fit=crop&q=80",
                question_stem="A 22-year-old male presents with painless cervical lymphadenopathy and B-symptoms. Lymph node biopsy reveals large binucleated cells with prominent owl-eye nucleoli. What surface immunophenotype is characteristically expressed?",
                options=[
                    {"id": 0, "text": "CD3+ and CD4+"},
                    {"id": 1, "text": "CD15+ and CD30+"},
                    {"id": 2, "text": "CD19+ and CD20+"},
                    {"id": 3, "text": "CD138+ and Kappa Light Chains"},
                ],
                correct_option=1,
                explanation={
                    "correct_rationale": "Classic Reed-Sternberg cells in Classical Hodgkin Lymphoma express CD15+ and CD30+.",
                    "distractor_analysis": {
                        "A. CD3+/CD4+": "T-cell markers.",
                        "B. CD15+/CD30+": "Diagnostic immunophenotype of Classical Reed-Sternberg cells.",
                        "C. CD19+/CD20+": "Typically Non-Hodgkin B-cell lymphomas or NLPHL.",
                        "D. CD138+": "Plasma cell marker (Multiple Myeloma).",
                    },
                    "high_yield_pearl": "Classical Hodgkin RS cell = Owl-eye nucleoli, CD15+, CD30+.",
                    "textbook_reference": "Robbins & Cotran Pathologic Basis of Disease",
                },
            ),
            FMGEQuestion(
                id=104,
                subject_slug="obstetrics-gynecology",
                subject="Obstetrics & Gynecology (OBG)",
                topic="Pre-eclampsia & Eclampsia",
                difficulty="Medium",
                estimated_time_seconds=45,
                is_ibq=False,
                question_stem="A 28-year-old primigravida at 34 weeks presents with BP 165/110 mmHg, 3+ proteinuria, and severe frontal headache. What is the drug of choice for seizure prophylaxis?",
                options=[
                    {"id": 0, "text": "Phenytoin"},
                    {"id": 1, "text": "Magnesium Sulfate (MgSO4)"},
                    {"id": 2, "text": "Diazepam"},
                    {"id": 3, "text": "Sodium Nitroprusside"},
                ],
                correct_option=1,
                explanation={
                    "correct_rationale": "Magnesium Sulfate is the proven drug of choice for both preventing and treating eclamptic seizures (Pritchard/Zuspan regimens).",
                    "distractor_analysis": {
                        "A. Phenytoin": "Inferior to MgSO4 for eclampsia prophylaxis.",
                        "B. Magnesium Sulfate": "Gold-standard anticonvulsant in severe pre-eclampsia/eclampsia.",
                        "C. Diazepam": "Risk of neonatal respiratory depression.",
                        "D. Nitroprusside": "Contraindicated due to fetal cyanide toxicity risk.",
                    },
                    "high_yield_pearl": "Monitor deep tendon reflexes (patellar), respiratory rate, and urine output on MgSO4; antidote is Calcium Gluconate 10%.",
                    "textbook_reference": "Williams Obstetrics",
                },
            ),
            FMGEQuestion(
                id=105,
                subject_slug="general-medicine",
                subject="General Medicine",
                topic="Cardiology / Vascular Emergency",
                difficulty="Hard (NBE Level)",
                estimated_time_seconds=55,
                is_ibq=False,
                question_stem="A 55-year-old male with long-standing hypertension develops sudden tearing chest pain radiating between the scapulae. BP is 190/110 mmHg in the right arm and 140/80 mmHg in the left arm. What is the most likely diagnosis?",
                options=[
                    {"id": 0, "text": "Acute Myocardial Infarction"},
                    {"id": 1, "text": "Aortic Dissection"},
                    {"id": 2, "text": "Pulmonary Embolism"},
                    {"id": 3, "text": "Tension Pneumothorax"},
                ],
                correct_option=1,
                explanation={
                    "correct_rationale": "Interscapular tearing pain plus >20 mmHg systolic BP differential between arms strongly points to Stanford Type A/B Aortic Dissection.",
                    "distractor_analysis": {
                        "A. AMI": "Crushing retrosternal pain, equal limb pressures.",
                        "B. Aortic Dissection": "Intimal tear compressing subclavian branch causes pulse/BP deficit.",
                        "C. PE": "Pleuritic chest pain and acute hypoxia.",
                        "D. Tension Pneumothorax": "Absent unilateral breath sounds and tracheal shift.",
                    },
                    "high_yield_pearl": "Control HR (<60 bpm) FIRST with IV Esmolol/Labetalol before vasodilators in Aortic Dissection.",
                    "textbook_reference": "Harrison's Principles of Internal Medicine",
                },
            ),
        ]
        db.add_all(sample_qs)

    if db.query(FMGEMockTemplate).count() == 0:
        db.add_all(
            [
                FMGEMockTemplate(
                    id="gt-01",
                    title="NBE FMGE Official Grand Test #1",
                    type="Full Simulation",
                    total_questions=300,
                    duration_mins=300,
                    parts=[
                        {"name": "Part A (Morning Session)", "questions": 150, "duration": 150},
                        {"name": "Part B (Afternoon Session)", "questions": 150, "duration": 150},
                    ],
                    difficulty="NBE Standard",
                    pass_cutoff=150,
                ),
                FMGEMockTemplate(
                    id="gt-02",
                    title="NBE FMGE Official Grand Test #2",
                    type="Full Simulation",
                    total_questions=300,
                    duration_mins=300,
                    parts=[
                        {"name": "Part A (Morning Session)", "questions": 150, "duration": 150},
                        {"name": "Part B (Afternoon Session)", "questions": 150, "duration": 150},
                    ],
                    difficulty="High Yield",
                    pass_cutoff=150,
                ),
                FMGEMockTemplate(
                    id="daily-challenge",
                    title="Daily High-Yield Clinical Challenge",
                    type="Daily Challenge",
                    total_questions=20,
                    duration_mins=20,
                    parts=[{"name": "Single Session", "questions": 20, "duration": 20}],
                    difficulty="Adaptive",
                    pass_cutoff=10,
                ),
            ]
        )

    if db.query(FMGEClinicalCase).count() == 0:
        db.add_all(
            [
                FMGEClinicalCase(
                    id="c-101",
                    title="Case 101: 45M with Acute Crushing Chest Pain & Diaphoresis",
                    subject="General Medicine",
                    organ_system="Cardiovascular",
                    difficulty="Intermediate",
                    is_emergency=True,
                    patient={"name": "Patient #101", "age": 45, "gender": "Male"},
                    chief_complaint="Severe 2-hour retrosternal chest pain radiating to left jaw & arm.",
                    vitals={"bp": "150/90 mmHg", "hr": "98 bpm", "rr": "22 /min", "spo2": "96% on RA", "temp": "98.4 °F"},
                    exam_findings={
                        "GENERAL": "Anxious, diaphoretic, pale; no pedal edema or cyanosis.",
                        "CVS": "S1 and S2 heard; S4 gallop at apex; JVP normal; no pericardial rub.",
                        "RS": "Bilateral vesicular breath sounds with fine bibasal crepitations.",
                        "ABDOMEN": "Soft, non-tender, no organomegaly.",
                        "NEURO": "Alert and oriented x3 without focal deficits.",
                    },
                    lab_reports=[
                        {"investigation": "12-Lead ECG", "report_text": "2.5 mm ST elevation in leads II, III, aVF; reciprocal depression in I, aVL.", "interpretation": "Inferior Wall STEMI"},
                        {"investigation": "Serum Troponin I", "report_text": "Troponin I: 4.8 ng/mL (ref < 0.04 ng/mL).", "interpretation": "Elevated myocardial injury biomarker"},
                    ],
                    diagnostic_options=["LAD Occlusion", "Inferior Wall MI (RCA Occlusion)", "Acute Pericarditis", "Aortic Dissection"],
                    correct_diagnosis="Inferior Wall MI (RCA Occlusion)",
                    learning_points=[
                        "Leads II, III, aVF correspond to the RCA territory.",
                        "Screen with V3R/V4R before administering nitroglycerin.",
                    ],
                    high_yield_tag="Emergency ACS",
                ),
                FMGEClinicalCase(
                    id="c-102",
                    title="Case 102: 28F Primigravida at 34 Weeks with Headache & Visual Scintillation",
                    subject="Obstetrics & Gynecology (OBG)",
                    organ_system="Reproductive / Renal",
                    difficulty="Hard (NBE Level)",
                    is_emergency=True,
                    patient={"name": "Patient #102", "age": 28, "gender": "Female"},
                    chief_complaint="Severe frontal headache, epigastric discomfort, and blurred vision at 34 weeks gestation.",
                    vitals={"bp": "165/110 mmHg", "hr": "88 bpm", "rr": "18 /min", "spo2": "98% on RA", "temp": "98.6 °F"},
                    exam_findings={
                        "GENERAL": "Gravid uterus 34 weeks size, bilateral pitting pedal edema.",
                        "CVS": "S1, S2 normal, elevated BP 165/110 mmHg.",
                        "NEURO": "Hyperreflexia (+3 patellar deep tendon reflexes) with ankle clonus.",
                    },
                    lab_reports=[
                        {"investigation": "Urine Dipstick & LFT/CBC", "report_text": "3+ proteinuria, Platelets 88,000/mm3, AST 140 U/L.", "interpretation": "Severe Pre-eclampsia with HELLP features"},
                    ],
                    diagnostic_options=["Gestational Hypertension", "Severe Pre-eclampsia / HELLP Syndrome", "Acute Fatty Liver of Pregnancy"],
                    correct_diagnosis="Severe Pre-eclampsia / HELLP Syndrome",
                    learning_points=["MgSO4 seizure prophylaxis + IV Labetalol/Nifedipine blood pressure control."],
                    high_yield_tag="HELLP Syndrome",
                ),
            ]
        )

    if db.query(FMGEImageCase).count() == 0:
        db.add_all(
            [
                FMGEImageCase(
                    id="img-101",
                    lab_id="radiology",
                    title="Chest X-Ray PA View: Right-Sided Tension Pneumothorax",
                    domain="Radiology",
                    modality="Chest X-Ray (PA View)",
                    image_url="https://images.unsplash.com/photo-1516549655169-df83a0774514?w=800&auto=format&fit=crop&q=80",
                    dicom_tags={"patient_position": "Erect PA", "kvp": "120 kV", "radiology_view": "Posteroanterior"},
                    visual_findings={
                        "important_findings": "Collapsed right lung with visible visceral pleural line, hyperlucent right hemithorax without peripheral lung markings, and contralateral mediastinal shift.",
                        "primary_diagnosis": "Right Tension Pneumothorax",
                        "differentials": ["Simple Pneumothorax", "Giant Bulla"],
                        "fmge_high_yield_tip": "Immediate needle thoracostomy followed by intercostal chest drain placement.",
                    },
                    target_box={"x": 0.15, "y": 0.15, "width": 0.35, "height": 0.65},
                ),
                FMGEImageCase(
                    id="img-normal",
                    lab_id="radiology",
                    title="Normal Chest X-Ray (PA View)",
                    domain="Radiology",
                    modality="Chest X-Ray (PA View)",
                    image_url="https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=800&auto=format&fit=crop&q=80",
                    dicom_tags={"patient_position": "Erect PA", "kvp": "120 kV"},
                    visual_findings={
                        "important_findings": "Symmetrical vascular markings extending to periphery with midline trachea.",
                        "primary_diagnosis": "Normal Thoracic Radiograph",
                        "differentials": [],
                        "fmge_high_yield_tip": "Cardiothoracic ratio < 0.5 on PA film.",
                    },
                    target_box={"x": 0.3, "y": 0.25, "width": 0.4, "height": 0.5},
                ),
            ]
        )

    if db.query(FMGEAdminAIConfig).count() == 0:
        db.add(FMGEAdminAIConfig(provider="openai", primary_model="gpt-4o-mini", fallback_model="gemini-1.5-flash", temperature=0.2, max_output_tokens=4096, is_active=True))

    if db.query(FMGEAdminFeatureFlag).count() == 0:
        db.add_all(
            [
                FMGEAdminFeatureFlag(key="clinical_simulator_v2", name="AI Clinical Case Simulator V2", enabled=True, environment="Production"),
                FMGEAdminFeatureFlag(key="voice_tutor_stt", name="Speech-to-Text Voice Tutor", enabled=True, environment="Production"),
                FMGEAdminFeatureFlag(key="pacs_viewer_3d", name="3D PACS Medical Image Viewer", enabled=False, environment="Beta Testing"),
                FMGEAdminFeatureFlag(key="next_exam_prep_mode", name="NExT & NEET PG Expansion Mode", enabled=True, environment="Production"),
            ]
        )

    db.commit()
