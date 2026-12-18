# Databricks notebook source
# DBTITLE 1,Architecture & Confidence Formula
# MAGIC %md
# MAGIC # ✅ Validación y Endorsement de Skills
# MAGIC
# MAGIC ## Objetivo
# MAGIC Construir un **indicador visual y explicable de confianza** para cada par (empleado, skill), combinando múltiples señales de evidencia en un score compuesto de 0 a 100.
# MAGIC
# MAGIC ## Modelo de Datos
# MAGIC
# MAGIC ```
# MAGIC cv_skills_exploded (skill declarada)
# MAGIC │
# MAGIC ├── skill_self_assessment      → Autodeclaración del nivel
# MAGIC ├── skill_endorsements         → Validaciones de manager + peers
# MAGIC ├── skill_certifications       → Certificaciones externas verificables
# MAGIC ├── skill_evidence             → Evidencia en CV, proyectos, repos
# MAGIC │
# MAGIC └─────────────────────────
# MAGIC         │
# MAGIC         ▼
# MAGIC    gold_skill_confidence    → Score compuesto 0-100 con explicación
# MAGIC         │
# MAGIC         ▼
# MAGIC    gold_employee_profile    → Profile Confidence Score agregado
# MAGIC ```
# MAGIC
# MAGIC ## Fórmula de Confidence Score (0-100)
# MAGIC
# MAGIC ```
# MAGIC confidence_score = (
# MAGIC     cv_evidence_score      × 0.20   -- Evidencia en CV (años, roles, proyectos)
# MAGIC   + self_assessment_score  × 0.10   -- Autodeclaración del empleado
# MAGIC   + manager_endorsement    × 0.25   -- Validación del manager directo
# MAGIC   + peer_endorsement       × 0.15   -- Endorsements de peers
# MAGIC   + certification_score    × 0.15   -- Certificaciones externas
# MAGIC   + recency_score          × 0.10   -- Recencia de uso (decay temporal)
# MAGIC   + consistency_bonus      × 0.05   -- Consistencia entre fuentes
# MAGIC ) × freshness_multiplier           -- Penalización por perfil desactualizado
# MAGIC ```
# MAGIC
# MAGIC ### Pesos justificados:
# MAGIC | Dimensión | Peso | Razón |
# MAGIC |-----------|------|-------|
# MAGIC | CV Evidence | 0.20 | Evidencia objetiva, pero puede estar desactualizada |
# MAGIC | Self Assessment | 0.10 | Subjetivo, sesgo de autoconfianza |
# MAGIC | Manager Endorsement | 0.25 | Alta autoridad, observación directa |
# MAGIC | Peer Endorsement | 0.15 | Validación social, múltiples perspectivas |
# MAGIC | Certification | 0.15 | Verificable externamente, estándar objetivo |
# MAGIC | Recency | 0.10 | Skills se deprecian si no se usan |
# MAGIC | Consistency | 0.05 | Bonus cuando todas las fuentes convergen |
# MAGIC
# MAGIC ### Freshness Multiplier:
# MAGIC | Días sin actualizar | Multiplicador |
# MAGIC |---------------------|---------------|
# MAGIC | 0-90 | 1.00 |
# MAGIC | 91-180 | 0.95 |
# MAGIC | 181-365 | 0.85 |
# MAGIC | 366-730 | 0.70 |
# MAGIC | >730 | 0.50 |
# MAGIC
# MAGIC ### Etiquetas de interpretación:
# MAGIC | Score | Tier | Significado | Color |
# MAGIC |-------|------|-------------|-------|
# MAGIC | 85-100 | Expert Verified | Amplia evidencia multi-fuente | 🟢 Verde |
# MAGIC | 70-84 | Confident | Buena evidencia, alguna fuente faltante | 🟡 Amarillo-verde |
# MAGIC | 50-69 | Developing | Evidencia parcial, necesita validación | 🟡 Amarillo |
# MAGIC | 30-49 | Declared | Principalmente autodeclarada | 🟠 Naranja |
# MAGIC | 0-29 | Unverified | Poca o ninguna evidencia | 🔴 Rojo |

# COMMAND ----------

# DBTITLE 1,Set Context
# MAGIC %sql
# MAGIC USE CATALOG skills_demo;
# MAGIC USE SCHEMA skills_empleados;

# COMMAND ----------

# DBTITLE 1,Data Model Header
# MAGIC %md
# MAGIC ## Paso 1: Modelo de Datos - Tablas de Endorsement y Evidencia
# MAGIC
# MAGIC Creamos las tablas que capturan las señales de validación desde múltiples fuentes.

# COMMAND ----------

