# Databricks notebook source
# DBTITLE 1,Header - CV Generation Pipeline
# MAGIC %md
# MAGIC # 📄 Generación de CVs Sintéticos Multiidioma
# MAGIC
# MAGIC ## Objetivo
# MAGIC Generar **80 CVs sintéticos en PDF** por defecto (20 EN, 20 ES, 20 DE, 20 FR; widget `cvs_per_language`, 125 para 500 CVs) con perfiles realistas de una empresa tecnológica/telco europea.
# MAGIC
# MAGIC ## Características
# MAGIC - **Perfiles variados**: desde junior IC1 hasta director D3
# MAGIC - **Skills realistas**: alineadas con la taxonomía ESCO/O*NET
# MAGIC - **Formatos PDF diversos**: moderno, dos columnas, europass-like, compacto, creativo
# MAGIC - **Ruido controlado** (~15%): typos, formatos inconsistentes, skills ambiguas
# MAGIC - **Destino**: `/Volumes/skills_demo/skills_empleados/cvs_raw/{lang}/`
# MAGIC
# MAGIC ## Modelo de Datos Sintético
# MAGIC
# MAGIC ```
# MAGIC SyntheticProfile:
# MAGIC ├─ identity: {name, email, phone, country, city, nationality}
# MAGIC ├─ professional: {current_role, level, department, years_exp, summary}
# MAGIC ├─ skills: [{name, level, years, context}]  (8-25 skills por perfil)
# MAGIC ├─ experience: [{company, role, start, end, description, location}]
# MAGIC ├─ education: [{institution, degree, field, year, country}]
# MAGIC ├─ certifications: [{name, issuer, year, expiry}]
# MAGIC ├─ languages: [{language, level_cefr}]
# MAGIC ├─ mobility: {willing_to_relocate, preferred_locations, remote_preference}
# MAGIC └─ aspirations: {target_role, career_goals, learning_interests}
# MAGIC ```

# COMMAND ----------

# DBTITLE 1,Install Dependencies
# MAGIC %pip install fpdf2 faker --quiet

# COMMAND ----------

# DBTITLE 1,Imports and Setup
import random
import uuid
import os
import json
from datetime import date, timedelta
from dataclasses import dataclass, field, asdict
from typing import List, Optional
from faker import Faker

# Reproducibilidad
random.seed(42)

# Faker instances por idioma
fake_en = Faker('en_GB')
fake_es = Faker('es_ES')
fake_de = Faker('de_DE')
fake_fr = Faker('fr_FR')
Faker.seed(42)

fakers = {'en': fake_en, 'es': fake_es, 'de': fake_de, 'fr': fake_fr}

print("✅ Dependencias cargadas. Faker configurado para EN, ES, DE, FR.")

# COMMAND ----------

# DBTITLE 1,Configuration - Data Pools and Archetypes
# ============================================================
# CONFIGURACIÓN: Pools de datos para generación realista
# ============================================================

# --- Arquetipos de rol por departamento y nivel ---
ROLE_ARCHETYPES = {
    "Network Engineering": {
        "roles": ["Network Engineer", "Senior Network Engineer", "Network Architect", "Principal Network Architect", "Head of Network Engineering"],
        "core_skills": ["TCP/IP", "BGP", "MPLS", "SD-WAN", "Network Security", "5G NR", "OSPF", "Cisco IOS", "Juniper Junos", "Network Automation"],
        "adjacent_skills": ["Python", "Ansible", "Terraform", "Linux", "Docker", "Monitoring", "Grafana", "Splunk"]
    },
    "Data & AI": {
        "roles": ["Data Engineer", "Senior Data Engineer", "ML Engineer", "Senior ML Engineer", "Data Scientist", "Head of Data & AI", "AI Architect"],
        "core_skills": ["Python", "SQL", "Apache Spark", "Databricks", "Machine Learning", "Deep Learning", "MLflow", "Delta Lake", "TensorFlow", "PyTorch"],
        "adjacent_skills": ["Kubernetes", "Docker", "AWS", "Azure", "Airflow", "dbt", "Kafka", "Statistics", "NLP", "Computer Vision"]
    },
    "Cloud & Infrastructure": {
        "roles": ["Cloud Engineer", "Senior Cloud Engineer", "Cloud Architect", "DevOps Engineer", "Senior DevOps Engineer", "SRE", "Head of Cloud"],
        "core_skills": ["AWS", "Azure", "GCP", "Kubernetes", "Terraform", "Docker", "CI/CD", "Linux", "Infrastructure as Code", "Helm"],
        "adjacent_skills": ["Python", "Go", "Prometheus", "Grafana", "Ansible", "GitOps", "Service Mesh", "Istio"]
    },
    "Software Engineering": {
        "roles": ["Software Engineer", "Senior Software Engineer", "Staff Engineer", "Tech Lead", "Engineering Manager", "VP Engineering"],
        "core_skills": ["Java", "Python", "JavaScript", "TypeScript", "React", "Node.js", "Microservices", "REST APIs", "SQL", "Git"],
        "adjacent_skills": ["Kubernetes", "Docker", "AWS", "GraphQL", "Redis", "PostgreSQL", "MongoDB", "Agile", "TDD"]
    },
    "Cybersecurity": {
        "roles": ["Security Analyst", "Senior Security Engineer", "Security Architect", "CISO", "Penetration Tester", "SOC Manager"],
        "core_skills": ["SIEM", "Threat Intelligence", "Incident Response", "Vulnerability Management", "Firewalls", "IAM", "Zero Trust", "NIST Framework", "ISO 27001", "Penetration Testing"],
        "adjacent_skills": ["Python", "Splunk", "Cloud Security", "Encryption", "Network Security", "SOAR", "Forensics"]
    },
    "Product & Strategy": {
        "roles": ["Product Manager", "Senior Product Manager", "Director of Product", "VP Product", "Business Analyst", "Strategy Manager"],
        "core_skills": ["Product Strategy", "Roadmap Planning", "Stakeholder Management", "Agile", "Data Analysis", "User Research", "A/B Testing", "OKRs", "Market Analysis", "Business Case Development"],
        "adjacent_skills": ["SQL", "Tableau", "Jira", "Figma", "Python", "Financial Modeling", "Design Thinking"]
    },
    "People & HR": {
        "roles": ["HR Business Partner", "Talent Acquisition Specialist", "Senior HRBP", "Head of People", "L&D Manager", "Compensation Analyst"],
        "core_skills": ["Talent Management", "Employee Relations", "Performance Management", "Succession Planning", "Compensation & Benefits", "Learning & Development", "HR Analytics", "Change Management", "Employer Branding", "Workforce Planning"],
        "adjacent_skills": ["SAP SuccessFactors", "Workday", "Power BI", "Excel", "Project Management", "Coaching"]
    }
}

