"""
KrishiSaarthi (Farmer AGSIS) - Verified Farmer & Agricultural Welfare Scheme Knowledge Base
12 authentic Central and State agricultural schemes grounded in official .gov.in / .nic.in portals.
"""
from datetime import datetime, timezone

_VERIFIED_DATE = datetime(2026, 3, 1, tzinfo=timezone.utc)

SEED_SCHEMES = [
    # ─── 1. PM-KISAN ──────────────────────────────────────────────────────────
    {
        "id": "PM-KISAN",
        "scheme_name": "PM-KISAN Samman Nidhi (Pradhan Mantri Kisan Samman Nidhi)",
        "scheme_name_hi": "प्रधानमंत्री किसान सम्मान निधि (पीएम-किसान)",
        "scheme_name_mr": "प्रधानमंत्री किसान सन्मान निधी (पीएम-किसान)",
        "department": "Ministry of Agriculture & Farmers Welfare, Govt of India",
        "administering_authority": "Department of Agriculture & Farmers Welfare (DA&FW)",
        "category": "income_support",
        "jurisdiction": "central",
        "applicable_state": "all",
        "description": (
            "Central Sector direct income support scheme providing ₹6,000 per year to all eligible "
            "landholding farmer families across India in three equal four-monthly installments of ₹2,000 "
            "directly into Aadhaar-seeded bank accounts."
        ),
        "benefits": "₹6,000 per year (3 installments of ₹2,000 each via Direct Benefit Transfer).",
        "benefit_amount": 6000.0,
        "benefit_amount_verified": True,
        "target_beneficiaries": ["small_farmer", "marginal_farmer", "landholding_farmer"],
        "eligibility_summary": (
            "All landholding farmer families having cultivable landholding in their names "
            "(subject to exclusion criteria for institutional landholders, income tax payers, and constitutional post holders). "
            "Mandatory e-KYC and Aadhaar-seeded bank account required."
        ),
        "eligibility_rules": {
            "occupations": ["farmer", "marginal_farmer", "small_farmer", "horticulture_farmer", "fpo_member"],
            "land_ownership_types": ["owned", "joint_family"],
            "min_land_acres": 0.01,
            "special_conditions": [
                "Cultivable landholding recorded in state land records (7/12 / Khasra-Khatauni)",
                "Aadhaar e-KYC completed and bank account seeded with Aadhaar (DBT enabled)",
                "Not an institutional landholder, serving/retired Group A/B/C officer, or Income Tax payer",
            ],
            "source_reference": "pmkisan.gov.in - PM-KISAN Operational Guidelines",
        },
        "application_procedure": (
            "1. Visit the official PM-KISAN portal (pmkisan.gov.in) or nearest Common Service Centre (CSC).\n"
            "2. Click 'New Farmer Registration' and enter your Aadhaar Number, Mobile Number, and State.\n"
            "3. Enter landholding details from your 7/12 extract or Khasra/Khatauni and upload supporting land records.\n"
            "4. Complete mandatory Aadhaar e-KYC (OTP or Biometric at CSC) and verify Aadhaar-bank seeding.\n"
            "5. State Nodal Officer / Patwari verifies land records before DBT installments are released."
        ),
        "official_portal_url": "https://pmkisan.gov.in",
        "official_source_url": "https://pmkisan.gov.in",
        "source_title": "PM-KISAN Official Portal - Ministry of Agriculture & Farmers Welfare",
        "application_deadline": "Open year-round (installment cut-offs apply)",
        "deadline_verified": True,
        "required_documents": [
            {"name": "Aadhaar Card", "description": "Mandatory for e-KYC and DBT seeding", "is_mandatory": True},
            {"name": "Land Ownership Record (7/12 / Khasra-Khatauni)", "description": "Proof of cultivable landholding", "is_mandatory": True},
            {"name": "Aadhaar-Seeded Bank Passbook", "description": "DBT-enabled savings account", "is_mandatory": True},
        ],
        "optional_documents": [
            {"name": "Ration Card", "description": "For family unit verification", "is_mandatory": False},
        ],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 2. Namo Shetkari Mahasanman Nidhi (Maharashtra) ──────────────────────
    {
        "id": "MAHA-NAMO-SHETKARI",
        "scheme_name": "Namo Shetkari Mahasanman Nidhi Yojana (Maharashtra)",
        "scheme_name_hi": "नमो शेतकरी महासम्मान निधि योजना (महाराष्ट्र)",
        "scheme_name_mr": "नमो शेतकरी महासन्मान निधी योजना (महाराष्ट्र)",
        "department": "Department of Agriculture, Government of Maharashtra",
        "administering_authority": "Commissioner of Agriculture, Maharashtra",
        "category": "income_support",
        "jurisdiction": "state",
        "applicable_state": "maharashtra",
        "description": (
            "Maharashtra state government income support scheme providing an additional ₹6,000 per year "
            "to PM-KISAN beneficiary farmers in Maharashtra, bringing combined annual DBT support to ₹12,000/year."
        ),
        "benefits": "₹6,000 per year (3 installments of ₹2,000) in addition to ₹6,000 PM-KISAN support.",
        "benefit_amount": 6000.0,
        "benefit_amount_verified": True,
        "target_beneficiaries": ["maharashtra_farmer", "small_farmer", "marginal_farmer"],
        "eligibility_summary": (
            "Resident farmers of Maharashtra who are verified and active beneficiaries under PM-KISAN, "
            "with cultivable land recorded in 7/12 (Satbara) and completed Aadhaar e-KYC."
        ),
        "eligibility_rules": {
            "state": "maharashtra",
            "occupations": ["farmer", "marginal_farmer", "small_farmer", "horticulture_farmer", "fpo_member"],
            "land_ownership_types": ["owned", "joint_family"],
            "min_land_acres": 0.01,
            "special_conditions": [
                "Active PM-KISAN beneficiary in Maharashtra",
                "7/12 (Satbara) & 8A land record and Aadhaar-seeded DBT bank account",
            ],
            "source_reference": "krishi.maharashtra.gov.in - Namo Shetkari GR",
        },
        "application_procedure": (
            "1. Ensure you are registered and e-KYC verified under PM-KISAN (pmkisan.gov.in).\n"
            "2. No separate application is required if PM-KISAN data is complete and land records are updated.\n"
            "3. Verify your beneficiary status and installment details on nsmny.mahait.org or MahaDBT.\n"
            "4. If pending, contact your village Talathi or Taluka Krishi Adhikari for 7/12 & Farmer ID linkage."
        ),
        "official_portal_url": "https://nsmny.mahait.org",
        "official_source_url": "https://krishi.maharashtra.gov.in",
        "source_title": "Department of Agriculture Maharashtra - Namo Shetkari Mahasanman Nidhi",
        "application_deadline": "Automatic for verified PM-KISAN beneficiaries",
        "deadline_verified": True,
        "required_documents": [
            {"name": "PM-KISAN Registration ID", "description": "Active PM-KISAN beneficiary number", "is_mandatory": True},
            {"name": "7/12 (Satbara) & 8A Extract", "description": "Maharashtra land record", "is_mandatory": True},
            {"name": "Aadhaar Card & DBT Bank Account", "description": "e-KYC verified", "is_mandatory": True},
        ],
        "optional_documents": [],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 3. Pradhan Mantri Fasal Bima Yojana (PMFBY) ───────────────────────────
    {
        "id": "PMFBY",
        "scheme_name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "scheme_name_hi": "प्रधानमंत्री फसल बीमा योजना (PMFBY)",
        "scheme_name_mr": "प्रधानमंत्री पीक विमा योजना (PMFBY)",
        "department": "Ministry of Agriculture & Farmers Welfare, Govt of India",
        "administering_authority": "DA&FW & Empanelled Crop Insurance Companies",
        "category": "crop_insurance",
        "jurisdiction": "central",
        "applicable_state": "all",
        "description": (
            "Comprehensive crop insurance scheme protecting farmers against yield loss due to non-preventable "
            "natural risks (drought, flood, hailstorm, cyclone, unseasonal rain, pests & diseases) from pre-sowing "
            "to post-harvest stages at heavily subsidized farmer premiums."
        ),
        "benefits": (
            "Full crop loss claim coverage. Farmer premium capped at 2% for Kharif crops, 1.5% for Rabi crops, "
            "and 5% for commercial/horticultural crops (remaining actuarial premium subsidized by Centre & State)."
        ),
        "benefit_amount": None,
        "benefit_amount_verified": False,
        "target_beneficiaries": ["owner_farmer", "tenant_farmer", "sharecropper", "kcc_holder"],
        "eligibility_summary": (
            "All farmers including sharecroppers and tenant farmers growing notified crops in notified areas "
            "during Kharif or Rabi seasons. Voluntary for both loanee (KCC) and non-loanee farmers."
        ),
        "eligibility_rules": {
            "occupations": [
                "farmer", "marginal_farmer", "small_farmer",
                "tenant_farmer", "horticulture_farmer", "fpo_member"
            ],
            "land_ownership_types": ["owned", "leased_tenant", "sharecropper", "joint_family"],
            "special_conditions": [
                "Crop must be notified for the season (Kharif/Rabi) in your district/taluka",
                "Enrollment must be completed before the seasonal cut-off date",
                "For tenant/sharecropper farmers, valid lease agreement or sowing declaration required",
            ],
            "source_reference": "pmfby.gov.in - PMFBY Revised Operational Guidelines",
        },
        "application_procedure": (
            "1. Visit pmfby.gov.in, the nearest CSC, or your KCC lending bank branch before the seasonal cut-off.\n"
            "2. Register as a Farmer with Aadhaar, Bank Account, and Land/Tenancy details.\n"
            "3. Select your Season (Kharif/Rabi), District, Taluka, Village, and Notified Crop.\n"
            "4. Upload 7/12 (Khasra) & Crop Sowing Certificate (e-Pik Pahani / Patwari verification).\n"
            "5. Pay the subsidized farmer premium (2% Kharif / 1.5% Rabi) and save the Insurance Policy Receipt.\n"
            "6. In case of localized calamity, report crop loss within 72 hours via the Crop Insurance App or helpline 14447."
        ),
        "official_portal_url": "https://pmfby.gov.in",
        "official_source_url": "https://pmfby.gov.in",
        "source_title": "PMFBY Official Portal - Ministry of Agriculture & Farmers Welfare",
        "application_deadline": "Seasonal cut-off (typically July 31 for Kharif, Dec 31 for Rabi)",
        "deadline_verified": True,
        "required_documents": [
            {"name": "Aadhaar Card", "description": "Farmer identity verification", "is_mandatory": True},
            {"name": "Land Record (7/12 / Khasra) or Tenancy Agreement", "description": "Proof of cultivation", "is_mandatory": True},
            {"name": "Crop Sowing Certificate (e-Pik Pahani / Patwari)", "description": "Proof of sown crop & area", "is_mandatory": True},
            {"name": "Bank Passbook", "description": "For direct claim settlement", "is_mandatory": True},
        ],
        "optional_documents": [
            {"name": "KCC Loan Sanction Letter", "description": "If applying as loanee farmer", "is_mandatory": False},
        ],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 4. Kisan Credit Card (KCC) & Interest Subvention ─────────────────────
    {
        "id": "KCC-INTEREST-SUBVENTION",
        "scheme_name": "Kisan Credit Card (KCC) & Modified Interest Subvention Scheme",
        "scheme_name_hi": "किसान क्रेडिट कार्ड (KCC) एवं ब्याज अनुदान योजना",
        "scheme_name_mr": "किसान क्रेडिट कार्ड (KCC) आणि व्याज सवलत योजना",
        "department": "Ministry of Agriculture & Farmers Welfare / RBI / NABARD",
        "administering_authority": "Public/Private Sector Banks, RRBs & Cooperative Banks (PACS)",
        "category": "credit_subsidy",
        "jurisdiction": "central",
        "applicable_state": "all",
        "description": (
            "Provides timely, affordable short-term institutional credit to farmers for crop cultivation, "
            "post-harvest expenses, working capital for dairy/fisheries, and farm maintenance. Short-term crop "
            "loans up to ₹3 lakh carry an effective interest rate of just 4% per annum on prompt repayment."
        ),
        "benefits": (
            "Crop loan up to ₹3,00,000 at 7% p.a. with 3% Prompt Repayment Incentive (effective 4% p.a.); "
            "collateral-free loans up to ₹1.60 lakh (₹2 lakh per RBI update); RuPay KCC ATM card + accident insurance."
        ),
        "benefit_amount": 300000.0,
        "benefit_amount_verified": True,
        "target_beneficiaries": ["owner_farmer", "tenant_farmer", "dairy_farmer", "fisheries_farmer", "shg_jlg"],
        "eligibility_summary": (
            "All farmers (individual/joint cultivators), tenant farmers, oral lessees, sharecroppers, "
            "and animal husbandry / fisheries farmers aged 18 to 75 years."
        ),
        "eligibility_rules": {
            "min_age": 18,
            "max_age": 75,
            "occupations": [
                "farmer", "marginal_farmer", "small_farmer", "tenant_farmer",
                "dairy_livestock_farmer", "fisheries_farmer", "horticulture_farmer", "fpo_member"
            ],
            "land_ownership_types": ["owned", "leased_tenant", "sharecropper", "joint_family"],
            "special_conditions": [
                "Cultivation of crops or allied dairy/fisheries activity",
                "No wilful default status with existing banks",
            ],
            "source_reference": "agricoop.nic.in & rbi.org.in - KCC & MISS Guidelines",
        },
        "application_procedure": (
            "1. Visit your nearest Nationalized Bank, Regional Rural Bank (RRB), Cooperative Bank, or CSC.\n"
            "2. You can also apply online via the JanSamarth portal (jansamarth.in) under Agri-Loans -> KCC.\n"
            "3. Submit the 1-page KCC Application Form with Aadhaar, PAN, Land Records (7/12 / Khasra), and Cropping Pattern.\n"
            "4. Bank verifies landholding & credit limit based on Scale of Finance for your crops.\n"
            "5. Receive KCC RuPay card & passbook within ~14 days for complete applications."
        ),
        "official_portal_url": "https://www.jansamarth.in",
        "official_source_url": "https://agricoop.nic.in",
        "source_title": "DA&FW & JanSamarth - Kisan Credit Card & Interest Subvention",
        "application_deadline": "Open year-round",
        "deadline_verified": True,
        "required_documents": [
            {"name": "Aadhaar Card & PAN Card", "description": "KYC identity proof", "is_mandatory": True},
            {"name": "Land Record (7/12 / Khasra-Khatauni) or Lease Proof", "description": "For Scale of Finance limit", "is_mandatory": True},
            {"name": "Passport-size Photographs", "description": "2 recent photos", "is_mandatory": True},
        ],
        "optional_documents": [
            {"name": "PM-KISAN ID / Fisheries or Dairy Registration", "description": "For allied KCC", "is_mandatory": False},
        ],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 5. PM-KUSUM (Solar Pump & Solarization) ─────────────────────────────
    {
        "id": "PM-KUSUM",
        "scheme_name": "PM-KUSUM (Solar Agricultural Pumps & Feeder Solarization)",
        "scheme_name_hi": "पीएम-कुसुम योजना (सोलर कृषि पंप सब्सिडी)",
        "scheme_name_mr": "पीएम-कुसुम योजना (सौर कृषी पंप अनुदान)",
        "department": "Ministry of New and Renewable Energy (MNRE), Govt of India",
        "administering_authority": "MNRE & State Renewable Energy / DISCOM Agencies (e.g., MEDA/MSEDCL)",
        "category": "solar_energy",
        "jurisdiction": "central",
        "applicable_state": "all",
        "description": (
            "Provides heavy capital subsidy to farmers for installing standalone off-grid solar agriculture water "
            "pumps (Component B: 2 HP to 7.5 HP / 10 HP) and solarizing existing grid-connected agriculture pumps "
            "(Component C), eliminating diesel costs and daytime power interruptions."
        ),
        "benefits": (
            "Up to 60% combined Central (30%) + State (30%) subsidy on solar pump cost; "
            "up to 30% bank loan facility (farmer pays only ~10% upfront in many states; higher subsidy for SC/ST)."
        ),
        "benefit_amount": None,
        "benefit_amount_verified": False,
        "target_beneficiaries": ["farmer", "small_farmer", "marginal_farmer", "fpo_member"],
        "eligibility_summary": (
            "Individual farmers, farmer groups, or FPOs with cultivable agricultural land and a reliable water "
            "source (borewell, dug well, farm pond, or canal) who do not already have a subsidized solar pump."
        ),
        "eligibility_rules": {
            "occupations": ["farmer", "marginal_farmer", "small_farmer", "horticulture_farmer", "fpo_member"],
            "land_ownership_types": ["owned", "joint_family"],
            "min_land_acres": 0.5,
            "special_conditions": [
                "Valid agricultural land record (7/12 / Khasra) and water source availability (well/borewell/pond)",
                "No prior solar pump subsidy availed for the same survey/gat number",
            ],
            "source_reference": "pmkusum.mnre.gov.in - MNRE PM-KUSUM Guidelines",
        },
        "application_procedure": (
            "1. Visit your state's official PM-KUSUM / Solar Pump portal (e.g., pmkusum.mnre.gov.in or state DISCOM portal).\n"
            "2. Register with Aadhaar, Mobile Number, 7/12 Land Extract, and Water Source details.\n"
            "3. Select required pump capacity (e.g., 3 HP, 5 HP, 7.5 HP DC/AC) based on land size and water table.\n"
            "4. After technical feasibility verification by DISCOM/State Agency, deposit the beneficiary share.\n"
            "5. Choose an empanelled vendor for installation and geo-tagged commissioning."
        ),
        "official_portal_url": "https://pmkusum.mnre.gov.in",
        "official_source_url": "https://pmkusum.mnre.gov.in",
        "source_title": "MNRE Official PM-KUSUM Portal",
        "application_deadline": "State-wise target windows open periodically",
        "deadline_verified": False,
        "required_documents": [
            {"name": "Aadhaar Card", "description": "Applicant identity", "is_mandatory": True},
            {"name": "Land Record (7/12 / Khasra-Khatauni)", "description": "Showing agricultural land & water source", "is_mandatory": True},
            {"name": "Bank Account Passbook", "description": "Cancelled cheque / passbook copy", "is_mandatory": True},
        ],
        "optional_documents": [
            {"name": "Caste Certificate (SC/ST)", "description": "For additional state subsidy (e.g., 95% in Maharashtra)", "is_mandatory": False},
        ],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 6. PMKSY - Per Drop More Crop (Micro-Irrigation) ─────────────────────
    {
        "id": "PMKSY-PER-DROP-MORE-CROP",
        "scheme_name": "PMKSY - Per Drop More Crop (Drip & Sprinkler Micro-Irrigation)",
        "scheme_name_hi": "प्रधानमंत्री कृषि सिंचाई योजना - प्रति बूंद अधिक फसल (सूक्ष्म सिंचाई)",
        "scheme_name_mr": "पीएमकेएसवाय - प्रति थेंब अधिक पीक (ठिबक व तुषार सिंचन अनुदान)",
        "department": "Ministry of Agriculture & Farmers Welfare, Govt of India",
        "administering_authority": "Department of Agriculture & State Horticulture/Agri Departments",
        "category": "irrigation",
        "jurisdiction": "central",
        "applicable_state": "all",
        "description": (
            "Financial assistance to farmers for installing water-saving drip and sprinkler micro-irrigation "
            "systems, improving water-use efficiency, fertilizer uptake (fertigation), and crop yields by 30%–50%."
        ),
        "benefits": (
            "55% subsidy for Small & Marginal farmers and 45% subsidy for Other farmers on indicative unit costs "
            "(many states like Maharashtra provide top-up subsidies up to 75%–80% via MahaDBT)."
        ),
        "benefit_amount": None,
        "benefit_amount_verified": False,
        "target_beneficiaries": ["small_farmer", "marginal_farmer", "horticulture_farmer", "farmer"],
        "eligibility_summary": (
            "Farmers owning or leasing agricultural land (up to 5 hectares ceiling for subsidy) with an assured "
            "irrigation source (well, borewell, farm pond, canal). Aadhaar-linked bank account required."
        ),
        "eligibility_rules": {
            "occupations": ["farmer", "marginal_farmer", "small_farmer", "horticulture_farmer", "tenant_farmer"],
            "land_ownership_types": ["owned", "leased_tenant", "joint_family"],
            "max_land_acres": 12.35,  # 5 hectares = ~12.35 acres ceiling
            "special_conditions": [
                "Subsidy admissible up to maximum 5 hectares (12.35 acres) per beneficiary",
                "Permanent water source & electricity/solar pump availability",
            ],
            "source_reference": "pmksy.gov.in - Per Drop More Crop Operational Guidelines",
        },
        "application_procedure": (
            "1. Apply on your state Agriculture/Horticulture portal (e.g., mahadbt.maharashtra.gov.in in Maharashtra).\n"
            "2. Select 'Agricultural Mechanization / Micro-Irrigation (Drip or Sprinkler)' under Farmer Schemes.\n"
            "3. Upload 7/12, 8A, Aadhaar, Bank Passbook, and Quotation from a registered BIS-certified dealer.\n"
            "4. Wait for lottery/priority selection and Pre-Sanction Approval from Taluka Krishi Adhikari.\n"
            "5. Install system, upload GST invoice & geo-tagged photo; subsidy is credited via DBT after inspection."
        ),
        "official_portal_url": "https://pmksy.gov.in",
        "official_source_url": "https://pmksy.gov.in",
        "source_title": "PMKSY Official Portal - Department of Agriculture & Farmers Welfare",
        "application_deadline": "Open year-round (subject to annual state budget allocation)",
        "deadline_verified": False,
        "required_documents": [
            {"name": "Aadhaar Card", "description": "Mandatory for DBT", "is_mandatory": True},
            {"name": "7/12 & 8A Land Extract", "description": "Proof of land & water source entry", "is_mandatory": True},
            {"name": "Bank Passbook", "description": "Aadhaar-linked bank account", "is_mandatory": True},
            {"name": "Dealer Quotation", "description": "BIS-approved drip/sprinkler estimate", "is_mandatory": True},
        ],
        "optional_documents": [
            {"name": "Caste Certificate", "description": "For SC/ST priority & additional state top-up", "is_mandatory": False},
        ],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 7. SMAM - Farm Mechanization ─────────────────────────────────────────
    {
        "id": "SMAM-FARM-MECHANIZATION",
        "scheme_name": "Sub-Mission on Agricultural Mechanization (SMAM)",
        "scheme_name_hi": "कृषि यंत्रीकरण उप-मिशन (SMAM - ट्रैक्टर एवं कृषि यंत्र सब्सिडी)",
        "scheme_name_mr": "कृषी यांत्रिकीकरण उप-अभियान (ट्रॅक्टर व कृषी अवजारे अनुदान)",
        "department": "Ministry of Agriculture & Farmers Welfare, Govt of India",
        "administering_authority": "DA&FW & State Agriculture Departments",
        "category": "mechanization",
        "jurisdiction": "central",
        "applicable_state": "all",
        "description": (
            "Provides 40% to 80% financial subsidy to individual farmers, women farmers, SC/ST farmers, and FPOs "
            "for purchasing tractors, power tillers, rotavators, seed drills, sprayers, threshers, and establishing "
            "Custom Hiring Centres (CHCs)."
        ),
        "benefits": (
            "50% subsidy for SC/ST, Small & Marginal, and Women farmers (40% for others) on approved machinery; "
            "up to 80% subsidy for FPOs/Cooperatives setting up Custom Hiring Centres."
        ),
        "benefit_amount": None,
        "benefit_amount_verified": False,
        "target_beneficiaries": ["small_farmer", "marginal_farmer", "women_farmer", "sc_st_farmer", "fpo_member"],
        "eligibility_summary": (
            "Farmers with cultivable land records (7/12 / Khasra) who have not availed subsidy on the same "
            "machinery category in the previous 7–10 years. Higher subsidy rates for SC/ST, Women, and Small/Marginal farmers."
        ),
        "eligibility_rules": {
            "occupations": ["farmer", "marginal_farmer", "small_farmer", "horticulture_farmer", "fpo_member"],
            "land_ownership_types": ["owned", "joint_family"],
            "min_land_acres": 0.25,
            "special_conditions": [
                "Equipment must be purchased from an empanelled/test-report approved manufacturer",
                "For tractor subsidy, valid driving licence & minimum landholding norms may apply per state",
            ],
            "source_reference": "agrimachinery.nic.in - SMAM Operational Guidelines",
        },
        "application_procedure": (
            "1. Register on the Direct Benefit Transfer in Agriculture Mechanization portal (agrimachinery.nic.in) or state portal (e.g., MahaDBT).\n"
            "2. Select the desired agricultural implement/tractor and upload Aadhaar, 7/12, Bank Passbook, and Caste Certificate (if applicable).\n"
            "3. Upon selection/sanction letter issuance, purchase the approved machine from an authorized dealer.\n"
            "4. Upload invoice, test report, and RC/serial number for physical verification by the Agriculture Officer.\n"
            "5. Subsidy amount is transferred directly to your bank account."
        ),
        "official_portal_url": "https://agrimachinery.nic.in",
        "official_source_url": "https://agrimachinery.nic.in",
        "source_title": "DA&FW Official Agricultural Mechanization Portal (SMAM)",
        "application_deadline": "State-wise application cycles",
        "deadline_verified": False,
        "required_documents": [
            {"name": "Aadhaar Card", "description": "Identity & DBT verification", "is_mandatory": True},
            {"name": "Land Record (7/12 / Khasra-Khatauni)", "description": "Proof of cultivable land", "is_mandatory": True},
            {"name": "Bank Passbook", "description": "For DBT subsidy credit", "is_mandatory": True},
        ],
        "optional_documents": [
            {"name": "Caste Certificate", "description": "For 50% SC/ST subsidy slab", "is_mandatory": False},
            {"name": "Tractor RC / Driving Licence", "description": "For tractor-mounted implements", "is_mandatory": False},
        ],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 8. Soil Health Card (SHC) ────────────────────────────────────────────
    {
        "id": "SOIL-HEALTH-CARD",
        "scheme_name": "Soil Health Card (SHC) & Integrated Nutrient Management",
        "scheme_name_hi": "मृदा स्वास्थ्य कार्ड (Soil Health Card) योजना",
        "scheme_name_mr": "मृदा आरोग्य पत्रिका (जमीन तपासणी) योजना",
        "department": "Ministry of Agriculture & Farmers Welfare, Govt of India",
        "administering_authority": "DA&FW & State Soil Testing Laboratories",
        "category": "soil_inputs",
        "jurisdiction": "central",
        "applicable_state": "all",
        "description": (
            "Provides farmers with free scientific soil testing every 2 years covering 12 key parameters "
            "(N, P, K, S, Zn, Fe, Cu, Mn, B, pH, EC, OC) and crop-specific fertilizer & organic amendment "
            "recommendations to reduce input costs and boost soil fertility."
        ),
        "benefits": "Free soil sample collection, laboratory testing (12 parameters), and printed/digital crop-wise fertilizer advisory.",
        "benefit_amount": 0.0,
        "benefit_amount_verified": True,
        "target_beneficiaries": ["all_farmers"],
        "eligibility_summary": "All farmers across India cultivating agricultural or horticultural land.",
        "eligibility_rules": {
            "occupations": [
                "farmer", "marginal_farmer", "small_farmer", "tenant_farmer",
                "horticulture_farmer", "fpo_member"
            ],
            "special_conditions": [
                "Soil sample must be collected from the farmer's active agricultural plot",
            ],
            "source_reference": "soilhealth.dac.gov.in - Soil Health Card Portal",
        },
        "application_procedure": (
            "1. Contact your village Gram Sevak / Krishi Sahayak or nearest Krishi Vigyan Kendra (KVK).\n"
            "2. Submit a soil sample collected from 15 cm depth across your plot (or request Village Level Worker collection).\n"
            "3. Track your sample and download your Soil Health Card online at soilhealth.dac.gov.in using your mobile number or sample ID.\n"
            "4. Apply recommended NPK and micro-nutrient doses before sowing."
        ),
        "official_portal_url": "https://soilhealth.dac.gov.in",
        "official_source_url": "https://soilhealth.dac.gov.in",
        "source_title": "Soil Health Card Official Portal - DA&FW",
        "application_deadline": "Open year-round (2-year cycle)",
        "deadline_verified": True,
        "required_documents": [
            {"name": "Aadhaar Card / Mobile Number", "description": "For farmer registration", "is_mandatory": True},
            {"name": "Land Survey / Khasra Number", "description": "To tag the soil sample plot", "is_mandatory": True},
        ],
        "optional_documents": [],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 9. PM-KMY (Farmer Pension) ───────────────────────────────────────────
    {
        "id": "PM-KMY",
        "scheme_name": "Pradhan Mantri Kisan Maandhan Yojana (PM-KMY)",
        "scheme_name_hi": "प्रधानमंत्री किसान मानधन योजना (किसान पेंशन)",
        "scheme_name_mr": "प्रधानमंत्री किसान मानधन योजना (शेतकरी पेन्शन)",
        "department": "Ministry of Agriculture & Farmers Welfare, Govt of India",
        "administering_authority": "DA&FW & Life Insurance Corporation of India (LIC)",
        "category": "pension_security",
        "jurisdiction": "central",
        "applicable_state": "all",
        "description": (
            "Voluntary and contributory old-age pension scheme for Small and Marginal Farmers (SMF) aged 18–40 years, "
            "guaranteeing a minimum assured monthly pension of ₹3,000 after attaining age 60, with equal matching "
            "contribution from the Central Government."
        ),
        "benefits": "₹3,000/month assured pension after age 60 (50% family pension to spouse on subscriber's demise).",
        "benefit_amount": 36000.0,
        "benefit_amount_verified": True,
        "target_beneficiaries": ["small_farmer", "marginal_farmer"],
        "eligibility_summary": (
            "Small & Marginal Farmers aged 18 to 40 years owning cultivable land up to 2 hectares (~4.94 acres), "
            "who are not covered under NPS, ESIC, or EPFO and are not income tax payers."
        ),
        "eligibility_rules": {
            "min_age": 18,
            "max_age": 40,
            "occupations": ["farmer", "marginal_farmer", "small_farmer"],
            "max_land_acres": 4.94,  # 2 hectares
            "land_ownership_types": ["owned", "joint_family"],
            "special_conditions": [
                "Entry age must be between 18 and 40 years",
                "Cultivable landholding up to 2 hectares (4.94 acres) per state land records",
                "Monthly contribution ₹55–₹200 (matched equally by Central Govt; can be auto-deducted from PM-KISAN)",
            ],
            "source_reference": "maandhan.in - PM-KMY Scheme Guidelines",
        },
        "application_procedure": (
            "1. Visit your nearest Common Service Centre (CSC) or self-enroll at maandhan.in.\n"
            "2. Carry Aadhaar Card and Savings Bank Account / Jan Dhan account details.\n"
            "3. Village Level Entrepreneur (VLE) verifies age and landholding (up to 2 hectares) and calculates monthly contribution.\n"
            "4. Pay the first contribution and sign auto-debit mandate (PM-KISAN beneficiaries can opt for direct deduction).\n"
            "5. Download your Kisan Pension Account Number (KPAN) card."
        ),
        "official_portal_url": "https://maandhan.in",
        "official_source_url": "https://maandhan.in",
        "source_title": "PM-KMY Official Portal - Ministry of Agriculture & Farmers Welfare",
        "application_deadline": "Open year-round",
        "deadline_verified": True,
        "required_documents": [
            {"name": "Aadhaar Card", "description": "Age & identity verification", "is_mandatory": True},
            {"name": "Savings Bank / Jan Dhan Passbook", "description": "With IFSC for auto-debit", "is_mandatory": True},
            {"name": "Land Record (7/12 / Khasra-Khatauni)", "description": "Showing ≤ 2 hectares land", "is_mandatory": True},
        ],
        "optional_documents": [],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 10. Nanaji Deshmukh Krishi Sanjivani Prakalp (PoCRA) ──────────────────
    {
        "id": "MAHA-POKHARA",
        "scheme_name": "Nanaji Deshmukh Krishi Sanjivani Prakalp (PoCRA)",
        "scheme_name_hi": "नानाजी देशमुख कृषि संजीवनी प्रकल्प (PoCRA - महाराष्ट्र)",
        "scheme_name_mr": "नानाजी देशमुख कृषी संजीवनी प्रकल्प (पोकरा)",
        "department": "Department of Agriculture, Government of Maharashtra",
        "administering_authority": "PoCRA Project Management Unit, Mumbai",
        "category": "irrigation",
        "jurisdiction": "state",
        "applicable_state": "maharashtra",
        "description": (
            "World Bank-assisted climate-resilient agriculture project in Maharashtra supporting small & marginal "
            "farmers in drought-prone and salinity-affected villages with subsidies for farm ponds, drip irrigation, "
            "polyhouses, shade nets, sericulture, and seed production."
        ),
        "benefits": "Up to 75% subsidy for Small & Marginal / SC / ST / Women farmers (65% for others) on climate-resilient farm assets.",
        "benefit_amount": None,
        "benefit_amount_verified": False,
        "target_beneficiaries": ["small_farmer", "marginal_farmer", "maharashtra_farmer"],
        "eligibility_summary": (
            "Farmers residing in PoCRA-notified villages of Maharashtra (Vidarbha, Marathwada, and select districts) "
            "holding up to 5 hectares of land, with priority to Small/Marginal farmers (<2 ha), SC/ST, and Women."
        ),
        "eligibility_rules": {
            "state": "maharashtra",
            "occupations": ["farmer", "marginal_farmer", "small_farmer", "horticulture_farmer", "fpo_member"],
            "max_land_acres": 12.35,  # 5 hectares
            "land_ownership_types": ["owned", "joint_family"],
            "special_conditions": [
                "Village must be included in the notified PoCRA climate-vulnerable village list",
                "Priority to farmers with ≤ 2 hectares (4.94 acres), SC/ST, and women farmers",
            ],
            "source_reference": "mahapocra.gov.in - PoCRA Farmer Guidelines",
        },
        "application_procedure": (
            "1. Register online at dbt.mahapocra.gov.in using Aadhaar OTP.\n"
            "2. Confirm your village is covered under PoCRA and upload 7/12 & 8A extracts.\n"
            "3. Select the eligible component (Farm Pond, Drip, Shade Net, Orchard, Goat/Poultry unit, etc.).\n"
            "4. Gram Krishi Sanjivani Samiti (GKSS) approves applications at the village level.\n"
            "5. Complete work after Pre-Sanction and receive DBT after geo-tagged verification."
        ),
        "official_portal_url": "https://dbt.mahapocra.gov.in",
        "official_source_url": "https://mahapocra.gov.in",
        "source_title": "Nanaji Deshmukh Krishi Sanjivani Prakalp (PoCRA) Portal",
        "application_deadline": "Component-wise open windows",
        "deadline_verified": False,
        "required_documents": [
            {"name": "Aadhaar Card", "description": "Aadhaar OTP authentication", "is_mandatory": True},
            {"name": "7/12 & 8A Land Extract", "description": "Proof of land in PoCRA village", "is_mandatory": True},
            {"name": "Bank Passbook", "description": "DBT-enabled account", "is_mandatory": True},
        ],
        "optional_documents": [
            {"name": "Caste Certificate", "description": "For SC/ST priority & 75% subsidy", "is_mandatory": False},
        ],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 11. Birsa Munda Krishi Kranti Yojana (Maharashtra) ───────────────────
    {
        "id": "MAHA-BIRSA-MUNDA-KRISHI",
        "scheme_name": "Birsa Munda Krishi Kranti Yojana (Maharashtra)",
        "scheme_name_hi": "बिरसा मुंडा कृषि क्रांति योजना (महाराष्ट्र)",
        "scheme_name_mr": "बिरसा मुंडा कृषी क्रांती योजना (महाराष्ट्र)",
        "department": "Department of Agriculture, Government of Maharashtra",
        "administering_authority": "Zilla Parishad Agriculture Department",
        "category": "irrigation",
        "jurisdiction": "state",
        "applicable_state": "maharashtra",
        "description": (
            "Maharashtra state scheme providing up to ₹4,00,000 financial assistance to Scheduled Tribe (ST) "
            "farmers for constructing new irrigation wells, repairing old wells, farm pond plastic lining, "
            "electric/solar pump sets, and micro-irrigation pipelines."
        ),
        "benefits": "Up to ₹4,00,000 for new irrigation well; up to ₹1,00,000 for well repair; subsidies for pumps & pipelines.",
        "benefit_amount": 400000.0,
        "benefit_amount_verified": True,
        "target_beneficiaries": ["st_farmer", "maharashtra_farmer"],
        "eligibility_summary": (
            "Scheduled Tribe (ST) farmers in Maharashtra holding at least 0.40 hectare (~1 acre) to 6 hectares "
            "of agricultural land, with annual family income up to ₹1,50,000."
        ),
        "eligibility_rules": {
            "state": "maharashtra",
            "caste_categories": ["ST"],
            "occupations": ["farmer", "marginal_farmer", "small_farmer", "horticulture_farmer"],
            "min_land_acres": 1.0,
            "max_land_acres": 14.8,
            "max_annual_income": 150000,
            "land_ownership_types": ["owned", "joint_family"],
            "special_conditions": [
                "Applicant must belong to Scheduled Tribe (ST) category with valid Caste Certificate",
                "Minimum 0.40 ha (~1 acre) agricultural landholding",
            ],
            "source_reference": "mahadbt.maharashtra.gov.in - Birsa Munda Krishi Kranti GR",
        },
        "application_procedure": (
            "1. Apply online on MahaDBT Farmer Portal (mahadbt.maharashtra.gov.in) under Irrigation Schemes.\n"
            "2. Upload ST Caste Certificate, Income Certificate (≤ ₹1.5 lakh), 7/12, 8A, and Aadhaar.\n"
            "3. District/Block level Agriculture Officer conducts site & groundwater survey.\n"
            "4. Upon sanction, execute work and receive stage-wise DBT installments."
        ),
        "official_portal_url": "https://mahadbt.maharashtra.gov.in",
        "official_source_url": "https://krishi.maharashtra.gov.in",
        "source_title": "MahaDBT - Birsa Munda Krishi Kranti Yojana",
        "application_deadline": "Open year-round on MahaDBT",
        "deadline_verified": False,
        "required_documents": [
            {"name": "ST Caste Certificate", "description": "Mandatory Scheduled Tribe proof", "is_mandatory": True},
            {"name": "Income Certificate", "description": "Annual income ≤ ₹1,50,000", "is_mandatory": True},
            {"name": "7/12 & 8A Land Extract", "description": "Minimum 0.40 ha landholding", "is_mandatory": True},
            {"name": "Aadhaar Card & Bank Passbook", "description": "For DBT transfer", "is_mandatory": True},
        ],
        "optional_documents": [],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },

    # ─── 12. PKVY (Organic Farming) ───────────────────────────────────────────
    {
        "id": "PKVY-ORGANIC-FARMING",
        "scheme_name": "Paramparagat Krishi Vikas Yojana (PKVY - Organic Farming)",
        "scheme_name_hi": "परम्परागत कृषि विकास योजना (PKVY - जैविक खेती)",
        "scheme_name_mr": "परंपरागत कृषी विकास योजना (सेंद्रिय शेती अनुदान)",
        "department": "Ministry of Agriculture & Farmers Welfare, Govt of India",
        "administering_authority": "DA&FW & State Organic Farming Cells",
        "category": "soil_inputs",
        "jurisdiction": "central",
        "applicable_state": "all",
        "description": (
            "Promotes chemical-free organic farming through cluster-based adoption (20+ farmers / 20 hectares), "
            "providing financial assistance for organic inputs, vermicompost, bio-fertilizers, PGS-India certification, "
            "packaging, and direct market linkage via Jaivik Kheti portal."
        ),
        "benefits": "₹31,500 per hectare over 3 years (including ₹15,000/ha DBT directly to farmers for on-farm/off-farm organic inputs).",
        "benefit_amount": 31500.0,
        "benefit_amount_verified": True,
        "target_beneficiaries": ["farmer", "small_farmer", "marginal_farmer", "fpo_member"],
        "eligibility_summary": (
            "Individual farmers or farmer clusters (minimum 20 farmers forming a 20-hectare cluster, up to 2 ha per farmer) "
            "committing to organic cultivation for 3 years under PGS-India."
        ),
        "eligibility_rules": {
            "occupations": ["farmer", "marginal_farmer", "small_farmer", "horticulture_farmer", "fpo_member"],
            "land_ownership_types": ["owned", "leased_tenant", "joint_family"],
            "special_conditions": [
                "Participation in a local farmer cluster (20 ha) or FPO registered under PGS-India",
                "Commitment to zero synthetic chemical/pesticide use for 3 consecutive years",
            ],
            "source_reference": "pgsindia-ncof.gov.in & jaivikkheti.in - PKVY Guidelines",
        },
        "application_procedure": (
            "1. Form or join a cluster of ~20 farmers (covering 20 hectares) through your Gram Panchayat or KVK.\n"
            "2. Register the cluster with the District Agriculture Officer / Regional Council on pgsindia-ncof.gov.in.\n"
            "3. Submit Aadhaar, Land Records (7/12 / Khasra), and Bank Passbooks of cluster members.\n"
            "4. Receive DBT support for organic inputs and sell certified produce on jaivikkheti.in."
        ),
        "official_portal_url": "https://pgsindia-ncof.gov.in",
        "official_source_url": "https://jaivikkheti.in",
        "source_title": "PKVY & PGS-India Organic Farming Official Portal",
        "application_deadline": "Cluster formation cycles via State Agriculture Dept",
        "deadline_verified": False,
        "required_documents": [
            {"name": "Aadhaar Card", "description": "Cluster member KYC", "is_mandatory": True},
            {"name": "Land Record (7/12 / Khasra)", "description": "Cultivable plot details", "is_mandatory": True},
            {"name": "Bank Passbook", "description": "For DBT input assistance", "is_mandatory": True},
        ],
        "optional_documents": [
            {"name": "FPO / SHG Registration", "description": "If applying as a farmer group", "is_mandatory": False},
        ],
        "verification_status": "VERIFIED",
        "last_verified_date": _VERIFIED_DATE,
    },
]

SCHEME_LOOKUP = {s["id"]: s for s in SEED_SCHEMES}
