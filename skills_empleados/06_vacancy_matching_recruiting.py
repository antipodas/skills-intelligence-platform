# Databricks notebook source
# DBTITLE 1,Architecture & Matching Formula
# MAGIC %md
# MAGIC # 🎯 Matching de Vacantes para Recruiting
# MAGIC
# MAGIC ## Objetivo
# MAGIC Construir un **motor de matching** que cruza vacantes internas con el pool de empleados, generando una shortlist rankeada con explicaciones narrativas del "porqué" de cada match.
# MAGIC
# MAGIC ## Modelo de Datos
# MAGIC
# MAGIC ```
# MAGIC vacancies_silver (vacantes abiertas)
# MAGIC      │
# MAGIC      ├── skills_required / skills_desired
# MAGIC      ├── location, work_mode
# MAGIC      │
# MAGIC      │    employee_preferences (movilidad + aspiraciones)
# MAGIC      │    gold_skill_confidence (skills verificadas)
# MAGIC      │    gold_employee_profile (perfil 360)
# MAGIC      │    skill_taxonomy_silver (adjacency)
# MAGIC      │
# MAGIC      └──────▼────────────────────────
# MAGIC            gold_internal_mobility_match   → Score + ranking + explicación
# MAGIC                     │
# MAGIC                     ▼
# MAGIC            gold_recruiting_shortlist      → Top-N por vacante con narrativa
# MAGIC ```
# MAGIC
# MAGIC ## Fórmula de Match Score (0-100)
# MAGIC
# MAGIC ```
# MAGIC match_score = (
# MAGIC     exact_skill_match_score   × 0.35   -- Skills requeridas cubiertas con confidence
# MAGIC   + adjacent_skill_score      × 0.10   -- Skills adyacentes que compensan gaps
# MAGIC   + learning_potential_score  × 0.10   -- Capacidad de aprendizaje rápido
# MAGIC   + profile_confidence_score  × 0.15   -- Fiabilidad general del perfil
# MAGIC   + geo_mobility_score        × 0.10   -- Compatibilidad geográfica
# MAGIC   + work_mode_score           × 0.05   -- Compatibilidad de modalidad
# MAGIC   + aspiration_alignment      × 0.15   -- Alineación con aspiraciones del candidato
# MAGIC )
# MAGIC ```
# MAGIC
# MAGIC ### Pesos justificados:
# MAGIC | Dimensión | Peso | Razón |
# MAGIC |-----------|------|-------|
# MAGIC | Exact Skill Match | 0.35 | Core: skills requeridas cubiertas y verificadas |
# MAGIC | Adjacent Skills | 0.10 | Skills cercanas facilitan ramp-up |
# MAGIC | Learning Potential | 0.10 | Historial de crecimiento rápido |
# MAGIC | Profile Confidence | 0.15 | Fiabilidad de la información |
# MAGIC | Geo Mobility | 0.10 | Disponibilidad de reubicación |
# MAGIC | Work Mode | 0.05 | Match remote/hybrid/onsite |
# MAGIC | Aspirations | 0.15 | Motivación = retención post-move |
# MAGIC
# MAGIC ### Tipos de Match:
# MAGIC | Tipo | Definición | Valor |
# MAGIC |------|-----------|-------|
# MAGIC | **Exact** | Empleado tiene la skill requerida con confidence ≥ 50 | 100% del peso |
# MAGIC | **Adjacent** | Empleado tiene una skill en el mismo L2/L3 con confidence ≥ 60 | 60% del peso |
# MAGIC | **Learning Potential** | Historial de adquirir skills rápidamente (recency alta, certs recientes) | 0-100 basado en vel. aprendizaje |
# MAGIC
# MAGIC ### Criterios de Shortlist:
# MAGIC | Tier | Score | Significado |
# MAGIC |------|-------|-------------|
# MAGIC | Top Match | ≥ 80 | Candidato ideal, iniciar proceso |
# MAGIC | Strong Fit | 65-79 | Buen candidato, evaluar en entrevista |
# MAGIC | Potential Fit | 50-64 | Requiere desarrollo, considerar con plan |
# MAGIC | Weak Fit | < 50 | No priorizar |

# COMMAND ----------

# DBTITLE 1,Set Context
# MAGIC %sql
# MAGIC USE CATALOG skills_demo;
# MAGIC USE SCHEMA skills_empleados;

# COMMAND ----------

# DBTITLE 1,Data Model Header
# MAGIC %md
# MAGIC ## Paso 1: Modelo de Datos - Preferencias del Empleado y Vacantes
# MAGIC
# MAGIC Creamos la tabla de preferencias individuales (movilidad, modalidad, aspiraciones) y poblamos vacantes realistas.

# COMMAND ----------