# --- Niveles jerárquicos ---
JOB_LEVELS = {
    "IC1": {"years_exp_range": (0, 3), "num_skills": (6, 12), "num_jobs": (1, 2)},
    "IC2": {"years_exp_range": (2, 5), "num_skills": (8, 15), "num_jobs": (2, 3)},
    "IC3": {"years_exp_range": (4, 8), "num_skills": (10, 18), "num_jobs": (2, 4)},
    "IC4": {"years_exp_range": (6, 12), "num_skills": (12, 20), "num_jobs": (3, 5)},
    "IC5": {"years_exp_range": (10, 20), "num_skills": (15, 25), "num_jobs": (4, 7)},
    "M1": {"years_exp_range": (5, 10), "num_skills": (12, 20), "num_jobs": (3, 5)},
    "M2": {"years_exp_range": (8, 15), "num_skills": (14, 22), "num_jobs": (4, 6)},
    "M3": {"years_exp_range": (10, 18), "num_skills": (15, 22), "num_jobs": (5, 8)},
    "D1": {"years_exp_range": (12, 20), "num_skills": (12, 20), "num_jobs": (5, 9)},
    "D2": {"years_exp_range": (15, 25), "num_skills": (12, 18), "num_jobs": (6, 10)},
}

# --- Países y ciudades por idioma ---
GEO_POOLS = {
    "en": [
        ("GB", "London"), ("GB", "Manchester"), ("GB", "Edinburgh"),
        ("IE", "Dublin"), ("US", "New York"), ("US", "San Francisco"),
        ("NL", "Amsterdam"), ("SE", "Stockholm"), ("SG", "Singapore")
    ],
    "es": [
        ("ES", "Madrid"), ("ES", "Barcelona"), ("ES", "Valencia"),
        ("ES", "Sevilla"), ("ES", "Bilbao"), ("ES", "Málaga"),
        ("MX", "Ciudad de México"), ("AR", "Buenos Aires"), ("CO", "Bogotá")
    ],
    "de": [
        ("DE", "Berlin"), ("DE", "München"), ("DE", "Frankfurt"),
        ("DE", "Hamburg"), ("DE", "Köln"), ("DE", "Stuttgart"),
        ("AT", "Wien"), ("CH", "Zürich"), ("CH", "Bern")
    ],
    "fr": [
        ("FR", "Paris"), ("FR", "Lyon"), ("FR", "Toulouse"),
        ("FR", "Marseille"), ("FR", "Nantes"), ("FR", "Bordeaux"),
        ("BE", "Bruxelles"), ("CH", "Genève"), ("CA", "Montréal")
    ]
}

# --- Certificaciones por área ---
CERTIFICATIONS = {
    "Cloud & Infrastructure": ["AWS Solutions Architect Professional", "Azure Solutions Architect Expert", "GCP Professional Cloud Architect", "CKA (Certified Kubernetes Administrator)", "HashiCorp Terraform Associate", "CKAD"],
    "Data & AI": ["Databricks Certified Data Engineer Professional", "Databricks Certified ML Professional", "AWS Machine Learning Specialty", "Google Professional Data Engineer", "dbt Analytics Engineering", "Apache Spark Certification"],
    "Cybersecurity": ["CISSP", "CEH", "CompTIA Security+", "OSCP", "CISM", "ISO 27001 Lead Auditor"],
    "Network Engineering": ["CCNP", "CCIE", "JNCIP", "Nokia SRC", "CompTIA Network+", "Huawei HCIP"],
    "Software Engineering": ["Oracle Certified Java Professional", "AWS Developer Associate", "Scrum Master (PSM I)", "TOGAF", "MongoDB Certified Developer"],
    "Product & Strategy": ["Pragmatic Institute Certified", "SAFe Product Owner", "PMP", "CSPO", "Lean Six Sigma Green Belt"],
    "People & HR": ["SHRM-SCP", "CIPD Level 7", "PHR", "Talent Management Practitioner", "ICF Coach Certification"]
}

# --- Soft skills transversales ---
SOFT_SKILLS = [
    "Leadership", "Communication", "Problem Solving", "Critical Thinking",
    "Teamwork", "Adaptability", "Time Management", "Mentoring",
    "Presentation Skills", "Negotiation", "Conflict Resolution",
    "Strategic Thinking", "Decision Making", "Stakeholder Management",
    "Cross-functional Collaboration", "Project Management"
]

# --- Universidades por país ---
UNIVERSITIES = {
    "GB": ["University of Cambridge", "Imperial College London", "UCL", "University of Edinburgh", "King's College London"],
    "ES": ["Universidad Politécnica de Madrid", "Universitat Politècnica de Catalunya", "Universidad Carlos III", "Universidad de Navarra", "Universitat de Barcelona"],
    "DE": ["TU München", "RWTH Aachen", "TU Berlin", "KIT Karlsruhe", "Universität Heidelberg"],
    "FR": ["École Polytechnique", "CentraleSupélec", "INSA Lyon", "Université Paris-Saclay", "Télécom Paris"],
    "US": ["MIT", "Stanford University", "Carnegie Mellon", "UC Berkeley", "Georgia Tech"],
    "IE": ["Trinity College Dublin", "UCD", "DCU"],
    "NL": ["TU Delft", "University of Amsterdam", "Eindhoven University of Technology"],
    "SE": ["KTH Royal Institute of Technology", "Chalmers University"],
    "AT": ["TU Wien", "Universität Wien"],
    "CH": ["ETH Zürich", "EPFL", "Universität Zürich"],
    "BE": ["KU Leuven", "Université Libre de Bruxelles"],
    "MX": ["ITESM", "UNAM"],
    "AR": ["Universidad de Buenos Aires", "ITBA"],
    "CO": ["Universidad de los Andes", "Universidad Nacional de Colombia"],
    "CA": ["McGill University", "Université de Montréal"],
    "SG": ["NUS", "NTU"]
}

# --- Empresas tech/telco europeas para experiencia previa ---
COMPANIES = [
    # Fictional employers only (no real companies appear in the synthetic data)
    "Viewo Telecom", "Veltrane Systems", "Oberlund Tech", "Quorvia Networks", "Dranmar Software",
    "Ketzal Mobile", "Aldoran Bank", "Mirelle Cloud", "Tarnhold Consulting", "Sinovar Labs",
    "Brellis Analytics", "Wendover Health", "Corvana Retail", "Halden Robotics", "Pelagor Energy",
    "Nimbora Logistics", "Quillon Labs", "Ferrum Industries", "Bramble Media", "Solenne Advisory",
    "Pyre Analytics", "Glasswing Health", "Stratum Payments", "Ardent Fintech", "Ilvanor Cloud Services",
    "Kestrel Security", "Ysolde Mobility", "Tessellate Data", "Oakline Robotics", "Vantrel Systems"
]

# --- Configuración de generación ---
CONFIG = {
    "total_cvs": 50000,
    "per_language": 50,
    "noise_pct": 0.15,  # 15% con ruido
    "formats": ["modern", "two_column", "europass", "compact", "creative"],
    "format_weights": [0.30, 0.25, 0.20, 0.15, 0.10],
}

print(f"✅ Configuración cargada:")
print(f"   - {CONFIG['total_cvs']} CVs totales ({CONFIG['per_language']} por idioma)")
print(f"   - {len(ROLE_ARCHETYPES)} departamentos, {sum(len(v['roles']) for v in ROLE_ARCHETYPES.values())} roles")
print(f"   - {len(COMPANIES)} empresas de referencia")
print(f"   - {int(CONFIG['noise_pct']*100)}% con ruido controlado")
print(f"   - Formatos: {CONFIG['formats']}")

# COMMAND ----------

# DBTITLE 1,Profile Generator - Core Logic
# ============================================================
# GENERADOR DE PERFILES SINTÉTICOS
# ============================================================

@dataclass
class Experience:
    company: str
    role: str
    start_year: int
    end_year: Optional[int]  # None = current
    location: str
    description: str