# DBTITLE 1,Step 1 - Create Endorsement Tables
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- TABLA: skill_self_assessments
# MAGIC -- Autodeclaración del empleado sobre su nivel en una skill
# MAGIC -- ============================================================
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.skill_self_assessments (
# MAGIC   assessment_id         STRING    COMMENT 'PK - UUID',
# MAGIC   employee_id           STRING    COMMENT 'FK a gold_employee_profile',
# MAGIC   skill_canonical_id    STRING    COMMENT 'FK a skill_taxonomy_silver',
# MAGIC   declared_level        INT       COMMENT 'Nivel 1-5 (1=Awareness, 2=Beginner, 3=Intermediate, 4=Advanced, 5=Expert)',
# MAGIC   confidence_in_self    INT       COMMENT 'Nivel de seguridad del empleado 1-5',
# MAGIC   context_notes         STRING    COMMENT 'Nota libre: donde/como usa la skill',
# MAGIC   assessed_at           TIMESTAMP COMMENT 'Fecha de la autodeclaracion',
# MAGIC   is_current            BOOLEAN   COMMENT 'TRUE si es la evaluacion vigente'
# MAGIC )
# MAGIC COMMENT 'Autodeclaraciones de nivel de skill por empleado. Fuente: Skills Bank / onboarding.'
# MAGIC TBLPROPERTIES ('quality' = 'silver');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- TABLA: skill_endorsements
# MAGIC -- Validaciones de manager y peers
# MAGIC -- ============================================================
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.skill_endorsements (
# MAGIC   endorsement_id        STRING    COMMENT 'PK - UUID',
# MAGIC   employee_id           STRING    COMMENT 'Empleado endorsado (target)',
# MAGIC   skill_canonical_id    STRING    COMMENT 'FK a skill_taxonomy_silver',
# MAGIC   endorser_id           STRING    COMMENT 'Quien da el endorsement',
# MAGIC   endorser_role         STRING    COMMENT 'Relacion: manager | peer | skip_level | mentor',
# MAGIC   endorsed_level        INT       COMMENT 'Nivel validado 1-5',
# MAGIC   endorsement_type      STRING    COMMENT 'proactive | requested | 360_review',
# MAGIC   comment               STRING    COMMENT 'Comentario cualitativo opcional',
# MAGIC   endorsed_at           TIMESTAMP COMMENT 'Fecha del endorsement',
# MAGIC   is_active             BOOLEAN   COMMENT 'FALSE si ha sido retirado'
# MAGIC )
# MAGIC COMMENT 'Endorsements (validaciones) de skills por managers y peers.'
# MAGIC TBLPROPERTIES ('quality' = 'silver');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- TABLA: skill_certifications
# MAGIC -- Certificaciones externas verificables
# MAGIC -- ============================================================
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.skill_certifications (
# MAGIC   certification_id      STRING    COMMENT 'PK - UUID',
# MAGIC   employee_id           STRING    COMMENT 'FK a gold_employee_profile',
# MAGIC   skill_canonical_id    STRING    COMMENT 'FK - skill principal que valida',
# MAGIC   certification_name    STRING    COMMENT 'Nombre completo de la certificacion',
# MAGIC   issuer                STRING    COMMENT 'Entidad emisora (AWS, Google, Microsoft...)',
# MAGIC   issue_date            DATE      COMMENT 'Fecha de emision',
# MAGIC   expiry_date           DATE      COMMENT 'Fecha de caducidad (NULL si no caduca)',
# MAGIC   credential_url        STRING    COMMENT 'URL de verificacion',
# MAGIC   is_verified           BOOLEAN   COMMENT 'TRUE si se ha verificado via URL/API',
# MAGIC   is_expired            BOOLEAN   COMMENT 'TRUE si expiry_date < today',
# MAGIC   certification_level   STRING    COMMENT 'associate | professional | expert | specialty'
# MAGIC )
# MAGIC COMMENT 'Certificaciones profesionales externas vinculadas a skills.'
# MAGIC TBLPROPERTIES ('quality' = 'silver');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- TABLA: skill_evidence
# MAGIC -- Evidencia objetiva de uso de una skill
# MAGIC -- ============================================================
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.skill_evidence (
# MAGIC   evidence_id           STRING    COMMENT 'PK - UUID',
# MAGIC   employee_id           STRING    COMMENT 'FK a gold_employee_profile',
# MAGIC   skill_canonical_id    STRING    COMMENT 'FK a skill_taxonomy_silver',
# MAGIC   evidence_type         STRING    COMMENT 'cv_mention | project | code_repo | publication | training_completed | presentation',
# MAGIC   evidence_source       STRING    COMMENT 'Origen: cv_parsing | github | jira | lms | manual',
# MAGIC   description           STRING    COMMENT 'Descripcion de la evidencia',
# MAGIC   evidence_date         DATE      COMMENT 'Fecha de la evidencia',
# MAGIC   strength              INT       COMMENT 'Fuerza de la evidencia 1-5 (1=mencion, 5=lead/experto demostrado)',
# MAGIC   url_reference         STRING    COMMENT 'URL al artefacto si aplica',
# MAGIC   detected_at           TIMESTAMP COMMENT 'Cuando se detecto/registro'
# MAGIC )
# MAGIC COMMENT 'Evidencia objetiva de uso de skills (CV, proyectos, repos, publicaciones).'
# MAGIC TBLPROPERTIES ('quality' = 'silver');
# MAGIC
# MAGIC SELECT 'Tables created successfully' AS status;

# COMMAND ----------

# DBTITLE 1,Synthetic Data Header
# MAGIC %md
# MAGIC ## Paso 2: Generar Datos Sintéticos de Endorsement
# MAGIC
# MAGIC Poblamos las tablas con datos realistas para la demo, basados en los 200 empleados ya existentes.

# COMMAND ----------

# DBTITLE 1,Step 2 - Generate Synthetic Endorsement Data
# ============================================================
# GENERAR DATOS SINTETICOS DE ENDORSEMENT
# ============================================================
import random
import uuid
from datetime import datetime, timedelta, date
from pyspark.sql import Row
from pyspark.sql import functions as F
from pyspark.sql.types import *

random.seed(42)

# Obtener empleados y sus skills normalizadas
employees_df = spark.sql("""
    SELECT DISTINCT e.employee_id, e.cv_id
    FROM skills_demo.skills_empleados.cv_registry e
    WHERE e.processing_status IN ('extracted', 'pending')
""")
employee_ids = [row.employee_id for row in employees_df.collect()]

# Obtener skills canonicas del catalogo
skills_df = spark.sql("""
    SELECT skill_canonical_id, skill_name_en, is_technical
    FROM skills_demo.skills_empleados.skill_taxonomy_silver
""")
skills = [(row.skill_canonical_id, row.skill_name_en, row.is_technical) for row in skills_df.collect()]

print(f"Employees: {len(employee_ids)}, Skills in catalog: {len(skills)}")

# --- SELF ASSESSMENTS ---
self_assessments = []
for emp_id in employee_ids:
    n_skills = random.randint(5, 12)
    emp_skills = random.sample(skills, min(n_skills, len(skills)))
    for skill_id, skill_name, is_tech in emp_skills:
        level = random.choices([1, 2, 3, 4, 5], weights=[5, 15, 35, 30, 15])[0]
        self_assessments.append((
            str(uuid.uuid4()), emp_id, skill_id, level,
            random.randint(max(1, level-1), min(5, level+1)),
            random.choice(['Used daily in current role', 'Applied in recent project',
                           'Learning through certification', 'Foundational knowledge from university',
                           'Hands-on experience 3+ years', '']),
            datetime.now() - timedelta(days=random.randint(0, 365)),
            True
        ))

sa_schema = StructType([
    StructField('assessment_id', StringType()),
    StructField('employee_id', StringType()),
    StructField('skill_canonical_id', StringType()),
    StructField('declared_level', IntegerType()),
    StructField('confidence_in_self', IntegerType()),
    StructField('context_notes', StringType()),
    StructField('assessed_at', TimestampType()),
    StructField('is_current', BooleanType()),
])
sa_df = spark.createDataFrame(self_assessments, schema=sa_schema)
sa_df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("skills_demo.skills_empleados.skill_self_assessments")
print(f"Self assessments: {sa_df.count()}")

# --- ENDORSEMENTS ---
endorsements = []
for emp_id in employee_ids:
    emp_assessed = [a for a in self_assessments if a[1] == emp_id]  # index 1 = employee_id
    manager_id = random.choice([e for e in employee_ids if e != emp_id])
    for assessment in emp_assessed:
        if random.random() < 0.70:
            mgr_level = max(1, min(5, assessment[3] + random.choice([-1, 0, 0, 0, 1])))
            endorsements.append((
                str(uuid.uuid4()), emp_id, assessment[2], manager_id, 'manager',
                mgr_level, random.choice(['360_review', 'proactive', 'proactive']),
                random.choice(['Strong performer in this area', 'Consistently demonstrates expertise',
                               'Growth area - developing well', 'Key contributor on recent project', '', '']),
                datetime.now() - timedelta(days=random.randint(0, 270)), True
            ))
    # Peer endorsements
    n_peers = random.randint(2, 4)
    peer_ids = random.sample([e for e in employee_ids if e != emp_id and e != manager_id], min(n_peers, 5))
    for peer_id in peer_ids:
        for assessment in random.sample(emp_assessed, min(3, len(emp_assessed))):
            if random.random() < 0.40:
                peer_level = max(1, min(5, assessment[3] + random.choice([-1, 0, 0, 1])))
                endorsements.append((
                    str(uuid.uuid4()), emp_id, assessment[2], peer_id, 'peer',
                    peer_level, 'proactive', '',
                    datetime.now() - timedelta(days=random.randint(0, 365)), True
                ))

end_schema = StructType([
    StructField('endorsement_id', StringType()),
    StructField('employee_id', StringType()),
    StructField('skill_canonical_id', StringType()),
    StructField('endorser_id', StringType()),
    StructField('endorser_role', StringType()),
    StructField('endorsed_level', IntegerType()),
    StructField('endorsement_type', StringType()),
    StructField('comment', StringType()),
    StructField('endorsed_at', TimestampType()),
    StructField('is_active', BooleanType()),
])
end_df = spark.createDataFrame(endorsements, schema=end_schema)
end_df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("skills_demo.skills_empleados.skill_endorsements")
print(f"Endorsements: {end_df.count()} (manager + peer)")

# --- CERTIFICATIONS ---
cert_catalog = [
    ('AWS Solutions Architect', 'AWS', 'SKILL-0030', 'professional'),
    ('AWS Data Engineer', 'AWS', 'SKILL-0030', 'specialty'),
    ('Azure Data Engineer', 'Microsoft', 'SKILL-0031', 'associate'),
    ('Azure AI Engineer', 'Microsoft', 'SKILL-0031', 'associate'),
    ('GCP Professional Data Engineer', 'Google', 'SKILL-0032', 'professional'),
    ('Databricks Data Engineer Associate', 'Databricks', 'SKILL-0015', 'associate'),
    ('Databricks ML Professional', 'Databricks', 'SKILL-0015', 'professional'),
    ('CKA - Certified Kubernetes Administrator', 'CNCF', 'SKILL-0033', 'professional'),
    ('CKAD - Certified Kubernetes Developer', 'CNCF', 'SKILL-0033', 'associate'),
    ('TensorFlow Developer Certificate', 'Google', 'SKILL-0022', 'associate'),
    ('CISSP', 'ISC2', 'SKILL-0050', 'expert'),
    ('CEH - Certified Ethical Hacker', 'EC-Council', 'SKILL-0053', 'professional'),
    ('PMP - Project Management Professional', 'PMI', 'SKILL-0080', 'professional'),
    ('Scrum Master PSM I', 'Scrum.org', 'SKILL-0081', 'associate'),
    ('HashiCorp Terraform Associate', 'HashiCorp', 'SKILL-0035', 'associate'),
]

certifications = []
for emp_id in random.sample(employee_ids, int(len(employee_ids) * 0.45)):
    n_certs = random.randint(1, 3)
    emp_certs = random.sample(cert_catalog, min(n_certs, len(cert_catalog)))
    for cert_name, issuer, skill_id, cert_level in emp_certs:
        issue = date.today() - timedelta(days=random.randint(30, 1095))
        expiry = issue + timedelta(days=random.choice([730, 1095, 1460]))
        certifications.append((
            str(uuid.uuid4()), emp_id, skill_id, cert_name, issuer,
            issue, expiry,
            f'https://verify.{issuer.lower().replace(" ", "")}.com/{uuid.uuid4().hex[:12]}',
            random.random() < 0.85, expiry < date.today(), cert_level
        ))

cert_schema = StructType([
    StructField('certification_id', StringType()),
    StructField('employee_id', StringType()),
    StructField('skill_canonical_id', StringType()),
    StructField('certification_name', StringType()),
    StructField('issuer', StringType()),
    StructField('issue_date', DateType()),
    StructField('expiry_date', DateType()),
    StructField('credential_url', StringType()),
    StructField('is_verified', BooleanType()),
    StructField('is_expired', BooleanType()),
    StructField('certification_level', StringType()),
])
cert_df = spark.createDataFrame(certifications, schema=cert_schema)
cert_df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("skills_demo.skills_empleados.skill_certifications")
print(f"Certifications: {cert_df.count()}")

# --- SKILL EVIDENCE ---
evidences = []
for emp_id in employee_ids:
    emp_assessed = [a for a in self_assessments if a[1] == emp_id]
    for assessment in emp_assessed:
        evidences.append((
            str(uuid.uuid4()), emp_id, assessment[2], 'cv_mention', 'cv_parsing',
            'Skill mentioned in CV (parsed via ai_extract)',
            date.today() - timedelta(days=random.randint(0, 180)),
            random.randint(2, 4), '',
            datetime.now() - timedelta(days=random.randint(0, 90))
        ))
        if random.random() < 0.50:
            etype = random.choice(['project', 'code_repo', 'training_completed'])
            evidences.append((
                str(uuid.uuid4()), emp_id, assessment[2], etype,
                random.choice(['jira', 'github', 'lms']),
                random.choice(['Led implementation in Q1 2026 sprint',
                               'Active contributor to internal repo',
                               'Completed advanced training module',
                               'Presented at internal tech talk',
                               'Applied in cross-team initiative']),
                date.today() - timedelta(days=random.randint(0, 365)),
                random.randint(3, 5), '',
                datetime.now() - timedelta(days=random.randint(0, 60))
            ))

evidence_schema = StructType([
    StructField('evidence_id', StringType()),
    StructField('employee_id', StringType()),
    StructField('skill_canonical_id', StringType()),
    StructField('evidence_type', StringType()),
    StructField('evidence_source', StringType()),
    StructField('description', StringType()),
    StructField('evidence_date', DateType()),
    StructField('strength', IntegerType()),
    StructField('url_reference', StringType()),
    StructField('detected_at', TimestampType()),
])
evidence_df = spark.createDataFrame(evidences, schema=evidence_schema)
evidence_df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("skills_demo.skills_empleados.skill_evidence")
print(f"Evidence records: {evidence_df.count()}")

print("\n" + "="*60)
print("RESUMEN DE DATOS GENERADOS")
print("="*60)
print(f"  Self Assessments:  {sa_df.count():,}")
print(f"  Endorsements:      {end_df.count():,}")
print(f"  Certifications:    {cert_df.count():,}")
print(f"  Evidence Records:  {evidence_df.count():,}")
print("="*60)

# COMMAND ----------

# DBTITLE 1,Confidence Score Header
# MAGIC %md
# MAGIC ## Paso 3: Cálculo del Confidence Score
# MAGIC
# MAGIC SQL que implementa la fórmula compuesta con las 8 dimensiones explicables.

# COMMAND ----------

# DBTITLE 1,Step 3 - Calculate Confidence Score (gold_skill_confidence)
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD_SKILL_CONFIDENCE: Score compuesto por (empleado, skill)
# MAGIC -- ============================================================
# MAGIC -- Cada sub-score se calcula en escala 0-100, luego se pondera.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.gold_skill_confidence AS
# MAGIC
# MAGIC WITH 
# MAGIC -- ========== SUB-SCORE 1: CV Evidence (0-100) ==========
# MAGIC cv_evidence AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     skill_canonical_id,
# MAGIC     -- Mejor evidencia * peso por cantidad
# MAGIC     LEAST(100, MAX(strength) * 20 + (COUNT(*) - 1) * 5) AS cv_evidence_score,
# MAGIC     MAX(evidence_date) AS last_evidence_date,
# MAGIC     COUNT(*) AS evidence_count
# MAGIC   FROM skills_demo.skills_empleados.skill_evidence
# MAGIC   GROUP BY employee_id, skill_canonical_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 2: Self Assessment (0-100) ==========
# MAGIC self_assess AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     skill_canonical_id,
# MAGIC     -- Nivel 1-5 mapeado a 0-100 con bonus por confianza
# MAGIC     LEAST(100, (declared_level * 18) + (confidence_in_self * 2)) AS self_assessment_score,
# MAGIC     declared_level,
# MAGIC     assessed_at
# MAGIC   FROM skills_demo.skills_empleados.skill_self_assessments
# MAGIC   WHERE is_current = TRUE
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 3: Manager Endorsement (0-100) ==========
# MAGIC manager_end AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     skill_canonical_id,
# MAGIC     -- Nivel validado por manager * 20, si existe
# MAGIC     MAX(endorsed_level) * 20 AS manager_endorsement_score,
# MAGIC     MAX(endorsed_at) AS last_manager_endorsement,
# MAGIC     COUNT(*) AS manager_endorsement_count
# MAGIC   FROM skills_demo.skills_empleados.skill_endorsements
# MAGIC   WHERE endorser_role = 'manager' AND is_active = TRUE
# MAGIC   GROUP BY employee_id, skill_canonical_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 4: Peer Endorsement (0-100) ==========
# MAGIC peer_end AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     skill_canonical_id,
# MAGIC     -- Promedio de peers * factor de cantidad (mas peers = mas fiable)
# MAGIC     LEAST(100, 
# MAGIC       AVG(endorsed_level) * 15 + LEAST(5, COUNT(DISTINCT endorser_id)) * 5
# MAGIC     ) AS peer_endorsement_score,
# MAGIC     COUNT(DISTINCT endorser_id) AS num_peer_endorsers,
# MAGIC     MAX(endorsed_at) AS last_peer_endorsement
# MAGIC   FROM skills_demo.skills_empleados.skill_endorsements
# MAGIC   WHERE endorser_role = 'peer' AND is_active = TRUE
# MAGIC   GROUP BY employee_id, skill_canonical_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 5: Certification (0-100) ==========
# MAGIC cert_score AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     skill_canonical_id,
# MAGIC     -- Nivel de certificacion mapeado + bonus por verificacion
# MAGIC     CASE MAX(CASE certification_level
# MAGIC       WHEN 'expert' THEN 4
# MAGIC       WHEN 'professional' THEN 3
# MAGIC       WHEN 'associate' THEN 2
# MAGIC       ELSE 1 END)
# MAGIC       WHEN 4 THEN 95
# MAGIC       WHEN 3 THEN 80
# MAGIC       WHEN 2 THEN 65
# MAGIC       ELSE 50
# MAGIC     END
# MAGIC     + CASE WHEN MAX(CASE WHEN is_verified THEN 1 ELSE 0 END) = 1 THEN 5 ELSE 0 END
# MAGIC     - CASE WHEN MIN(CASE WHEN is_expired THEN 0 ELSE 1 END) = 0 THEN 20 ELSE 0 END
# MAGIC     AS certification_score,
# MAGIC     MAX(CASE WHEN NOT is_expired THEN certification_name END) AS active_certification,
# MAGIC     COUNT(*) AS num_certifications
# MAGIC   FROM skills_demo.skills_empleados.skill_certifications
# MAGIC   GROUP BY employee_id, skill_canonical_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 6: Recency (0-100) ==========
# MAGIC -- Basado en la evidencia mas reciente de USO
# MAGIC recency AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     skill_canonical_id,
# MAGIC     CASE
# MAGIC       WHEN DATEDIFF(current_date(), MAX(evidence_date)) <= 90 THEN 100
# MAGIC       WHEN DATEDIFF(current_date(), MAX(evidence_date)) <= 180 THEN 80
# MAGIC       WHEN DATEDIFF(current_date(), MAX(evidence_date)) <= 365 THEN 60
# MAGIC       WHEN DATEDIFF(current_date(), MAX(evidence_date)) <= 730 THEN 35
# MAGIC       ELSE 15
# MAGIC     END AS recency_score,
# MAGIC     DATEDIFF(current_date(), MAX(evidence_date)) AS days_since_last_use
# MAGIC   FROM skills_demo.skills_empleados.skill_evidence
# MAGIC   GROUP BY employee_id, skill_canonical_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== SUB-SCORE 7: Consistency (0-100) bonus ==========
# MAGIC -- Mide concordancia entre self-assessment, manager y peers
# MAGIC consistency AS (
# MAGIC   SELECT
# MAGIC     sa.employee_id,
# MAGIC     sa.skill_canonical_id,
# MAGIC     CASE
# MAGIC       -- Todas las fuentes concuerdan (+/- 1 nivel)
# MAGIC       WHEN ABS(sa.declared_level - COALESCE(me.endorsed_level_avg, sa.declared_level)) <= 1
# MAGIC        AND ABS(sa.declared_level - COALESCE(pe.endorsed_level_avg, sa.declared_level)) <= 1
# MAGIC       THEN 100
# MAGIC       -- Dos fuentes concuerdan
# MAGIC       WHEN ABS(sa.declared_level - COALESCE(me.endorsed_level_avg, sa.declared_level)) <= 1
# MAGIC         OR ABS(sa.declared_level - COALESCE(pe.endorsed_level_avg, sa.declared_level)) <= 1
# MAGIC       THEN 60
# MAGIC       -- Discrepancia significativa
# MAGIC       ELSE 20
# MAGIC     END AS consistency_score,
# MAGIC     sa.declared_level AS self_level,
# MAGIC     me.endorsed_level_avg AS manager_level,
# MAGIC     pe.endorsed_level_avg AS peer_level
# MAGIC   FROM (
# MAGIC     SELECT employee_id, skill_canonical_id, declared_level
# MAGIC     FROM skills_demo.skills_empleados.skill_self_assessments WHERE is_current = TRUE
# MAGIC   ) sa
# MAGIC   LEFT JOIN (
# MAGIC     SELECT employee_id, skill_canonical_id, AVG(endorsed_level) AS endorsed_level_avg
# MAGIC     FROM skills_demo.skills_empleados.skill_endorsements
# MAGIC     WHERE endorser_role = 'manager' AND is_active = TRUE
# MAGIC     GROUP BY employee_id, skill_canonical_id
# MAGIC   ) me ON sa.employee_id = me.employee_id AND sa.skill_canonical_id = me.skill_canonical_id
# MAGIC   LEFT JOIN (
# MAGIC     SELECT employee_id, skill_canonical_id, AVG(endorsed_level) AS endorsed_level_avg
# MAGIC     FROM skills_demo.skills_empleados.skill_endorsements
# MAGIC     WHERE endorser_role = 'peer' AND is_active = TRUE
# MAGIC     GROUP BY employee_id, skill_canonical_id
# MAGIC   ) pe ON sa.employee_id = pe.employee_id AND sa.skill_canonical_id = pe.skill_canonical_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== FRESHNESS MULTIPLIER ==========
# MAGIC freshness AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     -- Dias desde la ultima actualizacion de cualquier fuente
# MAGIC     DATEDIFF(current_date(), MAX(last_activity)) AS days_since_update,
# MAGIC     CASE
# MAGIC       WHEN DATEDIFF(current_date(), MAX(last_activity)) <= 90 THEN 1.00
# MAGIC       WHEN DATEDIFF(current_date(), MAX(last_activity)) <= 180 THEN 0.95
# MAGIC       WHEN DATEDIFF(current_date(), MAX(last_activity)) <= 365 THEN 0.85
# MAGIC       WHEN DATEDIFF(current_date(), MAX(last_activity)) <= 730 THEN 0.70
# MAGIC       ELSE 0.50
# MAGIC     END AS freshness_multiplier
# MAGIC   FROM (
# MAGIC     SELECT employee_id, MAX(assessed_at) AS last_activity FROM skills_demo.skills_empleados.skill_self_assessments GROUP BY employee_id
# MAGIC     UNION ALL
# MAGIC     SELECT employee_id, MAX(endorsed_at) FROM skills_demo.skills_empleados.skill_endorsements GROUP BY employee_id
# MAGIC     UNION ALL
# MAGIC     SELECT employee_id, MAX(detected_at) FROM skills_demo.skills_empleados.skill_evidence GROUP BY employee_id
# MAGIC   ) activity
# MAGIC   GROUP BY employee_id
# MAGIC ),
# MAGIC
# MAGIC -- ========== COMBINAR TODOS LOS SCORES ==========
# MAGIC base_universe AS (
# MAGIC   SELECT DISTINCT employee_id, skill_canonical_id
# MAGIC   FROM (
# MAGIC     SELECT employee_id, skill_canonical_id FROM skills_demo.skills_empleados.skill_self_assessments WHERE is_current = TRUE
# MAGIC     UNION
# MAGIC     SELECT employee_id, skill_canonical_id FROM skills_demo.skills_empleados.skill_endorsements WHERE is_active = TRUE
# MAGIC     UNION
# MAGIC     SELECT employee_id, skill_canonical_id FROM skills_demo.skills_empleados.skill_evidence
# MAGIC   )
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   uuid() AS confidence_record_id,
# MAGIC   b.employee_id,
# MAGIC   b.skill_canonical_id,
# MAGIC   t.skill_name_en,
# MAGIC   t.category_l1,
# MAGIC   t.category_l2,
# MAGIC   
# MAGIC   -- Sub-scores individuales (para explicabilidad)
# MAGIC   COALESCE(cv.cv_evidence_score, 0) AS cv_evidence_score,
# MAGIC   COALESCE(sa.self_assessment_score, 0) AS self_assessment_score,
# MAGIC   COALESCE(me.manager_endorsement_score, 0) AS manager_endorsement_score,
# MAGIC   COALESCE(pe.peer_endorsement_score, 0) AS peer_endorsement_score,
# MAGIC   COALESCE(cs.certification_score, 0) AS certification_score,
# MAGIC   COALESCE(rec.recency_score, 50) AS recency_score,
# MAGIC   COALESCE(con.consistency_score, 50) AS consistency_score,
# MAGIC   COALESCE(fr.freshness_multiplier, 0.85) AS freshness_multiplier,
# MAGIC   
# MAGIC   -- FORMULA COMPUESTA
# MAGIC   ROUND(
# MAGIC     (
# MAGIC       COALESCE(cv.cv_evidence_score, 0)       * 0.20 +
# MAGIC       COALESCE(sa.self_assessment_score, 0)    * 0.10 +
# MAGIC       COALESCE(me.manager_endorsement_score, 0)* 0.25 +
# MAGIC       COALESCE(pe.peer_endorsement_score, 0)   * 0.15 +
# MAGIC       COALESCE(cs.certification_score, 0)      * 0.15 +
# MAGIC       COALESCE(rec.recency_score, 50)          * 0.10 +
# MAGIC       COALESCE(con.consistency_score, 50)      * 0.05
# MAGIC     ) * COALESCE(fr.freshness_multiplier, 0.85)
# MAGIC   , 1) AS confidence_score,
# MAGIC   
# MAGIC   -- TIER de interpretacion
# MAGIC   CASE
# MAGIC     WHEN ROUND((
# MAGIC       COALESCE(cv.cv_evidence_score, 0) * 0.20 +
# MAGIC       COALESCE(sa.self_assessment_score, 0) * 0.10 +
# MAGIC       COALESCE(me.manager_endorsement_score, 0) * 0.25 +
# MAGIC       COALESCE(pe.peer_endorsement_score, 0) * 0.15 +
# MAGIC       COALESCE(cs.certification_score, 0) * 0.15 +
# MAGIC       COALESCE(rec.recency_score, 50) * 0.10 +
# MAGIC       COALESCE(con.consistency_score, 50) * 0.05
# MAGIC     ) * COALESCE(fr.freshness_multiplier, 0.85), 1) >= 85 THEN 'Expert Verified'
# MAGIC     WHEN ROUND((
# MAGIC       COALESCE(cv.cv_evidence_score, 0) * 0.20 +
# MAGIC       COALESCE(sa.self_assessment_score, 0) * 0.10 +
# MAGIC       COALESCE(me.manager_endorsement_score, 0) * 0.25 +
# MAGIC       COALESCE(pe.peer_endorsement_score, 0) * 0.15 +
# MAGIC       COALESCE(cs.certification_score, 0) * 0.15 +
# MAGIC       COALESCE(rec.recency_score, 50) * 0.10 +
# MAGIC       COALESCE(con.consistency_score, 50) * 0.05
# MAGIC     ) * COALESCE(fr.freshness_multiplier, 0.85), 1) >= 70 THEN 'Confident'
# MAGIC     WHEN ROUND((
# MAGIC       COALESCE(cv.cv_evidence_score, 0) * 0.20 +
# MAGIC       COALESCE(sa.self_assessment_score, 0) * 0.10 +
# MAGIC       COALESCE(me.manager_endorsement_score, 0) * 0.25 +
# MAGIC       COALESCE(pe.peer_endorsement_score, 0) * 0.15 +
# MAGIC       COALESCE(cs.certification_score, 0) * 0.15 +
# MAGIC       COALESCE(rec.recency_score, 50) * 0.10 +
# MAGIC       COALESCE(con.consistency_score, 50) * 0.05
# MAGIC     ) * COALESCE(fr.freshness_multiplier, 0.85), 1) >= 50 THEN 'Developing'
# MAGIC     WHEN ROUND((
# MAGIC       COALESCE(cv.cv_evidence_score, 0) * 0.20 +
# MAGIC       COALESCE(sa.self_assessment_score, 0) * 0.10 +
# MAGIC       COALESCE(me.manager_endorsement_score, 0) * 0.25 +
# MAGIC       COALESCE(pe.peer_endorsement_score, 0) * 0.15 +
# MAGIC       COALESCE(cs.certification_score, 0) * 0.15 +
# MAGIC       COALESCE(rec.recency_score, 50) * 0.10 +
# MAGIC       COALESCE(con.consistency_score, 50) * 0.05
# MAGIC     ) * COALESCE(fr.freshness_multiplier, 0.85), 1) >= 30 THEN 'Declared'
# MAGIC     ELSE 'Unverified'
# MAGIC   END AS confidence_tier,
# MAGIC   
# MAGIC   -- Metadata de explicabilidad
# MAGIC   COALESCE(sa.declared_level, 0) AS self_declared_level,
# MAGIC   COALESCE(con.manager_level, 0) AS manager_assessed_level,
# MAGIC   COALESCE(con.peer_level, 0) AS peer_assessed_level,
# MAGIC   COALESCE(cv.evidence_count, 0) AS total_evidence_count,
# MAGIC   COALESCE(me.manager_endorsement_count, 0) AS num_manager_endorsements,
# MAGIC   COALESCE(pe.num_peer_endorsers, 0) AS num_peer_endorsers,
# MAGIC   COALESCE(cs.num_certifications, 0) AS num_certifications,
# MAGIC   cs.active_certification,
# MAGIC   COALESCE(rec.days_since_last_use, 999) AS days_since_last_use,
# MAGIC   COALESCE(fr.days_since_update, 999) AS days_since_profile_update,
# MAGIC   
# MAGIC   -- Acciones recomendadas
# MAGIC   CASE
# MAGIC     WHEN COALESCE(me.manager_endorsement_score, 0) = 0 THEN 'Request manager endorsement'
# MAGIC     WHEN COALESCE(pe.peer_endorsement_score, 0) = 0 THEN 'Seek peer endorsements'
# MAGIC     WHEN COALESCE(cs.certification_score, 0) = 0 AND t.is_technical THEN 'Consider certification'
# MAGIC     WHEN COALESCE(rec.recency_score, 50) < 50 THEN 'Update skill evidence (stale)'
# MAGIC     WHEN COALESCE(con.consistency_score, 50) < 50 THEN 'Resolve level discrepancy'
# MAGIC     ELSE 'Profile healthy'
# MAGIC   END AS recommended_action,
# MAGIC   
# MAGIC   current_timestamp() AS calculated_at
# MAGIC
# MAGIC FROM base_universe b
# MAGIC LEFT JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC   ON b.skill_canonical_id = t.skill_canonical_id
# MAGIC LEFT JOIN cv_evidence cv ON b.employee_id = cv.employee_id AND b.skill_canonical_id = cv.skill_canonical_id
# MAGIC LEFT JOIN self_assess sa ON b.employee_id = sa.employee_id AND b.skill_canonical_id = sa.skill_canonical_id
# MAGIC LEFT JOIN manager_end me ON b.employee_id = me.employee_id AND b.skill_canonical_id = me.skill_canonical_id
# MAGIC LEFT JOIN peer_end pe ON b.employee_id = pe.employee_id AND b.skill_canonical_id = pe.skill_canonical_id
# MAGIC LEFT JOIN cert_score cs ON b.employee_id = cs.employee_id AND b.skill_canonical_id = cs.skill_canonical_id
# MAGIC LEFT JOIN recency rec ON b.employee_id = rec.employee_id AND b.skill_canonical_id = rec.skill_canonical_id
# MAGIC LEFT JOIN consistency con ON b.employee_id = con.employee_id AND b.skill_canonical_id = con.skill_canonical_id
# MAGIC LEFT JOIN freshness fr ON b.employee_id = fr.employee_id;

# COMMAND ----------

# DBTITLE 1,Step 3 - Validate Confidence Distribution
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- VALIDAR gold_skill_confidence
# MAGIC -- ============================================================
# MAGIC
# MAGIC -- Distribucion de confidence tiers
# MAGIC SELECT 
# MAGIC   confidence_tier,
# MAGIC   COUNT(*) AS num_records,
# MAGIC   ROUND(AVG(confidence_score), 1) AS avg_score,
# MAGIC   ROUND(MIN(confidence_score), 1) AS min_score,
# MAGIC   ROUND(MAX(confidence_score), 1) AS max_score,
# MAGIC   ROUND(AVG(total_evidence_count), 1) AS avg_evidence,
# MAGIC   ROUND(AVG(num_peer_endorsers), 1) AS avg_peers
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC GROUP BY confidence_tier
# MAGIC ORDER BY avg_score DESC;

# COMMAND ----------

# DBTITLE 1,Step 3 - Explainability Example
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- Ejemplo de explicabilidad: Top-10 scores mas altos
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT 
# MAGIC   employee_id,
# MAGIC   skill_name_en,
# MAGIC   confidence_score,
# MAGIC   confidence_tier,
# MAGIC   -- Desglose visual
# MAGIC   CONCAT(
# MAGIC     'CV:', ROUND(cv_evidence_score * 0.20, 0), ' | ',
# MAGIC     'Self:', ROUND(self_assessment_score * 0.10, 0), ' | ',
# MAGIC     'Mgr:', ROUND(manager_endorsement_score * 0.25, 0), ' | ',
# MAGIC     'Peer:', ROUND(peer_endorsement_score * 0.15, 0), ' | ',
# MAGIC     'Cert:', ROUND(certification_score * 0.15, 0), ' | ',
# MAGIC     'Recent:', ROUND(recency_score * 0.10, 0), ' | ',
# MAGIC     'Consist:', ROUND(consistency_score * 0.05, 0),
# MAGIC     ' [x', ROUND(freshness_multiplier, 2), ']'
# MAGIC   ) AS score_breakdown,
# MAGIC   recommended_action
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC ORDER BY confidence_score DESC
# MAGIC LIMIT 10;

# COMMAND ----------

# DBTITLE 1,Profile Score Header
# MAGIC %md
# MAGIC ## Paso 4: Profile Confidence Score
# MAGIC
# MAGIC Agregación a nivel empleado: ¿cuánta confianza tenemos en el perfil completo?

# COMMAND ----------

# DBTITLE 1,Step 4 - Profile Confidence Score
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PROFILE CONFIDENCE SCORE: Indicador a nivel empleado
# MAGIC -- ============================================================
# MAGIC -- Formula:
# MAGIC --   profile_confidence = weighted_avg(skill_confidence)
# MAGIC --                      * coverage_factor
# MAGIC --                      * freshness_factor
# MAGIC --
# MAGIC -- Donde:
# MAGIC --   - weighted_avg: media ponderada por importancia del skill
# MAGIC --   - coverage_factor: % de skills del rol que tiene evaluadas
# MAGIC --   - freshness_factor: penalizacion por perfil antiguo
# MAGIC
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_profile_confidence AS
# MAGIC
# MAGIC WITH skill_scores AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     COUNT(*) AS total_skills,
# MAGIC     AVG(confidence_score) AS avg_confidence,
# MAGIC     -- Media ponderada: skills tecnicas pesan mas
# MAGIC     AVG(CASE WHEN category_l1 = 'Technology' THEN confidence_score * 1.2 ELSE confidence_score END) AS weighted_avg,
# MAGIC     -- Diversidad de tiers
# MAGIC     SUM(CASE WHEN confidence_tier = 'Expert Verified' THEN 1 ELSE 0 END) AS expert_skills,
# MAGIC     SUM(CASE WHEN confidence_tier = 'Confident' THEN 1 ELSE 0 END) AS confident_skills,
# MAGIC     SUM(CASE WHEN confidence_tier = 'Developing' THEN 1 ELSE 0 END) AS developing_skills,
# MAGIC     SUM(CASE WHEN confidence_tier = 'Declared' THEN 1 ELSE 0 END) AS declared_skills,
# MAGIC     SUM(CASE WHEN confidence_tier = 'Unverified' THEN 1 ELSE 0 END) AS unverified_skills,
# MAGIC     -- Coverage: skills con evidencia fuerte vs total
# MAGIC     SUM(CASE WHEN total_evidence_count >= 2 THEN 1 ELSE 0 END) * 1.0 / COUNT(*) AS evidence_coverage,
# MAGIC     -- Endorsement coverage
# MAGIC     SUM(CASE WHEN num_manager_endorsements > 0 THEN 1 ELSE 0 END) * 1.0 / COUNT(*) AS manager_coverage,
# MAGIC     -- Freshness
# MAGIC     MIN(days_since_profile_update) AS days_since_update,
# MAGIC     MIN(freshness_multiplier) AS profile_freshness
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC   GROUP BY employee_id
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   total_skills,
# MAGIC   
# MAGIC   -- Profile Confidence Score (0-100)
# MAGIC   ROUND(
# MAGIC     LEAST(100,
# MAGIC       weighted_avg
# MAGIC       * (0.5 + 0.5 * evidence_coverage)  -- Coverage factor: 50% base + 50% por cobertura
# MAGIC       * profile_freshness                -- Freshness decay
# MAGIC     )
# MAGIC   , 1) AS profile_confidence_score,
# MAGIC   
# MAGIC   -- Profile Tier
# MAGIC   CASE
# MAGIC     WHEN ROUND(weighted_avg * (0.5 + 0.5 * evidence_coverage) * profile_freshness, 1) >= 75 THEN 'Highly Trusted'
# MAGIC     WHEN ROUND(weighted_avg * (0.5 + 0.5 * evidence_coverage) * profile_freshness, 1) >= 55 THEN 'Trusted'
# MAGIC     WHEN ROUND(weighted_avg * (0.5 + 0.5 * evidence_coverage) * profile_freshness, 1) >= 35 THEN 'Partially Verified'
# MAGIC     ELSE 'Needs Attention'
# MAGIC   END AS profile_tier,
# MAGIC   
# MAGIC   -- Desglose
# MAGIC   ROUND(avg_confidence, 1) AS avg_skill_confidence,
# MAGIC   expert_skills,
# MAGIC   confident_skills,
# MAGIC   developing_skills,
# MAGIC   declared_skills,
# MAGIC   unverified_skills,
# MAGIC   ROUND(evidence_coverage * 100, 0) AS pct_with_evidence,
# MAGIC   ROUND(manager_coverage * 100, 0) AS pct_manager_endorsed,
# MAGIC   days_since_update,
# MAGIC   profile_freshness,
# MAGIC   
# MAGIC   -- Accion prioritaria
# MAGIC   CASE
# MAGIC     WHEN evidence_coverage < 0.3 THEN 'Add evidence for more skills (projects, repos)'
# MAGIC     WHEN manager_coverage < 0.4 THEN 'Request manager review of key skills'
# MAGIC     WHEN unverified_skills > total_skills * 0.4 THEN 'Too many unverified skills - reduce or validate'
# MAGIC     WHEN days_since_update > 365 THEN 'Profile stale - trigger update campaign'
# MAGIC     WHEN declared_skills > confident_skills + expert_skills THEN 'Seek endorsements to uplift declared skills'
# MAGIC     ELSE 'Profile in good shape'
# MAGIC   END AS priority_action,
# MAGIC   
# MAGIC   current_timestamp() AS calculated_at
# MAGIC FROM skill_scores;
# MAGIC
# MAGIC -- Preview
# MAGIC SELECT profile_tier, COUNT(*) AS employees, 
# MAGIC        ROUND(AVG(profile_confidence_score), 1) AS avg_score,
# MAGIC        ROUND(AVG(total_skills), 0) AS avg_skills
# MAGIC FROM skills_demo.skills_empleados.v_profile_confidence
# MAGIC GROUP BY profile_tier
# MAGIC ORDER BY avg_score DESC;

# COMMAND ----------

# DBTITLE 1,Step 4 - Employee Skill Scorecard View
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- VISTA: Scorecard individual (para la App y Dashboard)
# MAGIC -- ============================================================
# MAGIC -- Un empleado especifico con todo el contexto visual.
# MAGIC
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_employee_skill_scorecard AS
# MAGIC
# MAGIC SELECT
# MAGIC   gc.employee_id,
# MAGIC   gc.skill_name_en,
# MAGIC   gc.category_l1,
# MAGIC   gc.category_l2,
# MAGIC   gc.confidence_score,
# MAGIC   gc.confidence_tier,
# MAGIC   
# MAGIC   -- Barra visual desglosada (para stacked bar chart)
# MAGIC   ROUND(gc.cv_evidence_score * 0.20, 1) AS contrib_cv,
# MAGIC   ROUND(gc.self_assessment_score * 0.10, 1) AS contrib_self,
# MAGIC   ROUND(gc.manager_endorsement_score * 0.25, 1) AS contrib_manager,
# MAGIC   ROUND(gc.peer_endorsement_score * 0.15, 1) AS contrib_peer,
# MAGIC   ROUND(gc.certification_score * 0.15, 1) AS contrib_cert,
# MAGIC   ROUND(gc.recency_score * 0.10, 1) AS contrib_recency,
# MAGIC   ROUND(gc.consistency_score * 0.05, 1) AS contrib_consistency,
# MAGIC   
# MAGIC   -- Indicadores de estado
# MAGIC   gc.self_declared_level,
# MAGIC   gc.manager_assessed_level,
# MAGIC   gc.num_peer_endorsers,
# MAGIC   gc.active_certification,
# MAGIC   gc.days_since_last_use,
# MAGIC   gc.recommended_action,
# MAGIC   
# MAGIC   -- Profile-level context
# MAGIC   pc.profile_confidence_score,
# MAGIC   pc.profile_tier
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC LEFT JOIN skills_demo.skills_empleados.v_profile_confidence pc
# MAGIC   ON gc.employee_id = pc.employee_id;
# MAGIC
# MAGIC SELECT 'Scorecard view created' AS status;

# COMMAND ----------

# DBTITLE 1,Recommendations & Genie Instructions
# MAGIC %md
# MAGIC ## Paso 5: Recomendaciones Visuales y Preguntas de Negocio
# MAGIC
# MAGIC ### Dashboard Design (AI/BI Lakeview)
# MAGIC
# MAGIC **Panel 1: KPIs principales**
# MAGIC | KPI | Query |
# MAGIC |-----|-------|
# MAGIC | Avg Profile Confidence | `AVG(profile_confidence_score)` |
# MAGIC | % Profiles Trusted+ | `SUM(CASE WHEN profile_tier IN ('Highly Trusted','Trusted')) / COUNT(*)` |
# MAGIC | Skills sin manager endorsement | `SUM(CASE WHEN manager_endorsement_score = 0)` |
# MAGIC | Perfiles stale (>365d) | `SUM(CASE WHEN days_since_update > 365)` |
# MAGIC
# MAGIC **Panel 2: Heatmap**
# MAGIC - Eje X: `category_l2` (Data & AI, Cloud, Security...)
# MAGIC - Eje Y: `confidence_tier` (Expert → Unverified)
# MAGIC - Color: COUNT de employee-skill pairs
# MAGIC - Insight: ¿Dónde tenemos skills verified vs declared?
# MAGIC
# MAGIC **Panel 3: Stacked Bar per Employee**
# MAGIC - Vista `v_employee_skill_scorecard`
# MAGIC - Barra apilada por `contrib_*` (cv, self, manager, peer, cert, recency, consistency)
# MAGIC - Cada segmento coloreado por fuente
# MAGIC - Tooltip: detalle del sub-score
# MAGIC
# MAGIC **Panel 4: Waterfall de un empleado**
# MAGIC - Seleccionar employee_id como filtro
# MAGIC - Barra de progreso 0→100 mostrando cómo se construye el score
# MAGIC - Cada paso añade su contribución ponderada
# MAGIC
# MAGIC **Panel 5: Action Items**
# MAGIC - `recommended_action` agrupado por tipo
# MAGIC - Drill-down a empleados específicos
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Databricks App (Streamlit)
# MAGIC
# MAGIC **Funcionalidades:**
# MAGIC 1. **Scorecard individual**, Radar chart con 7 dimensiones por skill
# MAGIC 2. **Comparador**, Side-by-side de 2 empleados en la misma skill
# MAGIC 3. **Acciones pendientes**, Lista priorizada de endorsements por solicitar
# MAGIC 4. **Historial de confianza**, Evolución temporal del score (requiere snapshot)
# MAGIC 5. **Trigger de endorsement**, Botón que envía request al manager/peer
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Preguntas que Genie debe responder
# MAGIC
# MAGIC **People Analytics (HRBPs):**
# MAGIC 1. "¿Cuántos empleados tienen Python con confidence > 70?"
# MAGIC 2. "¿Qué porcentaje de skills en Cybersecurity están verificadas por manager?"
# MAGIC 3. "¿Cuáles son los empleados con perfil más completo en Data & AI?"
# MAGIC 4. "Dame los 10 empleados con más skills en tier Expert Verified"
# MAGIC 5. "¿Qué skills tienen mayor discrepancia entre self-assessment y manager?"
# MAGIC
# MAGIC **Recruiting:**
# MAGIC 6. "¿Quién tiene Kubernetes certificado y con score > 80?"
# MAGIC 7. "Lista candidatos internos para un rol de ML Engineer (ML + Python + Spark > 60)"
# MAGIC 8. "¿Cuántas personas tienen Generative AI como skill emergente?"
# MAGIC
# MAGIC **Managers:**
# MAGIC 9. "¿Qué skills de mi equipo necesitan endorsement urgente?"
# MAGIC 10. "¿Cuál es el profile confidence promedio de mi equipo vs la org?"
# MAGIC 11. "Muéstrame las skills con recency < 50 en mi equipo (riesgo de obsolescencia)"
# MAGIC
# MAGIC **Governance:**
# MAGIC 12. "¿Cuántos perfiles llevan más de 6 meses sin actualizar?"
# MAGIC 13. "¿Cuál es la distribución de confidence tiers por departamento?"
# MAGIC 14. "¿Qué certificaciones están a punto de caducar en los próximos 90 días?"
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Instrucciones para Genie Space
# MAGIC
# MAGIC ```
# MAGIC Tablas a registrar:
# MAGIC - skills_demo.skills_empleados.gold_skill_confidence
# MAGIC - skills_demo.skills_empleados.v_profile_confidence  
# MAGIC - skills_demo.skills_empleados.v_employee_skill_scorecard
# MAGIC - skills_demo.skills_empleados.skill_endorsements
# MAGIC - skills_demo.skills_empleados.skill_certifications
# MAGIC
# MAGIC Instrucciones:
# MAGIC - confidence_score va de 0 a 100. Mayor es mejor.
# MAGIC - confidence_tier tiene 5 valores ordenados: Expert Verified > Confident > Developing > Declared > Unverified
# MAGIC - profile_confidence_score es el indicador agregado a nivel persona
# MAGIC - Para filtrar por skill, usar skill_name_en (siempre en ingles)
# MAGIC - Para certificaciones, is_expired=FALSE son las vigentes
# MAGIC - recommended_action sugiere que hacer para mejorar el score
# MAGIC - contrib_* muestra cuanto aporta cada fuente al score total
# MAGIC ```

# COMMAND ----------

# DBTITLE 1,Step 5 - Expiring Certifications View
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- BONUS: Vista para certificaciones a punto de caducar
# MAGIC -- ============================================================
# MAGIC
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_expiring_certifications AS
# MAGIC
# MAGIC SELECT
# MAGIC   c.employee_id,
# MAGIC   c.certification_name,
# MAGIC   c.issuer,
# MAGIC   c.expiry_date,
# MAGIC   DATEDIFF(c.expiry_date, current_date()) AS days_until_expiry,
# MAGIC   CASE
# MAGIC     WHEN DATEDIFF(c.expiry_date, current_date()) <= 30 THEN 'Critical'
# MAGIC     WHEN DATEDIFF(c.expiry_date, current_date()) <= 90 THEN 'Warning'
# MAGIC     WHEN DATEDIFF(c.expiry_date, current_date()) <= 180 THEN 'Plan Renewal'
# MAGIC     ELSE 'OK'
# MAGIC   END AS urgency,
# MAGIC   t.skill_name_en,
# MAGIC   gc.confidence_score AS current_skill_confidence
# MAGIC FROM skills_demo.skills_empleados.skill_certifications c
# MAGIC JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC   ON c.skill_canonical_id = t.skill_canonical_id
# MAGIC LEFT JOIN skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC   ON c.employee_id = gc.employee_id AND c.skill_canonical_id = gc.skill_canonical_id
# MAGIC WHERE c.is_expired = FALSE
# MAGIC   AND c.expiry_date <= DATEADD(DAY, 180, current_date())
# MAGIC ORDER BY days_until_expiry ASC;
# MAGIC
# MAGIC -- Preview
# MAGIC SELECT urgency, COUNT(*) AS certs, ROUND(AVG(current_skill_confidence), 1) AS avg_confidence
# MAGIC FROM skills_demo.skills_empleados.v_expiring_certifications
# MAGIC GROUP BY urgency
# MAGIC ORDER BY 
# MAGIC   CASE urgency WHEN 'Critical' THEN 1 WHEN 'Warning' THEN 2 ELSE 3 END;

# COMMAND ----------

# DBTITLE 1,Step 5 - Discrepancy Detection View
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- BONUS: Vista de discrepancias entre fuentes
# MAGIC -- ============================================================
# MAGIC -- Detecta skills donde self vs manager vs peers no coinciden
# MAGIC
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_skill_discrepancies AS
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   skill_name_en,
# MAGIC   self_declared_level,
# MAGIC   manager_assessed_level,
# MAGIC   ROUND(peer_assessed_level, 1) AS peer_assessed_level,
# MAGIC   ABS(self_declared_level - manager_assessed_level) AS self_vs_manager_gap,
# MAGIC   CASE
# MAGIC     WHEN self_declared_level > manager_assessed_level + 1 THEN 'Over-confident (self > manager)'
# MAGIC     WHEN manager_assessed_level > self_declared_level + 1 THEN 'Under-confident (manager > self)'
# MAGIC     WHEN ABS(self_declared_level - ROUND(peer_assessed_level)) > 1 THEN 'Peer disagreement'
# MAGIC     ELSE 'Aligned'
# MAGIC   END AS discrepancy_type,
# MAGIC   confidence_score,
# MAGIC   consistency_score
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC WHERE self_declared_level > 0 
# MAGIC   AND manager_assessed_level > 0
# MAGIC   AND (ABS(self_declared_level - manager_assessed_level) > 1
# MAGIC     OR ABS(self_declared_level - ROUND(peer_assessed_level, 0)) > 1)
# MAGIC ORDER BY self_vs_manager_gap DESC;
# MAGIC
# MAGIC -- Preview
# MAGIC SELECT discrepancy_type, COUNT(*) AS cases,
# MAGIC        ROUND(AVG(confidence_score), 1) AS avg_confidence
# MAGIC FROM skills_demo.skills_empleados.v_skill_discrepancies
# MAGIC GROUP BY discrepancy_type
# MAGIC ORDER BY cases DESC;