# DBTITLE 1,Step 1A - Create Employee Preferences Table
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- TABLA: employee_preferences
# MAGIC -- Preferencias de movilidad, modalidad y aspiraciones
# MAGIC -- ============================================================
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.employee_preferences (
# MAGIC   preference_id         STRING    COMMENT 'PK - UUID',
# MAGIC   employee_id           STRING    COMMENT 'FK a gold_employee_profile',
# MAGIC   -- Movilidad geografica
# MAGIC   current_city          STRING    COMMENT 'Ciudad actual del empleado',
# MAGIC   current_country       STRING    COMMENT 'Pais actual (ISO alpha-2)',
# MAGIC   willing_to_relocate   BOOLEAN   COMMENT 'Dispuesto a reubicarse',
# MAGIC   preferred_cities      STRING    COMMENT 'Ciudades preferidas (JSON array)',
# MAGIC   max_relocation_km     INT       COMMENT 'Radio maximo de reubicacion en km',
# MAGIC   -- Modalidad
# MAGIC   preferred_work_mode   STRING    COMMENT 'onsite | hybrid | remote | flexible',
# MAGIC   min_remote_days       INT       COMMENT 'Dias minimos de remoto por semana (0-5)',
# MAGIC   -- Aspiraciones
# MAGIC   target_roles          STRING    COMMENT 'Roles deseados (JSON array)',
# MAGIC   target_departments    STRING    COMMENT 'Departamentos de interes (JSON array)',
# MAGIC   career_direction      STRING    COMMENT 'ic_growth | management | specialist | lateral',
# MAGIC   open_to_internal_move BOOLEAN   COMMENT 'Activamente buscando movimiento interno',
# MAGIC   -- Metadata
# MAGIC   updated_at            TIMESTAMP COMMENT 'Ultima actualizacion'
# MAGIC )
# MAGIC COMMENT 'Preferencias de carrera, movilidad y modalidad declaradas por el empleado.'
# MAGIC TBLPROPERTIES ('quality' = 'silver');
# MAGIC
# MAGIC SELECT 'Table created' AS status;

# COMMAND ----------

# DBTITLE 1,Step 1B - Populate Employee Preferences
# ============================================================
# POBLAR employee_preferences con datos sinteticos
# ============================================================
import random
import uuid
import json
from datetime import datetime, timedelta
from pyspark.sql import Row

random.seed(99)

# Obtener empleados
employee_ids = [row.employee_id for row in spark.sql("""
    SELECT DISTINCT employee_id FROM skills_demo.skills_empleados.cv_registry
""").collect()]

cities_by_country = {
    'GB': ['London', 'Manchester', 'Edinburgh', 'Birmingham'],
    'ES': ['Madrid', 'Barcelona', 'Valencia', 'Sevilla'],
    'DE': ['Berlin', 'Munich', 'Frankfurt', 'Hamburg'],
    'FR': ['Paris', 'Lyon', 'Toulouse', 'Marseille']
}

all_cities = [c for cities in cities_by_country.values() for c in cities]
countries = list(cities_by_country.keys())

role_aspirations = [
    'Data Engineer', 'ML Engineer', 'Cloud Architect', 'Security Lead',
    'Engineering Manager', 'Product Manager', 'Staff Engineer',
    'Principal Engineer', 'VP Engineering', 'Tech Lead'
]

departments = ['Data & AI', 'Cloud & Infrastructure', 'Network Engineering',
               'Software Engineering', 'Cybersecurity', 'Product & Strategy', 'People & HR']

preferences = []
for emp_id in employee_ids:
    country = random.choice(countries)
    city = random.choice(cities_by_country[country])
    willing = random.random() < 0.55  # 55% dispuestos a moverse
    
    # Preferred cities (si willing)
    pref_cities = random.sample(all_cities, random.randint(1, 4)) if willing else [city]
    
    # Work mode
    work_mode = random.choices(
        ['remote', 'hybrid', 'onsite', 'flexible'],
        weights=[25, 45, 15, 15]
    )[0]
    
    # Aspiraciones
    n_targets = random.randint(1, 3)
    target_r = random.sample(role_aspirations, n_targets)
    target_d = random.sample(departments, random.randint(1, 2))
    
    preferences.append(Row(
        preference_id=str(uuid.uuid4()),
        employee_id=emp_id,
        current_city=city,
        current_country=country,
        willing_to_relocate=willing,
        preferred_cities=json.dumps(pref_cities),
        max_relocation_km=random.choice([0, 50, 100, 300, 500, 1000]) if willing else 0,
        preferred_work_mode=work_mode,
        min_remote_days=random.randint(0, 3) if work_mode in ('hybrid', 'flexible') else (5 if work_mode == 'remote' else 0),
        target_roles=json.dumps(target_r),
        target_departments=json.dumps(target_d),
        career_direction=random.choice(['ic_growth', 'management', 'specialist', 'lateral']),
        open_to_internal_move=random.random() < 0.40,  # 40% activamente buscando
        updated_at=datetime.now() - timedelta(days=random.randint(0, 180))
    ))

pref_df = spark.createDataFrame(preferences)
pref_df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("skills_demo.skills_empleados.employee_preferences")
print(f"Employee preferences: {pref_df.count()}")
print(f"  Willing to relocate: {sum(1 for p in preferences if p.willing_to_relocate)}")
print(f"  Open to internal move: {sum(1 for p in preferences if p.open_to_internal_move)}")
print(f"  Remote preference: {sum(1 for p in preferences if p.preferred_work_mode == 'remote')}")

# COMMAND ----------

# DBTITLE 1,Step 1C - Populate Vacancies
# ============================================================
# POBLAR vacancies_silver con vacantes realistas
# ============================================================
import random
import uuid
import json
from datetime import datetime, timedelta, date
from pyspark.sql import Row

random.seed(77)

vacancy_templates = [
    {
        'title': 'Senior Data Engineer',
        'department': 'Data & AI',
        'skills_required': ['SKILL-0001', 'SKILL-0005', 'SKILL-0014', 'SKILL-0015'],
        'skills_desired': ['SKILL-0016', 'SKILL-0025', 'SKILL-0033'],
        'min_confidence': 60,
        'level': 'IC4'
    },
    {
        'title': 'ML Engineer - GenAI',
        'department': 'Data & AI',
        'skills_required': ['SKILL-0001', 'SKILL-0010', 'SKILL-0013', 'SKILL-0023'],
        'skills_desired': ['SKILL-0012', 'SKILL-0017', 'SKILL-0011'],
        'min_confidence': 55,
        'level': 'IC3'
    },
    {
        'title': 'Cloud Platform Architect',
        'department': 'Cloud & Infrastructure',
        'skills_required': ['SKILL-0033', 'SKILL-0035', 'SKILL-0030', 'SKILL-0036'],
        'skills_desired': ['SKILL-0034', 'SKILL-0038', 'SKILL-0031'],
        'min_confidence': 65,
        'level': 'IC5'
    },
    {
        'title': 'Security Operations Lead',
        'department': 'Cybersecurity',
        'skills_required': ['SKILL-0050', 'SKILL-0052', 'SKILL-0051', 'SKILL-0045'],
        'skills_desired': ['SKILL-0054', 'SKILL-0055', 'SKILL-0053'],
        'min_confidence': 60,
        'level': 'IC4'
    },
    {
        'title': 'Network Automation Engineer',
        'department': 'Network Engineering',
        'skills_required': ['SKILL-0046', 'SKILL-0040', 'SKILL-0001', 'SKILL-0037'],
        'skills_desired': ['SKILL-0043', 'SKILL-0033', 'SKILL-0036'],
        'min_confidence': 55,
        'level': 'IC3'
    },
    {
        'title': 'People Analytics Manager',
        'department': 'People & HR',
        'skills_required': ['SKILL-0019', 'SKILL-0001', 'SKILL-0005', 'SKILL-0020'],
        'skills_desired': ['SKILL-0010', 'SKILL-0091', 'SKILL-0100'],
        'min_confidence': 50,
        'level': 'M1'
    },
    {
        'title': 'Full Stack Engineer',
        'department': 'Software Engineering',
        'skills_required': ['SKILL-0003', 'SKILL-0062', 'SKILL-0061', 'SKILL-0064'],
        'skills_desired': ['SKILL-0004', 'SKILL-0063', 'SKILL-0034'],
        'min_confidence': 55,
        'level': 'IC3'
    },
    {
        'title': 'Data Governance Lead',
        'department': 'Data & AI',
        'skills_required': ['SKILL-0018', 'SKILL-0005', 'SKILL-0091', 'SKILL-0015'],
        'skills_desired': ['SKILL-0080', 'SKILL-0071', 'SKILL-0019'],
        'min_confidence': 60,
        'level': 'IC4'
    },
    {
        'title': 'Product Manager - AI Platform',
        'department': 'Product & Strategy',
        'skills_required': ['SKILL-0070', 'SKILL-0071', 'SKILL-0073', 'SKILL-0091'],
        'skills_desired': ['SKILL-0013', 'SKILL-0010', 'SKILL-0072'],
        'min_confidence': 55,
        'level': 'IC4'
    },
    {
        'title': 'DevOps Engineer',
        'department': 'Cloud & Infrastructure',
        'skills_required': ['SKILL-0036', 'SKILL-0034', 'SKILL-0033', 'SKILL-0037'],
        'skills_desired': ['SKILL-0035', 'SKILL-0038', 'SKILL-0006'],
        'min_confidence': 55,
        'level': 'IC3'
    },
]

locations = ['Madrid', 'London', 'Berlin', 'Paris', 'Barcelona', 'Munich', 'Remote']
work_modes = ['hybrid', 'onsite', 'remote', 'flexible']

vacancies = []
for tmpl in vacancy_templates:
    vacancy_id = f"VAC-{uuid.uuid4().hex[:8].upper()}"
    loc = random.choice(locations)
    mode = random.choice(work_modes) if loc != 'Remote' else 'remote'
    
    vacancies.append(Row(
        vacancy_id=vacancy_id,
        vacancy_title=tmpl['title'],
        department=tmpl['department'],
        job_level=tmpl['level'],
        skills_required=json.dumps(tmpl['skills_required']),
        skills_desired=json.dumps(tmpl['skills_desired']),
        min_skill_confidence=tmpl['min_confidence'],
        location=loc,
        country=({'Madrid': 'ES', 'Barcelona': 'ES', 'London': 'GB', 
                  'Berlin': 'DE', 'Munich': 'DE', 'Paris': 'FR', 'Remote': 'XX'}[loc]),
        work_mode=mode,
        hiring_manager_id=random.choice(employee_ids[:20]),
        status='open',
        priority=random.choice(['high', 'medium', 'low']),
        opened_at=datetime.now() - timedelta(days=random.randint(5, 60)),
        target_fill_date=date.today() + timedelta(days=random.randint(30, 90)),
        max_candidates_shortlist=random.choice([5, 8, 10])
    ))

vac_df = spark.createDataFrame(vacancies)
vac_df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("skills_demo.skills_empleados.vacancies_silver")
print(f"Vacancies created: {vac_df.count()}")
display(vac_df.select('vacancy_id', 'vacancy_title', 'department', 'location', 'work_mode', 'priority'))

# COMMAND ----------

# DBTITLE 1,Matching Engine Header
# MAGIC %md
# MAGIC ## Paso 2: Motor de Matching - Score Compuesto
# MAGIC
# MAGIC Calcula el match score entre cada vacante y cada candidato interno potencial, con desglose explicable por dimensión.

# COMMAND ----------

# DBTITLE 1,Step 2 - Calculate Match Score (gold_internal_mobility_match)
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD_INTERNAL_MOBILITY_MATCH: Matching vacantes <> empleados
# MAGIC -- ============================================================
# MAGIC -- Motor de scoring multi-dimensional con explicabilidad.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.gold_internal_mobility_match AS
# MAGIC
# MAGIC WITH 
# MAGIC -- Explotar skills requeridas y deseadas de cada vacante
# MAGIC vacancy_skills AS (
# MAGIC   SELECT
# MAGIC     v.vacancy_id,
# MAGIC     v.vacancy_title,
# MAGIC     v.department AS vacancy_department,
# MAGIC     v.job_level,
# MAGIC     v.location AS vacancy_location,
# MAGIC     v.country AS vacancy_country,
# MAGIC     v.work_mode AS vacancy_work_mode,
# MAGIC     v.min_skill_confidence,
# MAGIC     v.max_candidates_shortlist,
# MAGIC     v.priority,
# MAGIC     EXPLODE(FROM_JSON(v.skills_required, 'ARRAY<STRING>')) AS skill_id,
# MAGIC     'required' AS skill_importance
# MAGIC   FROM skills_demo.skills_empleados.vacancies_silver v
# MAGIC   WHERE v.status = 'open'
# MAGIC   
# MAGIC   UNION ALL
# MAGIC   
# MAGIC   SELECT
# MAGIC     v.vacancy_id,
# MAGIC     v.vacancy_title,
# MAGIC     v.department,
# MAGIC     v.job_level,
# MAGIC     v.location,
# MAGIC     v.country,
# MAGIC     v.work_mode,
# MAGIC     v.min_skill_confidence,
# MAGIC     v.max_candidates_shortlist,
# MAGIC     v.priority,
# MAGIC     EXPLODE(FROM_JSON(v.skills_desired, 'ARRAY<STRING>')) AS skill_id,
# MAGIC     'desired' AS skill_importance
# MAGIC   FROM skills_demo.skills_empleados.vacancies_silver v
# MAGIC   WHERE v.status = 'open'
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 1: EXACT SKILL MATCH (0-100) ==========
# MAGIC -- Para cada (vacante, empleado): % de skills requeridas cubiertas con confidence
# MAGIC exact_match AS (
# MAGIC   SELECT
# MAGIC     vs.vacancy_id,
# MAGIC     gc.employee_id,
# MAGIC     -- Skills requeridas cubiertas (confidence >= min threshold)
# MAGIC     SUM(CASE 
# MAGIC       WHEN vs.skill_importance = 'required' AND gc.confidence_score >= vs.min_skill_confidence 
# MAGIC       THEN 1 ELSE 0 
# MAGIC     END) AS required_matched,
# MAGIC     SUM(CASE WHEN vs.skill_importance = 'required' THEN 1 ELSE 0 END) AS required_total,
# MAGIC     -- Skills deseadas cubiertas (bonus)
# MAGIC     SUM(CASE 
# MAGIC       WHEN vs.skill_importance = 'desired' AND gc.confidence_score >= 40 
# MAGIC       THEN 1 ELSE 0 
# MAGIC     END) AS desired_matched,
# MAGIC     SUM(CASE WHEN vs.skill_importance = 'desired' THEN 1 ELSE 0 END) AS desired_total,
# MAGIC     -- Confidence promedio de las skills matched
# MAGIC     AVG(CASE WHEN gc.confidence_score >= vs.min_skill_confidence THEN gc.confidence_score END) AS avg_matched_confidence,
# MAGIC     -- Lista de skills que matchean
# MAGIC     CONCAT_WS(', ', COLLECT_LIST(
# MAGIC       CASE WHEN vs.skill_importance = 'required' AND gc.confidence_score >= vs.min_skill_confidence
# MAGIC         THEN gc.skill_name_en END
# MAGIC     )) AS skills_matched_list,
# MAGIC     -- Lista de skills gap
# MAGIC     CONCAT_WS(', ', COLLECT_LIST(
# MAGIC       CASE WHEN vs.skill_importance = 'required' AND (gc.confidence_score IS NULL OR gc.confidence_score < vs.min_skill_confidence)
# MAGIC         THEN t.skill_name_en END
# MAGIC     )) AS skills_gap_list
# MAGIC   FROM vacancy_skills vs
# MAGIC   LEFT JOIN skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC     ON vs.skill_id = gc.skill_canonical_id
# MAGIC   LEFT JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC     ON vs.skill_id = t.skill_canonical_id
# MAGIC   GROUP BY vs.vacancy_id, gc.employee_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 2: ADJACENT SKILL MATCH (0-100) ==========
# MAGIC -- Skills en la misma categoria L2 que compensan gaps
# MAGIC adjacent_match AS (
# MAGIC   SELECT
# MAGIC     vs.vacancy_id,
# MAGIC     gc.employee_id,
# MAGIC     COUNT(DISTINCT gc.skill_canonical_id) AS adjacent_skills_count,
# MAGIC     AVG(gc.confidence_score) AS avg_adjacent_confidence
# MAGIC   FROM vacancy_skills vs
# MAGIC   JOIN skills_demo.skills_empleados.skill_taxonomy_silver t_req
# MAGIC     ON vs.skill_id = t_req.skill_canonical_id
# MAGIC   JOIN skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC     ON gc.category_l2 = t_req.category_l2
# MAGIC     AND gc.skill_canonical_id != vs.skill_id
# MAGIC     AND gc.confidence_score >= 60
# MAGIC   WHERE vs.skill_importance = 'required'
# MAGIC   GROUP BY vs.vacancy_id, gc.employee_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 3: LEARNING POTENTIAL (0-100) ==========
# MAGIC -- Basado en: certs recientes + diversidad de skills + growth trajectory
# MAGIC learning_potential AS (
# MAGIC   SELECT
# MAGIC     gc.employee_id,
# MAGIC     -- Certificaciones en el ultimo anio = aprendizaje activo
# MAGIC     LEAST(30, COALESCE(cert.recent_certs, 0) * 15) +
# MAGIC     -- Diversidad de categorias = versatilidad
# MAGIC     LEAST(30, COUNT(DISTINCT gc.category_l2) * 6) +
# MAGIC     -- Skills con recency alta = aprendizaje continuo
# MAGIC     LEAST(40, SUM(CASE WHEN gc.recency_score >= 80 THEN 1 ELSE 0 END) * 8)
# MAGIC     AS learning_potential_score
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC   LEFT JOIN (
# MAGIC     SELECT employee_id, COUNT(*) AS recent_certs
# MAGIC     FROM skills_demo.skills_empleados.skill_certifications
# MAGIC     WHERE issue_date >= DATEADD(YEAR, -1, current_date())
# MAGIC     GROUP BY employee_id
# MAGIC   ) cert ON gc.employee_id = cert.employee_id
# MAGIC   GROUP BY gc.employee_id, cert.recent_certs
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 4: PROFILE CONFIDENCE (0-100) ==========
# MAGIC profile_conf AS (
# MAGIC   SELECT employee_id,
# MAGIC     ROUND(AVG(confidence_score), 1) AS profile_confidence_score
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC   GROUP BY employee_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 5: GEO MOBILITY (0-100) ==========
# MAGIC geo_score AS (
# MAGIC   SELECT
# MAGIC     p.employee_id,
# MAGIC     v.vacancy_id,
# MAGIC     CASE
# MAGIC       -- Remote vacancy = siempre compatible
# MAGIC       WHEN v.location = 'Remote' THEN 100
# MAGIC       -- Misma ciudad = perfecto
# MAGIC       WHEN p.current_city = v.location THEN 100
# MAGIC       -- Mismo pais y dispuesto a moverse
# MAGIC       WHEN p.current_country = v.country AND p.willing_to_relocate THEN 85
# MAGIC       -- Diferente pais pero dispuesto + la ciudad esta en preferidas
# MAGIC       WHEN p.willing_to_relocate AND p.preferred_cities LIKE CONCAT('%', v.location, '%') THEN 80
# MAGIC       -- Dispuesto a moverse pero ciudad no en preferidas
# MAGIC       WHEN p.willing_to_relocate THEN 60
# MAGIC       -- No dispuesto pero mismo pais
# MAGIC       WHEN p.current_country = v.country THEN 40
# MAGIC       -- No dispuesto, diferente pais
# MAGIC       ELSE 10
# MAGIC     END AS geo_mobility_score
# MAGIC   FROM skills_demo.skills_empleados.employee_preferences p
# MAGIC   CROSS JOIN skills_demo.skills_empleados.vacancies_silver v
# MAGIC   WHERE v.status = 'open'
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 6: WORK MODE (0-100) ==========
# MAGIC work_mode_score AS (
# MAGIC   SELECT
# MAGIC     p.employee_id,
# MAGIC     v.vacancy_id,
# MAGIC     CASE
# MAGIC       -- Match exacto
# MAGIC       WHEN p.preferred_work_mode = v.work_mode THEN 100
# MAGIC       -- Flexible siempre ok
# MAGIC       WHEN p.preferred_work_mode = 'flexible' OR v.work_mode = 'flexible' THEN 90
# MAGIC       -- Hybrid es compatible con la mayoria
# MAGIC       WHEN (p.preferred_work_mode = 'hybrid' AND v.work_mode IN ('onsite', 'remote'))
# MAGIC         OR (v.work_mode = 'hybrid' AND p.preferred_work_mode IN ('onsite', 'remote')) THEN 70
# MAGIC       -- Remote person para onsite role = baja compatibilidad
# MAGIC       WHEN p.preferred_work_mode = 'remote' AND v.work_mode = 'onsite' THEN 20
# MAGIC       WHEN p.preferred_work_mode = 'onsite' AND v.work_mode = 'remote' THEN 30
# MAGIC       ELSE 50
# MAGIC     END AS work_mode_match_score
# MAGIC   FROM skills_demo.skills_empleados.employee_preferences p
# MAGIC   CROSS JOIN skills_demo.skills_empleados.vacancies_silver v
# MAGIC   WHERE v.status = 'open'
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 7: ASPIRATION ALIGNMENT (0-100) ==========
# MAGIC aspiration_score AS (
# MAGIC   SELECT
# MAGIC     p.employee_id,
# MAGIC     v.vacancy_id,
# MAGIC     CASE
# MAGIC       -- Titulo del rol en target_roles
# MAGIC       WHEN p.target_roles LIKE CONCAT('%', v.vacancy_title, '%') THEN 100
# MAGIC       -- Departamento en target_departments
# MAGIC       WHEN p.target_departments LIKE CONCAT('%', v.department, '%') THEN 80
# MAGIC       -- Activamente buscando movimiento
# MAGIC       WHEN p.open_to_internal_move = TRUE THEN 60
# MAGIC       -- Career direction alineada con el nivel
# MAGIC       WHEN p.career_direction = 'management' AND v.job_level LIKE 'M%' THEN 75
# MAGIC       WHEN p.career_direction = 'ic_growth' AND v.job_level IN ('IC4', 'IC5') THEN 70
# MAGIC       -- No busca activamente
# MAGIC       ELSE 25
# MAGIC     END AS aspiration_alignment_score
# MAGIC   FROM skills_demo.skills_empleados.employee_preferences p
# MAGIC   CROSS JOIN skills_demo.skills_empleados.vacancies_silver v
# MAGIC   WHERE v.status = 'open'
# MAGIC )
# MAGIC
# MAGIC -- ========== COMBINAR: MATCH SCORE FINAL ==========
# MAGIC SELECT
# MAGIC   uuid() AS match_id,
# MAGIC   em.vacancy_id,
# MAGIC   vs_info.vacancy_title,
# MAGIC   vs_info.vacancy_department,
# MAGIC   vs_info.job_level,
# MAGIC   vs_info.vacancy_location,
# MAGIC   em.employee_id,
# MAGIC   
# MAGIC   -- Sub-scores individuales
# MAGIC   ROUND(CASE WHEN em.required_total > 0 
# MAGIC     THEN (em.required_matched * 80.0 / em.required_total) + (COALESCE(em.desired_matched, 0) * 20.0 / GREATEST(em.desired_total, 1))
# MAGIC     ELSE 0 END, 1) AS exact_skill_match_score,
# MAGIC   ROUND(LEAST(100, COALESCE(am.adjacent_skills_count, 0) * 20), 1) AS adjacent_skill_score,
# MAGIC   ROUND(COALESCE(lp.learning_potential_score, 30), 1) AS learning_potential_score,
# MAGIC   ROUND(COALESCE(pc.profile_confidence_score, 30), 1) AS profile_confidence_score,
# MAGIC   ROUND(COALESCE(gs.geo_mobility_score, 50), 1) AS geo_mobility_score,
# MAGIC   ROUND(COALESCE(wm.work_mode_match_score, 50), 1) AS work_mode_score,
# MAGIC   ROUND(COALESCE(asp.aspiration_alignment_score, 25), 1) AS aspiration_alignment_score,
# MAGIC   
# MAGIC   -- FORMULA COMPUESTA
# MAGIC   ROUND(
# MAGIC     (CASE WHEN em.required_total > 0 
# MAGIC       THEN (em.required_matched * 80.0 / em.required_total) + (COALESCE(em.desired_matched, 0) * 20.0 / GREATEST(em.desired_total, 1))
# MAGIC       ELSE 0 END) * 0.35 +
# MAGIC     LEAST(100, COALESCE(am.adjacent_skills_count, 0) * 20) * 0.10 +
# MAGIC     COALESCE(lp.learning_potential_score, 30) * 0.10 +
# MAGIC     COALESCE(pc.profile_confidence_score, 30) * 0.15 +
# MAGIC     COALESCE(gs.geo_mobility_score, 50) * 0.10 +
# MAGIC     COALESCE(wm.work_mode_match_score, 50) * 0.05 +
# MAGIC     COALESCE(asp.aspiration_alignment_score, 25) * 0.15
# MAGIC   , 1) AS overall_fit_score,
# MAGIC   
# MAGIC   -- Tier de match
# MAGIC   CASE
# MAGIC     WHEN ROUND(
# MAGIC       (CASE WHEN em.required_total > 0 
# MAGIC         THEN (em.required_matched * 80.0 / em.required_total) + (COALESCE(em.desired_matched, 0) * 20.0 / GREATEST(em.desired_total, 1))
# MAGIC         ELSE 0 END) * 0.35 +
# MAGIC       LEAST(100, COALESCE(am.adjacent_skills_count, 0) * 20) * 0.10 +
# MAGIC       COALESCE(lp.learning_potential_score, 30) * 0.10 +
# MAGIC       COALESCE(pc.profile_confidence_score, 30) * 0.15 +
# MAGIC       COALESCE(gs.geo_mobility_score, 50) * 0.10 +
# MAGIC       COALESCE(wm.work_mode_match_score, 50) * 0.05 +
# MAGIC       COALESCE(asp.aspiration_alignment_score, 25) * 0.15
# MAGIC     , 1) >= 80 THEN 'Top Match'
# MAGIC     WHEN ROUND(
# MAGIC       (CASE WHEN em.required_total > 0 
# MAGIC         THEN (em.required_matched * 80.0 / em.required_total) + (COALESCE(em.desired_matched, 0) * 20.0 / GREATEST(em.desired_total, 1))
# MAGIC         ELSE 0 END) * 0.35 +
# MAGIC       LEAST(100, COALESCE(am.adjacent_skills_count, 0) * 20) * 0.10 +
# MAGIC       COALESCE(lp.learning_potential_score, 30) * 0.10 +
# MAGIC       COALESCE(pc.profile_confidence_score, 30) * 0.15 +
# MAGIC       COALESCE(gs.geo_mobility_score, 50) * 0.10 +
# MAGIC       COALESCE(wm.work_mode_match_score, 50) * 0.05 +
# MAGIC       COALESCE(asp.aspiration_alignment_score, 25) * 0.15
# MAGIC     , 1) >= 65 THEN 'Strong Fit'
# MAGIC     WHEN ROUND(
# MAGIC       (CASE WHEN em.required_total > 0 
# MAGIC         THEN (em.required_matched * 80.0 / em.required_total) + (COALESCE(em.desired_matched, 0) * 20.0 / GREATEST(em.desired_total, 1))
# MAGIC         ELSE 0 END) * 0.35 +
# MAGIC       LEAST(100, COALESCE(am.adjacent_skills_count, 0) * 20) * 0.10 +
# MAGIC       COALESCE(lp.learning_potential_score, 30) * 0.10 +
# MAGIC       COALESCE(pc.profile_confidence_score, 30) * 0.15 +
# MAGIC       COALESCE(gs.geo_mobility_score, 50) * 0.10 +
# MAGIC       COALESCE(wm.work_mode_match_score, 50) * 0.05 +
# MAGIC       COALESCE(asp.aspiration_alignment_score, 25) * 0.15
# MAGIC     , 1) >= 50 THEN 'Potential Fit'
# MAGIC     ELSE 'Weak Fit'
# MAGIC   END AS match_tier,
# MAGIC   
# MAGIC   -- Metadata de skills
# MAGIC   em.required_matched,
# MAGIC   em.required_total,
# MAGIC   em.desired_matched,
# MAGIC   em.desired_total,
# MAGIC   em.skills_matched_list,
# MAGIC   em.skills_gap_list,
# MAGIC   COALESCE(am.adjacent_skills_count, 0) AS adjacent_skills_count,
# MAGIC   
# MAGIC   -- Ranking por vacante
# MAGIC   ROW_NUMBER() OVER (
# MAGIC     PARTITION BY em.vacancy_id 
# MAGIC     ORDER BY (
# MAGIC       (CASE WHEN em.required_total > 0 
# MAGIC         THEN (em.required_matched * 80.0 / em.required_total) + (COALESCE(em.desired_matched, 0) * 20.0 / GREATEST(em.desired_total, 1))
# MAGIC         ELSE 0 END) * 0.35 +
# MAGIC       LEAST(100, COALESCE(am.adjacent_skills_count, 0) * 20) * 0.10 +
# MAGIC       COALESCE(lp.learning_potential_score, 30) * 0.10 +
# MAGIC       COALESCE(pc.profile_confidence_score, 30) * 0.15 +
# MAGIC       COALESCE(gs.geo_mobility_score, 50) * 0.10 +
# MAGIC       COALESCE(wm.work_mode_match_score, 50) * 0.05 +
# MAGIC       COALESCE(asp.aspiration_alignment_score, 25) * 0.15
# MAGIC     ) DESC
# MAGIC   ) AS rank_position,
# MAGIC   
# MAGIC   current_timestamp() AS calculated_at
# MAGIC
# MAGIC FROM exact_match em
# MAGIC JOIN (
# MAGIC   SELECT DISTINCT vacancy_id, vacancy_title, vacancy_department, job_level, 
# MAGIC          vacancy_location
# MAGIC   FROM vacancy_skills
# MAGIC ) vs_info ON em.vacancy_id = vs_info.vacancy_id
# MAGIC LEFT JOIN adjacent_match am ON em.vacancy_id = am.vacancy_id AND em.employee_id = am.employee_id
# MAGIC LEFT JOIN learning_potential lp ON em.employee_id = lp.employee_id
# MAGIC LEFT JOIN profile_conf pc ON em.employee_id = pc.employee_id
# MAGIC LEFT JOIN geo_score gs ON em.employee_id = gs.employee_id AND em.vacancy_id = gs.vacancy_id
# MAGIC LEFT JOIN work_mode_score wm ON em.employee_id = wm.employee_id AND em.vacancy_id = wm.vacancy_id
# MAGIC LEFT JOIN aspiration_score asp ON em.employee_id = asp.employee_id AND em.vacancy_id = asp.vacancy_id
# MAGIC WHERE em.employee_id IS NOT NULL;

# COMMAND ----------

# DBTITLE 1,Step 2 - Validate Match Distribution
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- VALIDAR: Distribucion de match tiers
# MAGIC -- ============================================================
# MAGIC SELECT 
# MAGIC   match_tier,
# MAGIC   COUNT(*) AS total_matches,
# MAGIC   COUNT(DISTINCT vacancy_id) AS vacancies,
# MAGIC   COUNT(DISTINCT employee_id) AS candidates,
# MAGIC   ROUND(AVG(overall_fit_score), 1) AS avg_score,
# MAGIC   ROUND(AVG(exact_skill_match_score), 1) AS avg_skill_match,
# MAGIC   ROUND(AVG(aspiration_alignment_score), 1) AS avg_aspiration
# MAGIC FROM skills_demo.skills_empleados.gold_internal_mobility_match
# MAGIC GROUP BY match_tier
# MAGIC ORDER BY avg_score DESC;

# COMMAND ----------

# DBTITLE 1,Shortlist Header
# MAGIC %md
# MAGIC ## Paso 3: Shortlist con Narrativa Explicativa
# MAGIC
# MAGIC Filtramos Top Match y Strong Fit, añadimos una explicación narrativa generada por IA o por template.

# COMMAND ----------

# DBTITLE 1,Step 3 - Recruiting Shortlist with Narrative
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD_RECRUITING_SHORTLIST: Top candidatos por vacante + narrativa
# MAGIC -- ============================================================
# MAGIC -- Filtra rank <= max_candidates_shortlist y genera explicacion.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.gold_recruiting_shortlist AS
# MAGIC
# MAGIC WITH ranked AS (
# MAGIC   SELECT
# MAGIC     m.*,
# MAGIC     v.max_candidates_shortlist,
# MAGIC     v.priority AS vacancy_priority,
# MAGIC     v.target_fill_date,
# MAGIC     p.current_city AS candidate_city,
# MAGIC     p.current_country AS candidate_country,
# MAGIC     p.preferred_work_mode AS candidate_work_mode,
# MAGIC     p.career_direction,
# MAGIC     p.open_to_internal_move
# MAGIC   FROM skills_demo.skills_empleados.gold_internal_mobility_match m
# MAGIC   JOIN skills_demo.skills_empleados.vacancies_silver v ON m.vacancy_id = v.vacancy_id
# MAGIC   LEFT JOIN skills_demo.skills_empleados.employee_preferences p ON m.employee_id = p.employee_id
# MAGIC   WHERE m.match_tier IN ('Top Match', 'Strong Fit', 'Potential Fit')
# MAGIC     AND m.rank_position <= v.max_candidates_shortlist
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   uuid() AS shortlist_id,
# MAGIC   vacancy_id,
# MAGIC   vacancy_title,
# MAGIC   vacancy_department,
# MAGIC   vacancy_location,
# MAGIC   vacancy_priority,
# MAGIC   target_fill_date,
# MAGIC   employee_id,
# MAGIC   rank_position,
# MAGIC   overall_fit_score,
# MAGIC   match_tier,
# MAGIC   
# MAGIC   -- Score breakdown
# MAGIC   exact_skill_match_score,
# MAGIC   adjacent_skill_score,
# MAGIC   learning_potential_score,
# MAGIC   profile_confidence_score,
# MAGIC   geo_mobility_score,
# MAGIC   work_mode_score,
# MAGIC   aspiration_alignment_score,
# MAGIC   
# MAGIC   -- Skills detail
# MAGIC   skills_matched_list,
# MAGIC   skills_gap_list,
# MAGIC   required_matched,
# MAGIC   required_total,
# MAGIC   adjacent_skills_count,
# MAGIC   
# MAGIC   -- Candidate context
# MAGIC   candidate_city,
# MAGIC   candidate_country,
# MAGIC   candidate_work_mode,
# MAGIC   career_direction,
# MAGIC   open_to_internal_move,
# MAGIC   
# MAGIC   -- ============================================================
# MAGIC   -- NARRATIVA EXPLICATIVA (template-based, en castellano)
# MAGIC   -- ============================================================
# MAGIC   CONCAT(
# MAGIC     -- Frase 1: Fit general
# MAGIC     CASE match_tier
# MAGIC       WHEN 'Top Match' THEN 'Candidato ideal para esta posicion. '
# MAGIC       WHEN 'Strong Fit' THEN 'Candidato con muy buen encaje. '
# MAGIC       ELSE 'Candidato con potencial si se acompana de un plan de desarrollo. '
# MAGIC     END,
# MAGIC     -- Frase 2: Skills
# MAGIC     CASE
# MAGIC       WHEN required_matched = required_total THEN
# MAGIC         CONCAT('Cubre el 100% de las skills requeridas (', skills_matched_list, '). ')
# MAGIC       WHEN required_matched > 0 THEN
# MAGIC         CONCAT('Cubre ', CAST(required_matched AS STRING), '/', CAST(required_total AS STRING),
# MAGIC                ' skills requeridas (', skills_matched_list, '). Gap en: ', COALESCE(skills_gap_list, 'N/A'), '. ')
# MAGIC       ELSE 'No cubre directamente las skills requeridas pero tiene habilidades adyacentes relevantes. '
# MAGIC     END,
# MAGIC     -- Frase 3: Adjacent/Learning
# MAGIC     CASE
# MAGIC       WHEN adjacent_skills_count >= 3 THEN
# MAGIC         CONCAT('Dispone de ', CAST(adjacent_skills_count AS STRING), ' skills adyacentes que facilitarian un ramp-up rapido. ')
# MAGIC       WHEN learning_potential_score >= 70 THEN
# MAGIC         'Alto potencial de aprendizaje demostrado con certificaciones recientes y diversidad de skills. '
# MAGIC       ELSE ''
# MAGIC     END,
# MAGIC     -- Frase 4: Movilidad y preferencias
# MAGIC     CASE
# MAGIC       WHEN geo_mobility_score >= 90 THEN 'Ubicacion totalmente compatible. '
# MAGIC       WHEN geo_mobility_score >= 70 THEN 'Dispuesto a reubicarse; alineacion geografica buena. '
# MAGIC       WHEN geo_mobility_score < 50 THEN 'ATENCION: posible barrera geografica (no dispuesto a moverse). '
# MAGIC       ELSE ''
# MAGIC     END,
# MAGIC     -- Frase 5: Aspiraciones
# MAGIC     CASE
# MAGIC       WHEN aspiration_alignment_score >= 80 THEN 'El candidato ha declarado interes en este tipo de rol, lo que maximiza la retencion post-movimiento.'
# MAGIC       WHEN open_to_internal_move THEN 'Activamente buscando un cambio interno, buena receptividad esperada.'
# MAGIC       ELSE 'No ha declarado interes explicito en este rol; se recomienda conversacion exploratoria.'
# MAGIC     END
# MAGIC   ) AS ai_explanation,
# MAGIC   
# MAGIC   -- Recomendacion para el recruiter
# MAGIC   CASE
# MAGIC     WHEN match_tier = 'Top Match' AND open_to_internal_move THEN 'Contactar inmediatamente. Alta probabilidad de aceptacion.'
# MAGIC     WHEN match_tier = 'Top Match' THEN 'Contactar via HRBP. Explorar interes antes de presentar oferta.'
# MAGIC     WHEN match_tier = 'Strong Fit' AND required_matched >= required_total - 1 THEN 'Agendar entrevista tecnica. Un gap menor facilmente cubierto con onboarding.'
# MAGIC     WHEN match_tier = 'Strong Fit' THEN 'Incluir en long-list. Evaluar gap con hiring manager antes de entrevista.'
# MAGIC     ELSE 'Considerar solo si no hay suficientes Top/Strong. Requiere plan de desarrollo pre-move.'
# MAGIC   END AS recruiter_action,
# MAGIC   
# MAGIC   -- Dias para target fill
# MAGIC   DATEDIFF(target_fill_date, current_date()) AS days_to_fill_target,
# MAGIC   
# MAGIC   current_timestamp() AS shortlisted_at
# MAGIC
# MAGIC FROM ranked;
# MAGIC
# MAGIC -- Preview
# MAGIC SELECT vacancy_title, employee_id, rank_position, overall_fit_score, match_tier,
# MAGIC        LEFT(ai_explanation, 150) AS explanation_preview,
# MAGIC        recruiter_action
# MAGIC FROM skills_demo.skills_empleados.gold_recruiting_shortlist
# MAGIC WHERE rank_position <= 3
# MAGIC ORDER BY vacancy_title, rank_position;

# COMMAND ----------

# DBTITLE 1,Step 3 - Example: ML Engineer GenAI Shortlist
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- EJEMPLO CONCRETO: Shortlist para "ML Engineer - GenAI"
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT 
# MAGIC   rank_position AS `#`,
# MAGIC   employee_id,
# MAGIC   overall_fit_score AS score,
# MAGIC   match_tier AS tier,
# MAGIC   CONCAT(required_matched, '/', required_total) AS skills_match,
# MAGIC   skills_matched_list AS skills_ok,
# MAGIC   skills_gap_list AS gaps,
# MAGIC   adjacent_skills_count AS adj,
# MAGIC   geo_mobility_score AS geo,
# MAGIC   aspiration_alignment_score AS aspir,
# MAGIC   recruiter_action
# MAGIC FROM skills_demo.skills_empleados.gold_recruiting_shortlist
# MAGIC WHERE vacancy_title = 'ML Engineer - GenAI'
# MAGIC ORDER BY rank_position
# MAGIC LIMIT 8;

# COMMAND ----------

# DBTITLE 1,Step 3 - Example: Narrative for Data Engineer
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- EJEMPLO: Explicacion narrativa completa para top 3
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT 
# MAGIC   vacancy_title,
# MAGIC   employee_id,
# MAGIC   rank_position,
# MAGIC   overall_fit_score,
# MAGIC   ai_explanation
# MAGIC FROM skills_demo.skills_empleados.gold_recruiting_shortlist
# MAGIC WHERE vacancy_title = 'Senior Data Engineer'
# MAGIC   AND rank_position <= 3
# MAGIC ORDER BY rank_position;

# COMMAND ----------

# DBTITLE 1,Step 3 - Recruiting Pipeline View
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- VISTA: Resumen de pipeline de recruiting
# MAGIC -- ============================================================
# MAGIC -- Para cada vacante: cuantos candidatos hay en cada tier
# MAGIC
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_recruiting_pipeline AS
# MAGIC
# MAGIC SELECT
# MAGIC   s.vacancy_id,
# MAGIC   s.vacancy_title,
# MAGIC   s.vacancy_department,
# MAGIC   s.vacancy_priority,
# MAGIC   s.days_to_fill_target,
# MAGIC   COUNT(*) AS total_shortlisted,
# MAGIC   SUM(CASE WHEN match_tier = 'Top Match' THEN 1 ELSE 0 END) AS top_matches,
# MAGIC   SUM(CASE WHEN match_tier = 'Strong Fit' THEN 1 ELSE 0 END) AS strong_fits,
# MAGIC   SUM(CASE WHEN match_tier = 'Potential Fit' THEN 1 ELSE 0 END) AS potential_fits,
# MAGIC   ROUND(AVG(overall_fit_score), 1) AS avg_fit_score,
# MAGIC   ROUND(MAX(overall_fit_score), 1) AS best_fit_score,
# MAGIC   -- Health indicator
# MAGIC   CASE
# MAGIC     WHEN SUM(CASE WHEN match_tier = 'Top Match' THEN 1 ELSE 0 END) >= 2 THEN 'Healthy'
# MAGIC     WHEN SUM(CASE WHEN match_tier = 'Top Match' THEN 1 ELSE 0 END) >= 1 THEN 'Moderate'
# MAGIC     WHEN SUM(CASE WHEN match_tier = 'Strong Fit' THEN 1 ELSE 0 END) >= 8 THEN 'At Risk'
# MAGIC     ELSE 'Critical'
# MAGIC   END AS pipeline_health,
# MAGIC   -- Recommendation
# MAGIC   CASE
# MAGIC     WHEN SUM(CASE WHEN match_tier = 'Top Match' THEN 1 ELSE 0 END) >= 2 THEN 'Proceder con entrevistas de top candidatos'
# MAGIC     WHEN SUM(CASE WHEN match_tier = 'Top Match' THEN 1 ELSE 0 END) >= 1 THEN 'Iniciar entrevistas, considerar ampliar busqueda externa'
# MAGIC     WHEN s.days_to_fill_target <= 30 THEN 'URGENTE: pocos candidatos, publicar externamente ya'
# MAGIC     ELSE 'Ampliar criterios o lanzar busqueda externa'
# MAGIC   END AS pipeline_recommendation
# MAGIC FROM skills_demo.skills_empleados.gold_recruiting_shortlist s
# MAGIC GROUP BY s.vacancy_id, s.vacancy_title, s.vacancy_department, 
# MAGIC          s.vacancy_priority, s.days_to_fill_target;
# MAGIC
# MAGIC -- Preview
# MAGIC SELECT * FROM skills_demo.skills_empleados.v_recruiting_pipeline
# MAGIC ORDER BY 
# MAGIC   CASE pipeline_health WHEN 'Critical' THEN 1 WHEN 'At Risk' THEN 2 WHEN 'Moderate' THEN 3 ELSE 4 END;

# COMMAND ----------

# DBTITLE 1,Step 4 - Skill Demand-Supply Analysis
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- VISTA: Skill demand-supply analysis
# MAGIC -- ============================================================
# MAGIC -- Que skills tienen mas demanda vs oferta interna
# MAGIC
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_skill_demand_supply AS
# MAGIC
# MAGIC WITH demand AS (
# MAGIC   SELECT
# MAGIC     skill_id AS skill_canonical_id,
# MAGIC     COUNT(DISTINCT vacancy_id) AS vacancies_requiring,
# MAGIC     MAX(skill_importance) AS max_importance
# MAGIC   FROM (
# MAGIC     SELECT vacancy_id, 
# MAGIC            EXPLODE(FROM_JSON(skills_required, 'ARRAY<STRING>')) AS skill_id,
# MAGIC            'required' AS skill_importance
# MAGIC     FROM skills_demo.skills_empleados.vacancies_silver WHERE status = 'open'
# MAGIC     UNION ALL
# MAGIC     SELECT vacancy_id,
# MAGIC            EXPLODE(FROM_JSON(skills_desired, 'ARRAY<STRING>')) AS skill_id,
# MAGIC            'desired' AS skill_importance  
# MAGIC     FROM skills_demo.skills_empleados.vacancies_silver WHERE status = 'open'
# MAGIC   )
# MAGIC   GROUP BY skill_id
# MAGIC ),
# MAGIC
# MAGIC supply AS (
# MAGIC   SELECT
# MAGIC     skill_canonical_id,
# MAGIC     COUNT(DISTINCT employee_id) AS employees_with_skill,
# MAGIC     COUNT(DISTINCT CASE WHEN confidence_score >= 60 THEN employee_id END) AS employees_confident,
# MAGIC     COUNT(DISTINCT CASE WHEN confidence_score >= 80 THEN employee_id END) AS employees_expert
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC   GROUP BY skill_canonical_id
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   t.skill_name_en,
# MAGIC   t.category_l1,
# MAGIC   t.category_l2,
# MAGIC   COALESCE(d.vacancies_requiring, 0) AS demand_vacancies,
# MAGIC   COALESCE(d.max_importance, 'none') AS demand_level,
# MAGIC   COALESCE(s.employees_with_skill, 0) AS supply_total,
# MAGIC   COALESCE(s.employees_confident, 0) AS supply_confident,
# MAGIC   COALESCE(s.employees_expert, 0) AS supply_expert,
# MAGIC   -- Gap ratio: alta demanda / baja oferta = escasez
# MAGIC   CASE
# MAGIC     WHEN COALESCE(s.employees_confident, 0) = 0 AND COALESCE(d.vacancies_requiring, 0) > 0 THEN 'Critical Shortage'
# MAGIC     WHEN COALESCE(d.vacancies_requiring, 0) * 3 > COALESCE(s.employees_confident, 1) THEN 'Shortage'
# MAGIC     WHEN COALESCE(d.vacancies_requiring, 0) > 0 THEN 'Balanced'
# MAGIC     ELSE 'No Demand'
# MAGIC   END AS supply_demand_status
# MAGIC FROM skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC LEFT JOIN demand d ON t.skill_canonical_id = d.skill_canonical_id
# MAGIC LEFT JOIN supply s ON t.skill_canonical_id = s.skill_canonical_id
# MAGIC WHERE COALESCE(d.vacancies_requiring, 0) > 0 OR COALESCE(s.employees_confident, 0) > 0
# MAGIC ORDER BY demand_vacancies DESC, supply_confident ASC;
# MAGIC
# MAGIC -- Preview: Skills con mayor escasez
# MAGIC SELECT * FROM skills_demo.skills_empleados.v_skill_demand_supply
# MAGIC WHERE supply_demand_status IN ('Critical Shortage', 'Shortage')
# MAGIC ORDER BY demand_vacancies DESC;

# COMMAND ----------

# DBTITLE 1,Recruiting Questions & Recommendations
# MAGIC %md
# MAGIC ## Paso 5: Preguntas para Recruiting y Recomendaciones
# MAGIC
# MAGIC ### Preguntas que Genie debe responder (Recruiting Team)
# MAGIC
# MAGIC **Shortlist y matching:**
# MAGIC 1. "Dame la shortlist para la vacante de ML Engineer GenAI"
# MAGIC 2. "¿Quién es el mejor candidato interno para Cloud Platform Architect?"
# MAGIC 3. "¿Cuántos Top Matches tenemos para la vacante de Security Operations Lead?"
# MAGIC 4. "Explica por qué [empleado_id] es el #1 para Senior Data Engineer"
# MAGIC 5. "¿Qué gaps tiene el candidato #2 para People Analytics Manager?"
# MAGIC
# MAGIC **Pipeline de recruiting:**
# MAGIC 6. "¿Qué vacantes tienen pipeline crítico (pocos candidatos)?"
# MAGIC 7. "¿Cuáles son las vacantes con mejor estado de pipeline?"
# MAGIC 8. "¿Qué vacantes vencen en menos de 30 días sin Top Match?"
# MAGIC 9. "Dame el resumen de pipeline por departamento"
# MAGIC
# MAGIC **Demand-supply:**
# MAGIC 10. "¿Qué skills tienen mayor escasez interna?"
# MAGIC 11. "¿Cuántas personas con Generative AI confidence > 70 hay en la org?"
# MAGIC 12. "¿Para qué vacantes es imposible encontrar candidato interno?"
# MAGIC
# MAGIC **Candidato-céntrico:**
# MAGIC 13. "¿A qué vacantes aplica bien [empleado_id]?"
# MAGIC 14. "¿Quiénes están activamente buscando movimiento interno y matchean con algo?"
# MAGIC 15. "Lista empleados que son Top Match para mas de una vacante"
# MAGIC 16. "¿Qué empleados tienen aspiraciones de management y hay vacantes M1+?"
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Instrucciones para Genie Space (Recruiting)
# MAGIC
# MAGIC ```
# MAGIC Tablas principales:
# MAGIC - skills_demo.skills_empleados.gold_recruiting_shortlist  -- Shortlist con narrativa
# MAGIC - skills_demo.skills_empleados.gold_internal_mobility_match  -- All matches scored
# MAGIC - skills_demo.skills_empleados.v_recruiting_pipeline  -- Estado por vacante
# MAGIC - skills_demo.skills_empleados.v_skill_demand_supply  -- Escasez de skills
# MAGIC - skills_demo.skills_empleados.vacancies_silver  -- Vacantes abiertas
# MAGIC
# MAGIC Glosario:
# MAGIC - overall_fit_score: 0-100, score compuesto de matching
# MAGIC - match_tier: Top Match (≥80) > Strong Fit (≥65) > Potential Fit (≥50) > Weak Fit
# MAGIC - rank_position: ranking del candidato dentro de cada vacante (1 = mejor)
# MAGIC - pipeline_health: Healthy | Moderate | At Risk | Critical
# MAGIC - supply_demand_status: Critical Shortage | Shortage | Balanced | No Demand
# MAGIC - exact_skill_match_score: % de skills requeridas cubiertas
# MAGIC - adjacent_skill_score: skills en misma categoria que compensan gaps
# MAGIC - learning_potential_score: historial de aprendizaje rapido
# MAGIC - aspiration_alignment_score: match con aspiraciones declaradas
# MAGIC - ai_explanation: narrativa en castellano del porqué del match
# MAGIC - recruiter_action: recomendacion de siguiente paso
# MAGIC - open_to_internal_move: TRUE si el candidato esta buscando activamente
# MAGIC
# MAGIC Reglas:
# MAGIC - Para la shortlist, usar gold_recruiting_shortlist (ya filtrada por top N)
# MAGIC - Para ver TODOS los matches incluyendo Weak Fit, usar gold_internal_mobility_match
# MAGIC - Para filtrar por vacante: usar vacancy_title o vacancy_id
# MAGIC - Los scores de sub-dimensiones estan disponibles para explicar el match
# MAGIC - ai_explanation esta en castellano
# MAGIC ```
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Dashboard Design (Recruiting)
# MAGIC
# MAGIC **Panel 1 - Pipeline Health:**
# MAGIC - Barras por vacante coloreadas por pipeline_health
# MAGIC - Con dias_to_fill_target como urgencia
# MAGIC
# MAGIC **Panel 2 - Funnel de Candidatos:**
# MAGIC - Para vacante seleccionada: Top Match → Strong → Potential → Total
# MAGIC - Benchmark vs. promedio org
# MAGIC
# MAGIC **Panel 3 - Radar de Match (candidato individual):**
# MAGIC - 7 ejes: exact_skill, adjacent, learning, confidence, geo, mode, aspiration
# MAGIC - Overlay: candidato vs requisito ideal (100 en todos)
# MAGIC
# MAGIC **Panel 4 - Demand-Supply Heatmap:**
# MAGIC - Eje X: skill categories
# MAGIC - Color: shortage level
# MAGIC - Tooltip: vacancies_requiring vs supply_confident
# MAGIC
# MAGIC **Panel 5 - Candidate Cards:**
# MAGIC - Card por candidato en shortlist
# MAGIC - Score prominente, tier badge, explanation text
# MAGIC - Botón: "Contactar" / "Agendar entrevista"