@dataclass
class Education:
    institution: str
    degree: str
    field: str
    year: int
    country: str

@dataclass
class Certification:
    name: str
    issuer: str
    year: int
    expiry: Optional[int]

@dataclass
class Skill:
    name: str
    level: str  # beginner, intermediate, advanced, expert
    years: int
    context: str  # donde se usó

@dataclass
class SyntheticProfile:
    profile_id: str
    language: str
    # Identity
    full_name: str
    email: str
    phone: str
    country: str
    city: str
    # Professional
    current_role: str
    department: str
    job_level: str
    years_experience: int
    professional_summary: str
    # Collections
    skills: List[Skill] = field(default_factory=list)
    experience: List[Experience] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    certifications: List[Certification] = field(default_factory=list)
    languages_spoken: List[dict] = field(default_factory=list)
    # Mobility & Aspirations
    willing_to_relocate: bool = False
    remote_preference: str = "hybrid"  # onsite, hybrid, remote
    target_role: str = ""
    career_goals: str = ""
    # Metadata
    pdf_format: str = "modern"
    has_noise: bool = False


def generate_profile(lang: str, department: str, level: str, add_noise: bool = False) -> SyntheticProfile:
    """Genera un perfil sintético completo y creíble."""
    fake = fakers[lang]
    level_config = JOB_LEVELS[level]
    dept_config = ROLE_ARCHETYPES[department]
    
    # --- Identity ---
    country, city = random.choice(GEO_POOLS[lang])
    full_name = fake.name()
    email = f"{full_name.lower().replace(' ', '.').replace('é','e').replace('ñ','n').replace('ü','u').replace('ö','o').replace('ä','a')}@company.com"
    
    # --- Professional ---
    years_exp = random.randint(*level_config["years_exp_range"])
    # Asegurar mínimo de 1 año para evitar rangos inválidos en randint
    years_exp = max(1, years_exp)
    
    # Seleccionar rol apropiado al nivel
    if level.startswith("D"):
        role = dept_config["roles"][-1]  # Head/Director level
    elif level.startswith("M"):
        role = random.choice(dept_config["roles"][-3:-1]) if len(dept_config["roles"]) > 3 else dept_config["roles"][-1]
    elif level in ("IC4", "IC5"):
        role = random.choice(dept_config["roles"][2:4]) if len(dept_config["roles"]) > 3 else dept_config["roles"][-1]
    else:
        role = random.choice(dept_config["roles"][:3])
    
    # --- Skills ---
    num_skills = random.randint(*level_config["num_skills"])
    num_core = min(len(dept_config["core_skills"]), num_skills // 2 + 2)
    num_adjacent = min(len(dept_config["adjacent_skills"]), num_skills - num_core - 2)
    num_soft = num_skills - num_core - num_adjacent
    
    selected_core = random.sample(dept_config["core_skills"], num_core)
    selected_adjacent = random.sample(dept_config["adjacent_skills"], max(0, num_adjacent))
    selected_soft = random.sample(SOFT_SKILLS, max(2, num_soft))
    
    skills = []
    for s in selected_core:
        skill_years = min(years_exp, random.randint(1, max(2, years_exp)))
        lvl = "expert" if skill_years > 5 else "advanced" if skill_years > 3 else "intermediate"
        skills.append(Skill(name=s, level=lvl, years=skill_years, context=f"Used in {random.choice(COMPANIES)}"))
    for s in selected_adjacent:
        skill_years = random.randint(1, max(1, years_exp - 1))
        lvl = "advanced" if skill_years > 4 else "intermediate" if skill_years > 2 else "beginner"
        skills.append(Skill(name=s, level=lvl, years=skill_years, context=f"Project at {random.choice(COMPANIES)}"))
    for s in selected_soft:
        skills.append(Skill(name=s, level=random.choice(["advanced", "expert"]), years=years_exp, context="Cross-functional"))
    
    # --- Experience ---
    num_jobs = random.randint(*level_config["num_jobs"])
    experience = []
    current_year = 2026
    remaining_years = years_exp
    
    for i in range(num_jobs):
        if remaining_years <= 0:
            break
        duration = random.randint(1, min(5, remaining_years)) if i < num_jobs - 1 else remaining_years
        end_yr = None if i == 0 else current_year
        start_yr = current_year - duration
        
        exp_role = role if i == 0 else random.choice(dept_config["roles"][:max(1, len(dept_config["roles"])-i)])
        exp_company = random.choice(COMPANIES)
        exp_loc = f"{random.choice(GEO_POOLS[lang])[1]}"
        
        # Descripción en el idioma correspondiente
        desc_templates = {
            "en": f"Led initiatives in {random.choice(selected_core)} and {random.choice(selected_adjacent) if selected_adjacent else selected_core[0]}. Managed team of {random.randint(3,15)} engineers.",
            "es": f"Lidere iniciativas en {random.choice(selected_core)} y {random.choice(selected_adjacent) if selected_adjacent else selected_core[0]}. Equipo de {random.randint(3,15)} ingenieros.",
            "de": f"Leitung von Initiativen in {random.choice(selected_core)} und {random.choice(selected_adjacent) if selected_adjacent else selected_core[0]}. Team von {random.randint(3,15)} Ingenieuren.",
            "fr": f"Direction d'initiatives en {random.choice(selected_core)} et {random.choice(selected_adjacent) if selected_adjacent else selected_core[0]}. Equipe de {random.randint(3,15)} ingenieurs."
        }
        
        experience.append(Experience(
            company=exp_company, role=exp_role, start_year=start_yr,
            end_year=end_yr, location=exp_loc, description=desc_templates[lang]
        ))
        current_year = start_yr
        remaining_years -= duration
    
    # --- Education ---
    uni_country = country if country in UNIVERSITIES else random.choice(list(UNIVERSITIES.keys()))
    uni = random.choice(UNIVERSITIES[uni_country])
    degree_year = 2026 - years_exp - random.randint(0, 3)
    
    degrees = {
        "en": ("MSc" if level not in ("IC1","IC2") else "BSc", "Computer Science"),
        "es": ("Master" if level not in ("IC1","IC2") else "Grado", "Ingenieria Informatica"),
        "de": ("M.Sc." if level not in ("IC1","IC2") else "B.Sc.", "Informatik"),
        "fr": ("Master" if level not in ("IC1","IC2") else "Licence", "Informatique")
    }
    deg, fld = degrees[lang]
    education = [Education(institution=uni, degree=deg, field=fld, year=degree_year, country=uni_country)]
    
    # Añadir MBA para niveles altos
    if level in ("M2", "M3", "D1", "D2") and random.random() > 0.5:
        mba_schools = {"en": "London Business School", "es": "IE Business School", "de": "WHU Otto Beisheim", "fr": "INSEAD"}
        education.append(Education(institution=mba_schools[lang], degree="MBA", field="Business Administration", year=degree_year + random.randint(4, 8), country=country))
    
    # --- Certifications ---
    certs = []
    if department in CERTIFICATIONS and random.random() > 0.3:
        num_certs = random.randint(1, min(4, len(CERTIFICATIONS[department])))
        for cert_name in random.sample(CERTIFICATIONS[department], num_certs):
            cert_year = random.randint(2019, 2025)
            certs.append(Certification(name=cert_name, issuer=cert_name.split("(")[0].strip().split(" ")[0], year=cert_year, expiry=cert_year + 3 if random.random() > 0.5 else None))
    
    # --- Languages ---
    lang_map = {"en": "English", "es": "Spanish", "de": "German", "fr": "French"}
    languages_spoken = [{"language": lang_map[lang], "level": "C2"}]
    if lang != "en":
        languages_spoken.append({"language": "English", "level": random.choice(["B2", "C1", "C2"])})
    extra_langs = [l for l in ["English", "Spanish", "German", "French", "Portuguese", "Italian", "Dutch"] if l not in [x["language"] for x in languages_spoken]]
    if random.random() > 0.4 and extra_langs:
        languages_spoken.append({"language": random.choice(extra_langs), "level": random.choice(["A2", "B1", "B2"])})
    
    # --- Mobility & Aspirations ---
    remote_pref = random.choice(["onsite", "hybrid", "hybrid", "hybrid", "remote", "remote"])
    relocate = random.random() > 0.6
    
    aspiration_templates = {
        "en": f"Aspiring to grow into a {random.choice(dept_config['roles'][-2:])} role with focus on {random.choice(selected_core)}.",
        "es": f"Aspiro a crecer hacia un rol de {random.choice(dept_config['roles'][-2:])} con foco en {random.choice(selected_core)}.",
        "de": f"Strebe eine Position als {random.choice(dept_config['roles'][-2:])} an, mit Schwerpunkt {random.choice(selected_core)}.",
        "fr": f"J'aspire a evoluer vers un role de {random.choice(dept_config['roles'][-2:])} avec focus sur {random.choice(selected_core)}."
    }
    
    summary_templates = {
        "en": f"Experienced {role} with {years_exp}+ years in {department}. Proven track record in {', '.join(selected_core[:3])}.",
        "es": f"{role} con {years_exp}+ anos de experiencia en {department}. Trayectoria demostrada en {', '.join(selected_core[:3])}.",
        "de": f"Erfahrener {role} mit {years_exp}+ Jahren Erfahrung in {department}. Nachgewiesene Kompetenz in {', '.join(selected_core[:3])}.",
        "fr": f"{role} experimente avec {years_exp}+ ans dans {department}. Expertise demontree en {', '.join(selected_core[:3])}."
    }
    
    # --- Noise injection ---
    if add_noise:
        noise_idx = random.sample(range(len(skills)), min(3, len(skills)))
        for idx in noise_idx:
            original = skills[idx].name
            noise_type = random.choice(["typo", "abbreviation", "mixed_lang", "verbose"])
            if noise_type == "typo" and len(original) > 4:
                pos = random.randint(1, len(original)-2)
                skills[idx] = Skill(name=original[:pos] + original[pos+1] + original[pos] + original[pos+2:], level=skills[idx].level, years=skills[idx].years, context=skills[idx].context)
            elif noise_type == "abbreviation":
                abbrevs = {"Kubernetes": "K8s", "JavaScript": "JS", "TypeScript": "TS", "Machine Learning": "ML", "Artificial Intelligence": "AI", "Infrastructure as Code": "IaC", "Continuous Integration": "CI"}
                if original in abbrevs:
                    skills[idx] = Skill(name=abbrevs[original], level=skills[idx].level, years=skills[idx].years, context=skills[idx].context)
            elif noise_type == "mixed_lang":
                translations = {"Machine Learning": {"es": "Aprendizaje Automatico", "de": "Maschinelles Lernen", "fr": "Apprentissage Automatique"}, "Project Management": {"es": "Gestion de Proyectos", "de": "Projektmanagement", "fr": "Gestion de Projet"}}
                if original in translations and lang in translations[original]:
                    skills[idx] = Skill(name=translations[original][lang], level=skills[idx].level, years=skills[idx].years, context=skills[idx].context)
    
    # --- PDF Format ---
    pdf_format = random.choices(CONFIG["formats"], weights=CONFIG["format_weights"])[0]
    
    return SyntheticProfile(
        profile_id=str(uuid.uuid4()),
        language=lang,
        full_name=full_name,
        email=email,
        phone=fake.phone_number(),
        country=country,
        city=city,
        current_role=role,
        department=department,
        job_level=level,
        years_experience=years_exp,
        professional_summary=summary_templates[lang],
        skills=skills,
        experience=experience,
        education=education,
        certifications=certs,
        languages_spoken=languages_spoken,
        willing_to_relocate=relocate,
        remote_preference=remote_pref,
        target_role=random.choice(dept_config["roles"][-2:]),
        career_goals=aspiration_templates[lang],
        pdf_format=pdf_format,
        has_noise=add_noise
    )

print("Generador de perfiles definido.")

# COMMAND ----------

# DBTITLE 1,Generate All Profiles
# ============================================================
# GENERAR TODOS LOS PERFILES
# ============================================================

# Tamano del dataset: CVs por idioma (4 idiomas). Por defecto 20 -> 80 CVs (coste bajo).
# Para la demo completa usa 125 (500 CVs) con el widget cvs_per_language.
dbutils.widgets.text("cvs_per_language", "20")
CONFIG["per_language"] = int(dbutils.widgets.get("cvs_per_language"))
CONFIG["total_cvs"] = 4 * CONFIG["per_language"]

def generate_all_profiles() -> List[SyntheticProfile]:
    """Genera perfiles distribuidos equitativamente por idioma (CONFIG["per_language"] x 4)."""
    profiles = []
    languages = ["en", "es", "de", "fr"]
    departments = list(ROLE_ARCHETYPES.keys())
    levels = list(JOB_LEVELS.keys())
    
    # Distribución de niveles realista (pirámide)
    level_weights = [0.10, 0.18, 0.22, 0.15, 0.08, 0.10, 0.07, 0.05, 0.03, 0.02]
    
    for lang in languages:
        noise_count = int(CONFIG["per_language"] * CONFIG["noise_pct"])
        
        for i in range(CONFIG["per_language"]):
            dept = random.choice(departments)
            level = random.choices(levels, weights=level_weights)[0]
            add_noise = i < noise_count
            
            profile = generate_profile(lang, dept, level, add_noise)
            profiles.append(profile)
    
    return profiles

# Generar
print(f"\n\U0001f680 Generando {CONFIG['total_cvs']} perfiles sint\u00e9ticos ({CONFIG['per_language']} por idioma)...")

import time
_gen_start = time.time()
all_profiles = generate_all_profiles()
_gen_elapsed = time.time() - _gen_start

print(f"\u2705 {len(all_profiles)} perfiles generados en {_gen_elapsed:.1f}s")
print(f"\n\U0001f4ca Distribuci\u00f3n por idioma:")
for lang in ["en", "es", "de", "fr"]:
    count = sum(1 for p in all_profiles if p.language == lang)
    noisy = sum(1 for p in all_profiles if p.language == lang and p.has_noise)
    print(f"   {lang.upper()}: {count} perfiles ({noisy} con ruido)")

print(f"\n\U0001f3e2 Distribuci\u00f3n por departamento:")
for dept in ROLE_ARCHETYPES:
    count = sum(1 for p in all_profiles if p.department == dept)
    print(f"   {dept}: {count}")

print(f"\n\U0001f4c4 Distribuci\u00f3n por formato PDF:")
for fmt in CONFIG["formats"]:
    count = sum(1 for p in all_profiles if p.pdf_format == fmt)
    print(f"   {fmt}: {count}")

# COMMAND ----------

# DBTITLE 1,PDF Renderer - Multi-Format Engine
# ============================================================
# PDF RENDERER - MÚLTIPLES FORMATOS
# ============================================================
from fpdf import FPDF
import textwrap

# Nota: fpdf2 con fuentes built-in (Helvetica) solo soporta latin-1.
# Usamos separadores ASCII-safe: "|" en vez de bullet, "*" en vez de checkmark.

class CVRenderer:
    """Renderiza perfiles sinteticos a PDF en multiples formatos."""
    
    SECTION_TITLES = {
        "en": {"summary": "Professional Summary", "experience": "Work Experience", "education": "Education", "skills": "Skills", "certifications": "Certifications", "languages": "Languages", "mobility": "Mobility & Preferences", "aspirations": "Career Goals"},
        "es": {"summary": "Resumen Profesional", "experience": "Experiencia Laboral", "education": "Formacion Academica", "skills": "Competencias", "certifications": "Certificaciones", "languages": "Idiomas", "mobility": "Movilidad y Preferencias", "aspirations": "Objetivos Profesionales"},
        "de": {"summary": "Berufsprofil", "experience": "Berufserfahrung", "education": "Ausbildung", "skills": "Kenntnisse", "certifications": "Zertifizierungen", "languages": "Sprachen", "mobility": "Mobilitaet & Praeferenzen", "aspirations": "Karriereziele"},
        "fr": {"summary": "Profil Professionnel", "experience": "Experience Professionnelle", "education": "Formation", "skills": "Competences", "certifications": "Certifications", "languages": "Langues", "mobility": "Mobilite & Preferences", "aspirations": "Objectifs de Carriere"}
    }
    
    @staticmethod
    def _safe(text: str) -> str:
        """Reemplaza caracteres Unicode no-latin1 con equivalentes ASCII."""
        replacements = {
            '\u2022': '-', '\u2588': '#', '\u2713': '*', '\u2014': '-',
            '\u2192': '->', '\u251c': '|', '\u2514': '`', '\u2500': '-',
            '\u2510': '|', '\u2524': '|', '\u250c': ',', '\u00f3': 'o',
            '\u201c': '"', '\u201d': '"', '\u2018': "'", '\u2019': "'",
        }
        for k, v in replacements.items():
            text = text.replace(k, v)
        # Fallback: encode to latin-1 replacing unknowns
        try:
            text.encode('latin-1')
        except UnicodeEncodeError:
            text = text.encode('latin-1', errors='replace').decode('latin-1')
        return text
    
    def render(self, profile: SyntheticProfile) -> bytes:
        """Ruta principal: despacha al formato correcto."""
        method = getattr(self, f"_render_{profile.pdf_format}", self._render_modern)
        return method(profile)
    
    def _render_modern(self, p: SyntheticProfile) -> bytes:
        """Formato moderno: limpio, con separadores de color."""
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        titles = self.SECTION_TITLES[p.language]
        
        # Header
        pdf.set_font("Helvetica", "B", 22)
        pdf.cell(0, 12, self._safe(p.full_name), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(0, 6, self._safe(f"{p.current_role} | {p.department} | {p.city}, {p.country}"), new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 6, self._safe(f"{p.email} | {p.phone}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        
        # Separator
        pdf.set_draw_color(41, 128, 185)
        pdf.set_line_width(0.8)
        pdf.line(10, pdf.get_y() + 3, 200, pdf.get_y() + 3)
        pdf.ln(8)
        
        # Summary
        self._section_header(pdf, titles["summary"])
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 5, self._safe(p.professional_summary))
        pdf.ln(4)
        
        # Skills
        self._section_header(pdf, titles["skills"])
        pdf.set_font("Helvetica", "", 9)
        skill_text = " | ".join([f"{s.name} ({s.level})" for s in p.skills])
        pdf.multi_cell(0, 5, self._safe(skill_text))
        pdf.ln(4)
        
        # Experience
        self._section_header(pdf, titles["experience"])
        for exp in p.experience:
            pdf.set_font("Helvetica", "B", 10)
            end = "Present" if exp.end_year is None else str(exp.end_year)
            pdf.cell(0, 5, self._safe(f"{exp.role} @ {exp.company}"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "I", 9)
            pdf.cell(0, 5, self._safe(f"{exp.start_year} - {end} | {exp.location}"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9)
            pdf.multi_cell(0, 4, self._safe(exp.description))
            pdf.ln(3)
        
        # Education
        self._section_header(pdf, titles["education"])
        for edu in p.education:
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(0, 5, self._safe(f"{edu.degree} in {edu.field}"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(0, 5, self._safe(f"{edu.institution} ({edu.year})"), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
        
        # Certifications
        if p.certifications:
            self._section_header(pdf, titles["certifications"])
            pdf.set_font("Helvetica", "", 9)
            for cert in p.certifications:
                pdf.cell(0, 5, self._safe(f"- {cert.name} ({cert.year})"), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)
        
        # Languages
        self._section_header(pdf, titles["languages"])
        pdf.set_font("Helvetica", "", 9)
        lang_text = " | ".join([f"{l['language']} ({l['level']})" for l in p.languages_spoken])
        pdf.cell(0, 5, self._safe(lang_text), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)
        
        # Aspirations & Mobility
        self._section_header(pdf, titles["aspirations"])
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 5, self._safe(p.career_goals))
        pdf.ln(2)
        mobility_text = {"en": f"Remote: {p.remote_preference} | Relocation: {'Yes' if p.willing_to_relocate else 'No'}",
                         "es": f"Modalidad: {p.remote_preference} | Reubicacion: {'Si' if p.willing_to_relocate else 'No'}",
                         "de": f"Remote: {p.remote_preference} | Umzug: {'Ja' if p.willing_to_relocate else 'Nein'}",
                         "fr": f"Teletravail: {p.remote_preference} | Mobilite: {'Oui' if p.willing_to_relocate else 'Non'}"}
        pdf.cell(0, 5, self._safe(mobility_text[p.language]), new_x="LMARGIN", new_y="NEXT")
        
        return pdf.output()
    
    def _render_two_column(self, p: SyntheticProfile) -> bytes:
        """Formato dos columnas: sidebar izquierda con skills/info, derecha con experiencia."""
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        titles = self.SECTION_TITLES[p.language]
        
        # Header completo arriba
        pdf.set_font("Helvetica", "B", 20)
        pdf.cell(0, 10, self._safe(p.full_name), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 5, self._safe(f"{p.current_role} | {p.email} | {p.phone}"), new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 5, self._safe(f"{p.city}, {p.country} | {p.remote_preference}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)
        
        col_start_y = pdf.get_y()
        left_w = 65
        right_x = 80
        right_w = 120
        
        # LEFT COLUMN: Skills, Languages, Certs
        pdf.set_xy(10, col_start_y)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(left_w, 6, titles["skills"], new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 8)
        level_bars = {"expert": "#####", "advanced": "####.", "intermediate": "###..", "beginner": "##..."}
        for s in p.skills:
            if pdf.get_y() > 270:
                break
            bar = level_bars.get(s.level, "##...")
            pdf.set_x(10)
            pdf.cell(left_w, 4, self._safe(f"{s.name}: {bar}"), new_x="LMARGIN", new_y="NEXT")
        
        pdf.ln(3)
        pdf.set_x(10)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(left_w, 6, titles["languages"], new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        for l in p.languages_spoken:
            pdf.set_x(10)
            pdf.cell(left_w, 5, self._safe(f"{l['language']}: {l['level']}"), new_x="LMARGIN", new_y="NEXT")
        
        if p.certifications:
            pdf.ln(3)
            pdf.set_x(10)
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(left_w, 6, titles["certifications"], new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 8)
            for cert in p.certifications:
                pdf.set_x(10)
                pdf.cell(left_w, 4, self._safe(f"{cert.name} ({cert.year})"), new_x="LMARGIN", new_y="NEXT")
        
        # RIGHT COLUMN: Summary, Experience, Education
        pdf.set_xy(right_x, col_start_y)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(right_w, 6, titles["summary"])
        pdf.set_xy(right_x, pdf.get_y() + 6)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(right_w, 4, self._safe(p.professional_summary))
        pdf.ln(3)
        
        pdf.set_x(right_x)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(right_w, 6, titles["experience"])
        pdf.ln(6)
        
        for exp in p.experience[:4]:
            pdf.set_x(right_x)
            pdf.set_font("Helvetica", "B", 9)
            end = "Present" if exp.end_year is None else str(exp.end_year)
            pdf.cell(right_w, 5, self._safe(f"{exp.role} @ {exp.company} ({exp.start_year}-{end})"))
            pdf.ln(5)
            pdf.set_x(right_x)
            pdf.set_font("Helvetica", "", 8)
            pdf.multi_cell(right_w, 4, self._safe(exp.description))
            pdf.ln(2)
        
        pdf.set_x(right_x)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(right_w, 6, titles["education"])
        pdf.ln(6)
        for edu in p.education:
            pdf.set_x(right_x)
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(right_w, 5, self._safe(f"{edu.degree} {edu.field} - {edu.institution} ({edu.year})"))
            pdf.ln(5)
        
        return pdf.output()
    
    def _render_europass(self, p: SyntheticProfile) -> bytes:
        """Formato Europass-like: tabular, formal, exhaustivo."""
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        titles = self.SECTION_TITLES[p.language]
        
        pdf.set_font("Helvetica", "B", 14)
        europass_title = {"en": "CURRICULUM VITAE", "es": "CURRICULUM VITAE", "de": "LEBENSLAUF", "fr": "CURRICULUM VITAE"}
        pdf.cell(0, 10, europass_title[p.language], align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        europass_sub = {"en": "Europass format", "es": "Formato Europass", "de": "Europass-Format", "fr": "Format Europass"}
        pdf.cell(0, 5, europass_sub[p.language], align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(8)
        
        label_w = 50
        val_w = 130
        personal_labels = {
            "en": ["Full Name", "Address", "Telephone", "Email", "Nationality"],
            "es": ["Nombre completo", "Direccion", "Telefono", "Email", "Nacionalidad"],
            "de": ["Name", "Adresse", "Telefon", "E-Mail", "Staatsangehoerigkeit"],
            "fr": ["Nom complet", "Adresse", "Telephone", "Email", "Nationalite"]
        }
        personal_vals = [p.full_name, f"{p.city}, {p.country}", p.phone, p.email, p.country]
        
        for lbl, val in zip(personal_labels[p.language], personal_vals):
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(label_w, 5, self._safe(lbl))
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(val_w, 5, self._safe(val), new_x="LMARGIN", new_y="NEXT")
        
        pdf.ln(5)
        self._section_header(pdf, titles["experience"])
        for exp in p.experience:
            pdf.set_font("Helvetica", "B", 9)
            end = "Present" if exp.end_year is None else str(exp.end_year)
            pdf.cell(label_w, 5, self._safe(f"{exp.start_year} - {end}"))
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(val_w, 5, self._safe(f"{exp.role}, {exp.company} ({exp.location})"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_x(10 + label_w)
            pdf.set_font("Helvetica", "I", 8)
            pdf.multi_cell(val_w, 4, self._safe(exp.description))
            pdf.ln(2)
        
        self._section_header(pdf, titles["education"])
        for edu in p.education:
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(label_w, 5, str(edu.year))
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(val_w, 5, self._safe(f"{edu.degree} {edu.field}, {edu.institution}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)
        
        self._section_header(pdf, titles["skills"])
        pdf.set_font("Helvetica", "", 9)
        for s in p.skills:
            pdf.cell(0, 4, self._safe(f"- {s.name} - {s.level} ({s.years} yr)"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)
        
        self._section_header(pdf, titles["languages"])
        pdf.set_font("Helvetica", "", 9)
        for l in p.languages_spoken:
            pdf.cell(0, 5, self._safe(f"{l['language']}: {l['level']}"), new_x="LMARGIN", new_y="NEXT")
        
        return pdf.output()
    
    def _render_compact(self, p: SyntheticProfile) -> bytes:
        """Formato compacto: todo en una pagina, font peque\u00f1a."""
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=10)
        titles = self.SECTION_TITLES[p.language]
        
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 7, self._safe(p.full_name), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 8)
        pdf.cell(0, 4, self._safe(f"{p.current_role} | {p.email} | {p.phone} | {p.city}, {p.country}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)
        
        pdf.set_font("Helvetica", "I", 8)
        pdf.multi_cell(0, 3.5, self._safe(p.professional_summary))
        pdf.ln(2)
        
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(0, 4, self._safe(titles["skills"] + ":"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 7)
        pdf.multi_cell(0, 3.5, self._safe(", ".join([s.name for s in p.skills])))
        pdf.ln(2)
        
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(0, 4, self._safe(titles["experience"] + ":"), new_x="LMARGIN", new_y="NEXT")
        for exp in p.experience[:5]:
            pdf.set_font("Helvetica", "", 7)
            end = "now" if exp.end_year is None else str(exp.end_year)
            pdf.cell(0, 3.5, self._safe(f"{exp.start_year}-{end}: {exp.role} @ {exp.company}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(0, 4, self._safe(titles["education"] + ":"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 7)
        for edu in p.education:
            pdf.cell(0, 3.5, self._safe(f"{edu.degree} {edu.field}, {edu.institution} ({edu.year})"), new_x="LMARGIN", new_y="NEXT")
        
        if p.certifications:
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 8)
            pdf.cell(0, 4, self._safe(titles["certifications"] + ": "), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 7)
            pdf.cell(0, 3.5, self._safe(", ".join([c.name for c in p.certifications])), new_x="LMARGIN", new_y="NEXT")
        
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(0, 4, self._safe(titles["languages"] + ": "), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 7)
        pdf.cell(0, 3.5, self._safe(" | ".join([f"{l['language']} ({l['level']})" for l in p.languages_spoken])), new_x="LMARGIN", new_y="NEXT")
        
        return pdf.output()
    
    def _render_creative(self, p: SyntheticProfile) -> bytes:
        """Formato creativo: mas visual, con bloques de color."""
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        titles = self.SECTION_TITLES[p.language]
        
        # Header con fondo
        pdf.set_fill_color(44, 62, 80)
        pdf.rect(0, 0, 210, 40, "F")
        pdf.set_xy(10, 8)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 24)
        pdf.cell(0, 12, self._safe(p.full_name), new_x="LMARGIN", new_y="NEXT")
        pdf.set_xy(10, 22)
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 6, self._safe(f"{p.current_role} | {p.department}"))
        pdf.set_xy(10, 30)
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(0, 6, self._safe(f"{p.email} | {p.phone} | {p.city}, {p.country}"))
        
        pdf.set_text_color(0, 0, 0)
        pdf.set_xy(10, 48)
        
        # Summary
        pdf.set_font("Helvetica", "I", 10)
        pdf.multi_cell(0, 5, self._safe(p.professional_summary))
        pdf.ln(5)
        
        # Skills como tags
        self._section_header(pdf, titles["skills"])
        pdf.set_font("Helvetica", "", 9)
        x_pos = 10
        for s in p.skills:
            badge_text = f" {s.name} "
            text_width = pdf.get_string_width(self._safe(badge_text)) + 4
            if x_pos + text_width > 200:
                pdf.ln(6)
                x_pos = 10
            pdf.set_xy(x_pos, pdf.get_y())
            pdf.set_fill_color(52, 152, 219)
            pdf.set_text_color(255, 255, 255)
            pdf.cell(text_width, 5, self._safe(badge_text), fill=True)
            pdf.set_text_color(0, 0, 0)
            x_pos += text_width + 2
        pdf.ln(8)
        
        # Experience
        self._section_header(pdf, titles["experience"])
        for exp in p.experience[:4]:
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(0, 5, self._safe(exp.role), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(100, 100, 100)
            end = "Present" if exp.end_year is None else str(exp.end_year)
            pdf.cell(0, 4, self._safe(f"{exp.company} | {exp.start_year}-{end} | {exp.location}"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(0, 0, 0)
            pdf.set_font("Helvetica", "", 8)
            pdf.multi_cell(0, 4, self._safe(exp.description))
            pdf.ln(3)
        
        # Education + Certs
        self._section_header(pdf, titles["education"])
        for edu in p.education:
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(0, 5, self._safe(f"{edu.degree} {edu.field} -- {edu.institution} ({edu.year})"), new_x="LMARGIN", new_y="NEXT")
        
        if p.certifications:
            pdf.ln(3)
            self._section_header(pdf, titles["certifications"])
            pdf.set_font("Helvetica", "", 9)
            for cert in p.certifications:
                pdf.cell(0, 5, self._safe(f"* {cert.name} ({cert.year})"), new_x="LMARGIN", new_y="NEXT")
        
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 9)
        lang_str = " | ".join([f"{l['language']} {l['level']}" for l in p.languages_spoken])
        pdf.cell(0, 5, self._safe(f"{titles['languages']}: {lang_str}"), new_x="LMARGIN", new_y="NEXT")
        
        return pdf.output()
    
    def _section_header(self, pdf: FPDF, title: str):
        """Renderiza un header de seccion estandar."""
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 7, self._safe(title), new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(200, 200, 200)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(2)


renderer = CVRenderer()
print("Renderer PDF inicializado con 5 formatos: modern, two_column, europass, compact, creative")

# COMMAND ----------

# DBTITLE 1,Generate PDFs and Save to Volume
# ============================================================
# GENERAR PDFs Y GUARDAR EN VOLUME
# ============================================================
import time
from pathlib import Path

# Ruta base del Volume
VOLUME_BASE = "/Volumes/skills_demo/skills_empleados/cvs_raw"

# Crear subdirectorios por idioma
for lang in ["en", "es", "de", "fr"]:
    os.makedirs(f"{VOLUME_BASE}/{lang}", exist_ok=True)

print(f"📂 Directorios creados en {VOLUME_BASE}/[en|es|de|fr]")
print(f"🚀 Generando {len(all_profiles)} PDFs... (estimado: 1-2 min para 80)\n")

start_time = time.time()
generated_files = []
failed_files = []

for i, profile in enumerate(all_profiles):
    try:
        # Generar PDF
        pdf_bytes = renderer.render(profile)
        
        # Nombre de fichero: {uuid}_{role_slug}_{lang}.pdf
        role_slug = profile.current_role.lower().replace(" ", "_")[:30]
        file_name = f"{profile.profile_id[:8]}_{role_slug}_{profile.language}.pdf"
        file_path = f"{VOLUME_BASE}/{profile.language}/{file_name}"
        
        # Escribir en Volume
        with open(file_path, "wb") as f:
            f.write(pdf_bytes)
        
        generated_files.append({
            "profile_id": profile.profile_id,
            "file_name": file_name,
            "file_path": file_path,
            "file_size_bytes": len(pdf_bytes),
            "language": profile.language,
            "department": profile.department,
            "job_level": profile.job_level,
            "pdf_format": profile.pdf_format,
            "has_noise": profile.has_noise,
            "employee_name": profile.full_name
        })
        
        if (i + 1) % 20 == 0:
            elapsed = time.time() - start_time
            rate = (i + 1) / elapsed
            remaining = (len(all_profiles) - i - 1) / rate
            print(f"   ✓ {i+1}/{len(all_profiles)} generados ({elapsed:.0f}s, ~{remaining:.0f}s restantes)")
            
    except Exception as e:
        failed_files.append({"profile_id": profile.profile_id, "error": str(e)})

elapsed = time.time() - start_time
print(f"\n✅ Generación completada en {elapsed:.1f}s ({len(all_profiles)/elapsed:.0f} PDFs/s)")
print(f"   - Exitosos: {len(generated_files)}")
print(f"   - Fallidos: {len(failed_files)}")

if failed_files:
    print(f"\n⚠️ Primeros 5 errores:")
    for f in failed_files[:5]:
        print(f"   - {f['profile_id']}: {f['error']}")

# COMMAND ----------

# DBTITLE 1,Verify Volume Contents
# ============================================================
# VERIFICAR CONTENIDO DEL VOLUME
# ============================================================

print("📊 Contenido del Volume por idioma:\n")
total_size = 0
for lang in ["en", "es", "de", "fr"]:
    lang_path = f"{VOLUME_BASE}/{lang}"
    files = [f for f in os.listdir(lang_path) if f.endswith(".pdf")]
    sizes = [os.path.getsize(f"{lang_path}/{f}") for f in files]
    lang_size = sum(sizes)
    total_size += lang_size
    print(f"   {lang.upper()}: {len(files)} ficheros | {lang_size/1024:.0f} KB | avg {lang_size/max(1,len(files))/1024:.1f} KB/file")

print(f"\n   TOTAL: {sum(1 for _ in generated_files)} PDFs | {total_size/1024/1024:.1f} MB")

# Muestra un fichero por formato
print("\n🎨 Muestra por formato:")
for fmt in CONFIG["formats"]:
    sample = next((f for f in generated_files if f["pdf_format"] == fmt), None)
    if sample:
        print(f"   {fmt:12s} → {sample['file_name']} ({sample['file_size_bytes']/1024:.1f} KB)")

# COMMAND ----------

# DBTITLE 1,Populate cv_registry Bronze Table
# ============================================================
# POBLAR TABLA BRONZE: cv_registry
# ============================================================
from pyspark.sql import functions as F
from pyspark.sql.types import *
from datetime import datetime

# Crear DataFrame con metadata de los CVs generados
registry_data = []
for i, f_info in enumerate(generated_files):
    profile = all_profiles[i]
    registry_data.append({
        "cv_id": profile.profile_id,
        "employee_id": f"EMP-{i+1:04d}",
        "file_name": f_info["file_name"],
        "file_path": f_info["file_path"],
        "file_size_bytes": f_info["file_size_bytes"],
        "source_language": f_info["language"],
        "upload_source": random.choice(["skillsbank", "recruiter_upload", "bulk_import"]),
        "upload_timestamp": datetime.now().isoformat(),
        "processing_status": "pending",
        "_ingested_at": datetime.now().isoformat()
    })

# Crear Spark DataFrame y escribir en Delta
df_registry = spark.createDataFrame(registry_data)

# Cast tipos correctos
df_registry = df_registry \
    .withColumn("file_size_bytes", F.col("file_size_bytes").cast("long")) \
    .withColumn("upload_timestamp", F.to_timestamp("upload_timestamp")) \
    .withColumn("_ingested_at", F.to_timestamp("_ingested_at"))

# Escribir en la tabla bronze
df_registry.write.mode("overwrite").saveAsTable("skills_demo.skills_empleados.cv_registry")

print(f"✅ cv_registry poblada con {df_registry.count()} registros")
display(df_registry.groupBy("source_language", "upload_source").count().orderBy("source_language"))

# COMMAND ----------

# DBTITLE 1,Save Ground Truth JSON
# ============================================================
# GUARDAR PERFILES COMPLETOS COMO JSON (para trazabilidad)
# ============================================================
import json
from dataclasses import asdict

# Serializar perfiles a JSON para referencia futura
profiles_json_path = f"{VOLUME_BASE}/profiles_metadata.json"

# Custom serializer para dataclasses
def serialize_profile(p: SyntheticProfile) -> dict:
    d = {
        "profile_id": p.profile_id,
        "language": p.language,
        "full_name": p.full_name,
        "email": p.email,
        "phone": p.phone,
        "country": p.country,
        "city": p.city,
        "current_role": p.current_role,
        "department": p.department,
        "job_level": p.job_level,
        "years_experience": p.years_experience,
        "professional_summary": p.professional_summary,
        "skills": [{"name": s.name, "level": s.level, "years": s.years, "context": s.context} for s in p.skills],
        "experience": [{"company": e.company, "role": e.role, "start_year": e.start_year, "end_year": e.end_year, "location": e.location, "description": e.description} for e in p.experience],
        "education": [{"institution": e.institution, "degree": e.degree, "field": e.field, "year": e.year, "country": e.country} for e in p.education],
        "certifications": [{"name": c.name, "issuer": c.issuer, "year": c.year, "expiry": c.expiry} for c in p.certifications],
        "languages_spoken": p.languages_spoken,
        "willing_to_relocate": p.willing_to_relocate,
        "remote_preference": p.remote_preference,
        "target_role": p.target_role,
        "career_goals": p.career_goals,
        "pdf_format": p.pdf_format,
        "has_noise": p.has_noise
    }
    return d

all_profiles_data = [serialize_profile(p) for p in all_profiles]

with open(profiles_json_path, "w", encoding="utf-8") as f:
    json.dump(all_profiles_data, f, ensure_ascii=False, indent=2)

print(f"✅ Metadata completa guardada en: {profiles_json_path}")
print(f"   - {len(all_profiles_data)} perfiles serializados")
print(f"   - Tamaño: {os.path.getsize(profiles_json_path)/1024/1024:.1f} MB")
print(f"\n💡 Este fichero es la 'ground truth' para validar la extracción con IA.")

# COMMAND ----------

# DBTITLE 1,Preview Generated Profiles
# ============================================================
# PREVIEW: Mostrar un CV de ejemplo por formato
# ============================================================

print("\n" + "="*70)
print("PREVIEW DE PERFILES GENERADOS")
print("="*70)

hr_line = "-" * 68

for fmt in CONFIG["formats"]:
    sample = next((p for p in all_profiles if p.pdf_format == fmt), None)
    if sample:
        noise_label = "Si" if sample.has_noise else "No"
        print(f"\n+{hr_line}+")
        print(f"| Formato: {fmt:12s} | Idioma: {sample.language.upper()} | Ruido: {noise_label:3s}" + " "*25 + "|")
        print(f"+{hr_line}+")
        print(f"| {sample.full_name:66s} |")
        role_dept = f"{sample.current_role} ({sample.job_level}) - {sample.department}"
        print(f"| {role_dept:66s} |")
        loc_exp = f"{sample.city}, {sample.country} | {sample.years_experience} years exp"
        print(f"| {loc_exp:66s} |")
        skills_str = f"Skills ({len(sample.skills)}): {', '.join([s.name for s in sample.skills[:5]])}..."
        print(f"| {skills_str:66s} |")
        certs_str = ', '.join([c.name[:25] for c in sample.certifications[:2]]) or 'None'
        certs_line = f"Certs: {certs_str}"
        print(f"| {certs_line:66s} |")
        print(f"+{hr_line}+")

# COMMAND ----------

# DBTITLE 1,Recommendations for Downstream IE
# MAGIC %md
# MAGIC ## 💡 Recomendaciones para Parsing & Information Extraction
# MAGIC
# MAGIC ### Diseño de los CVs para optimizar downstream:
# MAGIC
# MAGIC 1. **Variedad de formatos** → Los 5 formatos tienen layouts distintos (columnas, tabular, creativo...) lo que fuerza al parser a manejar diversidad real.
# MAGIC
# MAGIC 2. **Ruido controlado (15%)** → Incluye:
# MAGIC    - **Typos** en nombres de skills (`Kuberneets` en vez de `Kubernetes`)
# MAGIC    - **Abreviaciones** (`K8s`, `ML`, `JS`) que deben resolverse contra la taxonomía
# MAGIC    - **Skills en idioma mezclado** (`Aprendizaje Automático` en un CV inglés)
# MAGIC    - **Formato verbose** (`Container Orchestration Platform` en vez de `Kubernetes`)
# MAGIC
# MAGIC 3. **Ground truth disponible** → El fichero `profiles_metadata.json` contiene los datos exactos que deberían extraerse, permitiendo medir precision/recall.
# MAGIC
# MAGIC ### Tips para el pipeline de extracción:
# MAGIC
# MAGIC | Reto | Solución recomendada |
# MAGIC |------|---------------------|
# MAGIC | PDFs con 2 columnas | `ai_parse_document` con layout detection |
# MAGIC | Skills en 4 idiomas | Traducir a EN primero con `ai_translate`, luego extraer |
# MAGIC | Abreviaciones/typos | Tabla `skill_synonyms_silver` + embedding similarity |
# MAGIC | Niveles inconsistentes | Prompt con enum explícito: `beginner\|intermediate\|advanced\|expert` |
# MAGIC | Certificaciones variadas | Regex + LLM fallback para nombres no estándar |
# MAGIC | Secciones sin header | Prompt que detecte contenido por contexto semántico |
# MAGIC
# MAGIC ### Evaluación del pipeline:
# MAGIC ```
# MAGIC Precision = skills_correctamente_extraídas / total_skills_extraídas
# MAGIC Recall    = skills_correctamente_extraídas / total_skills_en_ground_truth
# MAGIC F1        = 2 * (P * R) / (P + R)
# MAGIC ```
# MAGIC
# MAGIC ### Orden de procesamiento recomendado:
# MAGIC 1. `ai_parse_document` → `cv_parse_raw` (texto plano)
# MAGIC 2. `ai_query` con prompt estructurado → `cv_extraction_raw` (JSON)
# MAGIC 3. Normalizar skills contra `skill_taxonomy_silver` + `skill_synonyms_silver`
# MAGIC 4. Poblar `cv_skills_exploded` con `source = 'cv_extraction'`