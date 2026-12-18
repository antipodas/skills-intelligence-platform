# Databricks notebook source
# DBTITLE 1,Architecture & Logic Design
# MAGIC %md
# MAGIC # 🧠 Perfil Enriquecido con IA para Equipos de People
# MAGIC
# MAGIC ## Objetivo
# MAGIC Construir la capa Gold que permite a People/HRBPs tener una **visión 360º explicable** de cada empleado: gaps vs rol, posición vs peers, frescura del perfil y un resumen narrativo generado por IA.
# MAGIC
# MAGIC ## Modelo de Datos
# MAGIC
# MAGIC ```
# MAGIC gold_skill_confidence (input)
# MAGIC │
# MAGIC ├── gold_skill_gap              → Empleado vs requisitos de su rol
# MAGIC ├── gold_role_peer_baseline     → Benchmark: percentiles por skill+rol
# MAGIC ├── gold_profile_staleness      → Frescura + alertas de actualización
# MAGIC └── gold_employee_narrative     → Resumen IA en castellano
# MAGIC ```
# MAGIC
# MAGIC ## Lógica de Gap Analysis
# MAGIC
# MAGIC | Categoría | Criterio | Acción |
# MAGIC |-----------|----------|--------|
# MAGIC | **Gap Crítico** | skill requerida (`must_have`) con confidence < 40 | Plan de desarrollo urgente |
# MAGIC | **Gap Moderado** | skill requerida (`must_have`) con 40 ≤ confidence < 65 | Incluir en IDP trimestral |
# MAGIC | **Oportunidad** | skill deseada (`nice_to_have`) no cubierta | Sugerir como crecimiento |
# MAGIC | **Fortaleza** | skill requerida con confidence ≥ 75 | Reconocer, considerar mentoring |
# MAGIC | **Superación** | confidence > peer_p75 para esa skill | Candidato a referente/mentor |
# MAGIC
# MAGIC ## Criterios de Stale Profile
# MAGIC
# MAGIC | Días sin actividad | Tier | Alerta |
# MAGIC |--------------------|------|--------|
# MAGIC | 0-90 | Fresh | Sin acción |
# MAGIC | 91-180 | Aging | Recordatorio suave |
# MAGIC | 181-365 | Stale | Recordatorio formal + penalización score |
# MAGIC | 366-730 | Very Stale | Escalado a HRBP |
# MAGIC | >730 | Abandoned | Requiere intervención directa |

# COMMAND ----------

# DBTITLE 1,Set Context
# MAGIC %sql
# MAGIC USE CATALOG skills_demo;
# MAGIC USE SCHEMA skills_empleados;

# COMMAND ----------

# DBTITLE 1,Role Requirements Header
# MAGIC %md
# MAGIC ## Paso 1: Poblar Requisitos de Rol
# MAGIC
# MAGIC Definimos qué skills necesita cada rol (job_title + level) con pesos y niveles mínimos.

# COMMAND ----------

# DBTITLE 1,Step 1 - Populate Role Skill Requirements
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- POBLAR ROLE_SKILL_REQUIREMENTS: Skills por rol
# MAGIC -- ============================================================
# MAGIC
# MAGIC TRUNCATE TABLE skills_demo.skills_empleados.role_skill_requirements_silver;
# MAGIC
# MAGIC INSERT INTO skills_demo.skills_empleados.role_skill_requirements_silver
# MAGIC (requirement_id, role_id, role_title, department, job_level,
# MAGIC  skill_canonical_id, requirement_type, minimum_level, weight, created_at)
# MAGIC SELECT uuid(), role_id, role_title, department, job_level,
# MAGIC        skill_canonical_id, requirement_type, minimum_level, weight, current_timestamp()
# MAGIC FROM VALUES
# MAGIC -- === Data Engineer (Data & AI) ===
# MAGIC ('ROLE-DE', 'Data Engineer', 'Data & AI', 'IC3', 'SKILL-0001', 'must_have', 65, 0.20),
# MAGIC ('ROLE-DE', 'Data Engineer', 'Data & AI', 'IC3', 'SKILL-0005', 'must_have', 70, 0.20),
# MAGIC ('ROLE-DE', 'Data Engineer', 'Data & AI', 'IC3', 'SKILL-0014', 'must_have', 60, 0.15),
# MAGIC ('ROLE-DE', 'Data Engineer', 'Data & AI', 'IC3', 'SKILL-0015', 'must_have', 55, 0.15),
# MAGIC ('ROLE-DE', 'Data Engineer', 'Data & AI', 'IC3', 'SKILL-0016', 'must_have', 50, 0.10),
# MAGIC ('ROLE-DE', 'Data Engineer', 'Data & AI', 'IC3', 'SKILL-0025', 'nice_to_have', 40, 0.08),
# MAGIC ('ROLE-DE', 'Data Engineer', 'Data & AI', 'IC3', 'SKILL-0033', 'nice_to_have', 35, 0.06),
# MAGIC ('ROLE-DE', 'Data Engineer', 'Data & AI', 'IC3', 'SKILL-0018', 'nice_to_have', 40, 0.06),
# MAGIC
# MAGIC -- === ML Engineer (Data & AI) ===
# MAGIC ('ROLE-MLE', 'ML Engineer', 'Data & AI', 'IC3', 'SKILL-0001', 'must_have', 70, 0.20),
# MAGIC ('ROLE-MLE', 'ML Engineer', 'Data & AI', 'IC3', 'SKILL-0010', 'must_have', 70, 0.25),
# MAGIC ('ROLE-MLE', 'ML Engineer', 'Data & AI', 'IC3', 'SKILL-0011', 'must_have', 55, 0.15),
# MAGIC ('ROLE-MLE', 'ML Engineer', 'Data & AI', 'IC3', 'SKILL-0017', 'must_have', 50, 0.10),
# MAGIC ('ROLE-MLE', 'ML Engineer', 'Data & AI', 'IC3', 'SKILL-0014', 'nice_to_have', 45, 0.10),
# MAGIC ('ROLE-MLE', 'ML Engineer', 'Data & AI', 'IC3', 'SKILL-0013', 'nice_to_have', 40, 0.10),
# MAGIC ('ROLE-MLE', 'ML Engineer', 'Data & AI', 'IC3', 'SKILL-0023', 'nice_to_have', 40, 0.10),
# MAGIC
# MAGIC -- === Cloud Engineer (Cloud & Infrastructure) ===
# MAGIC ('ROLE-CE', 'Cloud Engineer', 'Cloud & Infrastructure', 'IC3', 'SKILL-0033', 'must_have', 65, 0.20),
# MAGIC ('ROLE-CE', 'Cloud Engineer', 'Cloud & Infrastructure', 'IC3', 'SKILL-0034', 'must_have', 60, 0.15),
# MAGIC ('ROLE-CE', 'Cloud Engineer', 'Cloud & Infrastructure', 'IC3', 'SKILL-0035', 'must_have', 60, 0.15),
# MAGIC ('ROLE-CE', 'Cloud Engineer', 'Cloud & Infrastructure', 'IC3', 'SKILL-0036', 'must_have', 55, 0.15),
# MAGIC ('ROLE-CE', 'Cloud Engineer', 'Cloud & Infrastructure', 'IC3', 'SKILL-0037', 'must_have', 50, 0.10),
# MAGIC ('ROLE-CE', 'Cloud Engineer', 'Cloud & Infrastructure', 'IC3', 'SKILL-0030', 'nice_to_have', 45, 0.10),
# MAGIC ('ROLE-CE', 'Cloud Engineer', 'Cloud & Infrastructure', 'IC3', 'SKILL-0038', 'nice_to_have', 40, 0.08),
# MAGIC ('ROLE-CE', 'Cloud Engineer', 'Cloud & Infrastructure', 'IC3', 'SKILL-0039', 'nice_to_have', 35, 0.07),
# MAGIC
# MAGIC -- === Network Engineer (Network Engineering) ===
# MAGIC ('ROLE-NE', 'Network Engineer', 'Network Engineering', 'IC3', 'SKILL-0040', 'must_have', 70, 0.20),
# MAGIC ('ROLE-NE', 'Network Engineer', 'Network Engineering', 'IC3', 'SKILL-0041', 'must_have', 60, 0.15),
# MAGIC ('ROLE-NE', 'Network Engineer', 'Network Engineering', 'IC3', 'SKILL-0043', 'must_have', 55, 0.15),
# MAGIC ('ROLE-NE', 'Network Engineer', 'Network Engineering', 'IC3', 'SKILL-0045', 'must_have', 55, 0.15),
# MAGIC ('ROLE-NE', 'Network Engineer', 'Network Engineering', 'IC3', 'SKILL-0046', 'nice_to_have', 40, 0.10),
# MAGIC ('ROLE-NE', 'Network Engineer', 'Network Engineering', 'IC3', 'SKILL-0044', 'nice_to_have', 35, 0.10),
# MAGIC ('ROLE-NE', 'Network Engineer', 'Network Engineering', 'IC3', 'SKILL-0037', 'nice_to_have', 40, 0.08),
# MAGIC
# MAGIC -- === Security Analyst (Cybersecurity) ===
# MAGIC ('ROLE-SA', 'Security Analyst', 'Cybersecurity', 'IC3', 'SKILL-0050', 'must_have', 65, 0.20),
# MAGIC ('ROLE-SA', 'Security Analyst', 'Cybersecurity', 'IC3', 'SKILL-0051', 'must_have', 60, 0.18),
# MAGIC ('ROLE-SA', 'Security Analyst', 'Cybersecurity', 'IC3', 'SKILL-0052', 'must_have', 60, 0.18),
# MAGIC ('ROLE-SA', 'Security Analyst', 'Cybersecurity', 'IC3', 'SKILL-0045', 'must_have', 55, 0.14),
# MAGIC ('ROLE-SA', 'Security Analyst', 'Cybersecurity', 'IC3', 'SKILL-0054', 'nice_to_have', 40, 0.10),
# MAGIC ('ROLE-SA', 'Security Analyst', 'Cybersecurity', 'IC3', 'SKILL-0055', 'nice_to_have', 45, 0.10),
# MAGIC ('ROLE-SA', 'Security Analyst', 'Cybersecurity', 'IC3', 'SKILL-0053', 'nice_to_have', 40, 0.10),
# MAGIC
# MAGIC -- === People Partner (People & HR) ===
# MAGIC ('ROLE-PP', 'People Partner', 'People & HR', 'IC3', 'SKILL-0100', 'must_have', 65, 0.20),
# MAGIC ('ROLE-PP', 'People Partner', 'People & HR', 'IC3', 'SKILL-0101', 'must_have', 60, 0.18),
# MAGIC ('ROLE-PP', 'People Partner', 'People & HR', 'IC3', 'SKILL-0091', 'must_have', 60, 0.15),
# MAGIC ('ROLE-PP', 'People Partner', 'People & HR', 'IC3', 'SKILL-0019', 'must_have', 50, 0.12),
# MAGIC ('ROLE-PP', 'People Partner', 'People & HR', 'IC3', 'SKILL-0082', 'nice_to_have', 45, 0.10),
# MAGIC ('ROLE-PP', 'People Partner', 'People & HR', 'IC3', 'SKILL-0105', 'nice_to_have', 40, 0.10),
# MAGIC ('ROLE-PP', 'People Partner', 'People & HR', 'IC3', 'SKILL-0106', 'nice_to_have', 35, 0.08),
# MAGIC ('ROLE-PP', 'People Partner', 'People & HR', 'IC3', 'SKILL-0107', 'nice_to_have', 35, 0.07),
# MAGIC
# MAGIC -- === Software Engineer (Software Engineering) ===
# MAGIC ('ROLE-SWE', 'Software Engineer', 'Software Engineering', 'IC3', 'SKILL-0001', 'must_have', 60, 0.15),
# MAGIC ('ROLE-SWE', 'Software Engineer', 'Software Engineering', 'IC3', 'SKILL-0003', 'must_have', 60, 0.15),
# MAGIC ('ROLE-SWE', 'Software Engineer', 'Software Engineering', 'IC3', 'SKILL-0064', 'must_have', 65, 0.12),
# MAGIC ('ROLE-SWE', 'Software Engineer', 'Software Engineering', 'IC3', 'SKILL-0060', 'must_have', 55, 0.12),
# MAGIC ('ROLE-SWE', 'Software Engineer', 'Software Engineering', 'IC3', 'SKILL-0061', 'must_have', 55, 0.12),
# MAGIC ('ROLE-SWE', 'Software Engineer', 'Software Engineering', 'IC3', 'SKILL-0036', 'must_have', 50, 0.10),
# MAGIC ('ROLE-SWE', 'Software Engineer', 'Software Engineering', 'IC3', 'SKILL-0066', 'nice_to_have', 40, 0.08),
# MAGIC ('ROLE-SWE', 'Software Engineer', 'Software Engineering', 'IC3', 'SKILL-0062', 'nice_to_have', 40, 0.08),
# MAGIC ('ROLE-SWE', 'Software Engineer', 'Software Engineering', 'IC3', 'SKILL-0065', 'nice_to_have', 45, 0.08),
# MAGIC
# MAGIC -- === Product Manager (Product & Strategy) ===
# MAGIC ('ROLE-PM', 'Product Manager', 'Product & Strategy', 'IC3', 'SKILL-0070', 'must_have', 65, 0.22),
# MAGIC ('ROLE-PM', 'Product Manager', 'Product & Strategy', 'IC3', 'SKILL-0071', 'must_have', 60, 0.18),
# MAGIC ('ROLE-PM', 'Product Manager', 'Product & Strategy', 'IC3', 'SKILL-0072', 'must_have', 55, 0.12),
# MAGIC ('ROLE-PM', 'Product Manager', 'Product & Strategy', 'IC3', 'SKILL-0073', 'must_have', 50, 0.12),
# MAGIC ('ROLE-PM', 'Product Manager', 'Product & Strategy', 'IC3', 'SKILL-0091', 'must_have', 60, 0.12),
# MAGIC ('ROLE-PM', 'Product Manager', 'Product & Strategy', 'IC3', 'SKILL-0074', 'nice_to_have', 40, 0.10),
# MAGIC ('ROLE-PM', 'Product Manager', 'Product & Strategy', 'IC3', 'SKILL-0075', 'nice_to_have', 40, 0.08),
# MAGIC ('ROLE-PM', 'Product Manager', 'Product & Strategy', 'IC3', 'SKILL-0020', 'nice_to_have', 35, 0.06)
# MAGIC
# MAGIC AS t(role_id, role_title, department, job_level, skill_canonical_id, requirement_type, minimum_level, weight);
# MAGIC
# MAGIC SELECT role_title, department,
# MAGIC   SUM(CASE WHEN requirement_type = 'must_have' THEN 1 ELSE 0 END) AS must_have_skills,
# MAGIC   SUM(CASE WHEN requirement_type = 'nice_to_have' THEN 1 ELSE 0 END) AS nice_to_have_skills,
# MAGIC   ROUND(SUM(weight), 2) AS total_weight
# MAGIC FROM skills_demo.skills_empleados.role_skill_requirements_silver
# MAGIC GROUP BY role_title, department
# MAGIC ORDER BY role_title;

# COMMAND ----------

# DBTITLE 1,Peer Baseline Header
# MAGIC %md
# MAGIC ## Paso 2: Peer Baseline (Benchmark por Rol)
# MAGIC
# MAGIC Calcular percentiles de confidence por skill dentro de cada rol para saber dónde está cada empleado respecto a sus peers.

# COMMAND ----------

# DBTITLE 1,Step 2 - Peer Baseline Calculation
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD_ROLE_PEER_BASELINE: Benchmark de skills por rol
# MAGIC -- ============================================================
# MAGIC -- Para cada (rol, skill): media, mediana, p25, p75 del confidence_score
# MAGIC -- entre todos los empleados asignados a ese rol.
# MAGIC --
# MAGIC -- NOTA: Como no tenemos role_id asignado por empleado directamente,
# MAGIC -- aproximamos asignando el rol más probable por department de la demo.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.gold_role_peer_baseline AS
# MAGIC
# MAGIC WITH 
# MAGIC -- Asignar rol a cada empleado basado en department (simplificación demo)
# MAGIC employee_roles AS (
# MAGIC   SELECT DISTINCT
# MAGIC     gc.employee_id,
# MAGIC     r.role_id,
# MAGIC     r.role_title,
# MAGIC     r.department
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC   CROSS JOIN (
# MAGIC     SELECT DISTINCT role_id, role_title, department
# MAGIC     FROM skills_demo.skills_empleados.role_skill_requirements_silver
# MAGIC   ) r
# MAGIC   -- Asignación aleatoria determinista (para la demo: hash-based)
# MAGIC   WHERE ABS(HASH(gc.employee_id, r.role_id)) % 7 = 0
# MAGIC ),
# MAGIC
# MAGIC -- Skills de cada empleado + su rol asignado
# MAGIC skills_by_role AS (
# MAGIC   SELECT
# MAGIC     er.role_id,
# MAGIC     er.role_title,
# MAGIC     er.department,
# MAGIC     gc.employee_id,
# MAGIC     gc.skill_canonical_id,
# MAGIC     gc.skill_name_en,
# MAGIC     gc.confidence_score
# MAGIC   FROM employee_roles er
# MAGIC   JOIN skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC     ON er.employee_id = gc.employee_id
# MAGIC   JOIN skills_demo.skills_empleados.role_skill_requirements_silver rsr
# MAGIC     ON er.role_id = rsr.role_id AND gc.skill_canonical_id = rsr.skill_canonical_id
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   role_id,
# MAGIC   role_title,
# MAGIC   department,
# MAGIC   skill_canonical_id,
# MAGIC   skill_name_en,
# MAGIC   COUNT(DISTINCT employee_id) AS num_peers,
# MAGIC   ROUND(AVG(confidence_score), 1) AS peer_avg,
# MAGIC   ROUND(PERCENTILE(confidence_score, 0.25), 1) AS peer_p25,
# MAGIC   ROUND(PERCENTILE(confidence_score, 0.50), 1) AS peer_median,
# MAGIC   ROUND(PERCENTILE(confidence_score, 0.75), 1) AS peer_p75,
# MAGIC   ROUND(MIN(confidence_score), 1) AS peer_min,
# MAGIC   ROUND(MAX(confidence_score), 1) AS peer_max,
# MAGIC   ROUND(STDDEV(confidence_score), 1) AS peer_stddev,
# MAGIC   current_timestamp() AS calculated_at
# MAGIC FROM skills_by_role
# MAGIC GROUP BY role_id, role_title, department, skill_canonical_id, skill_name_en
# MAGIC HAVING COUNT(DISTINCT employee_id) >= 3;  -- Necesitamos al menos 3 peers para benchmark
# MAGIC
# MAGIC -- Preview
# MAGIC SELECT role_title, skill_name_en, num_peers, peer_avg, peer_median, peer_p75
# MAGIC FROM skills_demo.skills_empleados.gold_role_peer_baseline
# MAGIC ORDER BY role_title, peer_avg DESC
# MAGIC LIMIT 20;

# COMMAND ----------

# DBTITLE 1,Gap Analysis Header
# MAGIC %md
# MAGIC ## Paso 3: Gap Analysis (Empleado vs Rol)
# MAGIC
# MAGIC Comparamos el confidence real de cada empleado contra los requisitos de su rol, clasificando cada skill en una categoría de gap.

# COMMAND ----------

# DBTITLE 1,Step 3 - Gap Analysis (gold_skill_gap)
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD_SKILL_GAP: Analisis de brechas por (empleado, skill, rol)
# MAGIC -- ============================================================
# MAGIC -- Clasificación:
# MAGIC --   gap_severity: critical_gap | moderate_gap | growth_opportunity | strength | superstar
# MAGIC -- 
# MAGIC -- Lógica:
# MAGIC --   - skill requerida + confidence < 40% del mínimo => gap crítico
# MAGIC --   - skill requerida + confidence entre 40-65% del mínimo => gap moderado
# MAGIC --   - skill nice_to_have + no cubierta => oportunidad de crecimiento
# MAGIC --   - skill requerida + confidence >= 75 => fortaleza
# MAGIC --   - confidence > peer_p75 => superstar
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.gold_skill_gap AS
# MAGIC
# MAGIC WITH 
# MAGIC -- Empleados con rol asignado (misma lógica que peer baseline)
# MAGIC employee_roles AS (
# MAGIC   SELECT DISTINCT
# MAGIC     gc.employee_id,
# MAGIC     r.role_id,
# MAGIC     r.role_title,
# MAGIC     r.department
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC   CROSS JOIN (
# MAGIC     SELECT DISTINCT role_id, role_title, department
# MAGIC     FROM skills_demo.skills_empleados.role_skill_requirements_silver
# MAGIC   ) r
# MAGIC   WHERE ABS(HASH(gc.employee_id, r.role_id)) % 7 = 0
# MAGIC ),
# MAGIC
# MAGIC -- Cruzar requisitos con confidence real
# MAGIC gap_raw AS (
# MAGIC   SELECT
# MAGIC     er.employee_id,
# MAGIC     er.role_id,
# MAGIC     er.role_title,
# MAGIC     er.department,
# MAGIC     rsr.skill_canonical_id,
# MAGIC     t.skill_name_en,
# MAGIC     rsr.requirement_type,
# MAGIC     rsr.minimum_level AS required_confidence,
# MAGIC     rsr.weight AS skill_weight,
# MAGIC     COALESCE(gc.confidence_score, 0) AS actual_confidence,
# MAGIC     COALESCE(gc.confidence_tier, 'No Data') AS actual_tier,
# MAGIC     -- Peer context
# MAGIC     pb.peer_avg,
# MAGIC     pb.peer_median,
# MAGIC     pb.peer_p75,
# MAGIC     pb.peer_p25
# MAGIC   FROM employee_roles er
# MAGIC   JOIN skills_demo.skills_empleados.role_skill_requirements_silver rsr
# MAGIC     ON er.role_id = rsr.role_id
# MAGIC   JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC     ON rsr.skill_canonical_id = t.skill_canonical_id
# MAGIC   LEFT JOIN skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC     ON er.employee_id = gc.employee_id AND rsr.skill_canonical_id = gc.skill_canonical_id
# MAGIC   LEFT JOIN skills_demo.skills_empleados.gold_role_peer_baseline pb
# MAGIC     ON er.role_id = pb.role_id AND rsr.skill_canonical_id = pb.skill_canonical_id
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   uuid() AS gap_id,
# MAGIC   employee_id,
# MAGIC   role_id,
# MAGIC   role_title,
# MAGIC   department,
# MAGIC   skill_canonical_id,
# MAGIC   skill_name_en,
# MAGIC   requirement_type,
# MAGIC   required_confidence,
# MAGIC   actual_confidence,
# MAGIC   actual_tier,
# MAGIC   skill_weight,
# MAGIC   
# MAGIC   -- Gap absoluto (negativo = por debajo del requerido)
# MAGIC   ROUND(actual_confidence - required_confidence, 1) AS gap_points,
# MAGIC   
# MAGIC   -- Clasificación de severidad
# MAGIC   CASE
# MAGIC     -- Superstar: supera el p75 de sus peers
# MAGIC     WHEN actual_confidence > COALESCE(peer_p75, 80) AND requirement_type = 'must_have'
# MAGIC       THEN 'superstar'
# MAGIC     -- Fortaleza: cumple con creces el requerimiento
# MAGIC     WHEN actual_confidence >= required_confidence * 1.15 AND requirement_type = 'must_have'
# MAGIC       THEN 'strength'
# MAGIC     -- Gap crítico: must_have con confidence < 40
# MAGIC     WHEN requirement_type = 'must_have' AND actual_confidence < 40
# MAGIC       THEN 'critical_gap'
# MAGIC     -- Gap moderado: must_have con confidence entre 40 y requerido
# MAGIC     WHEN requirement_type = 'must_have' AND actual_confidence < required_confidence
# MAGIC       THEN 'moderate_gap'
# MAGIC     -- Oportunidad de crecimiento: nice_to_have no cubierta
# MAGIC     WHEN requirement_type = 'nice_to_have' AND actual_confidence < required_confidence
# MAGIC       THEN 'growth_opportunity'
# MAGIC     -- Nice to have cubierta
# MAGIC     WHEN requirement_type = 'nice_to_have' AND actual_confidence >= required_confidence
# MAGIC       THEN 'strength'
# MAGIC     ELSE 'on_track'
# MAGIC   END AS gap_severity,
# MAGIC   
# MAGIC   -- Posición vs peers
# MAGIC   CASE
# MAGIC     WHEN actual_confidence > COALESCE(peer_p75, 999) THEN 'Above P75 (Top Quartile)'
# MAGIC     WHEN actual_confidence > COALESCE(peer_median, 999) THEN 'Above Median'
# MAGIC     WHEN actual_confidence > COALESCE(peer_p25, 0) THEN 'Below Median'
# MAGIC     ELSE 'Bottom Quartile'
# MAGIC   END AS peer_position,
# MAGIC   
# MAGIC   peer_avg,
# MAGIC   peer_median,
# MAGIC   peer_p75,
# MAGIC   
# MAGIC   -- Prioridad de desarrollo (weight * gap magnitude)
# MAGIC   ROUND(
# MAGIC     skill_weight * GREATEST(0, required_confidence - actual_confidence) / 10
# MAGIC   , 2) AS priority_score,
# MAGIC   
# MAGIC   -- Acción recomendada
# MAGIC   CASE
# MAGIC     WHEN requirement_type = 'must_have' AND actual_confidence < 40
# MAGIC       THEN 'Plan de desarrollo urgente: formación intensiva + proyecto práctico'
# MAGIC     WHEN requirement_type = 'must_have' AND actual_confidence < required_confidence
# MAGIC       THEN 'Incluir en IDP trimestral: mentoring + certificación recomendada'
# MAGIC     WHEN requirement_type = 'nice_to_have' AND actual_confidence < required_confidence
# MAGIC       THEN 'Oportunidad de crecimiento: cursos online o shadowing'
# MAGIC     WHEN actual_confidence > COALESCE(peer_p75, 80)
# MAGIC       THEN 'Reconocer como referente. Considerar para mentoring de peers'
# MAGIC     ELSE 'Mantener. Buscar proyectos que refuercen esta skill'
# MAGIC   END AS recommended_action,
# MAGIC   
# MAGIC   current_timestamp() AS calculated_at
# MAGIC
# MAGIC FROM gap_raw;
# MAGIC
# MAGIC -- Resumen de gaps por severidad
# MAGIC SELECT gap_severity, COUNT(*) AS total,
# MAGIC        ROUND(AVG(actual_confidence), 1) AS avg_confidence,
# MAGIC        ROUND(AVG(gap_points), 1) AS avg_gap_points
# MAGIC FROM skills_demo.skills_empleados.gold_skill_gap
# MAGIC GROUP BY gap_severity
# MAGIC ORDER BY avg_gap_points ASC;

# COMMAND ----------

# DBTITLE 1,Staleness Header
# MAGIC %md
# MAGIC ## Paso 4: Profile Staleness
# MAGIC
# MAGIC Detectar perfiles desactualizados y generar alertas escalonadas.

# COMMAND ----------

# DBTITLE 1,Step 4 - Profile Staleness (gold_profile_staleness)
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD_PROFILE_STALENESS: Frescura de perfiles
# MAGIC -- ============================================================
# MAGIC -- Analiza la última actividad de cada empleado (endorsements,
# MAGIC -- assessments, evidencia) y clasifica en tiers de frescura.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.gold_profile_staleness AS
# MAGIC
# MAGIC WITH last_activity AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     MAX(activity_date) AS last_activity_date,
# MAGIC     COUNT(DISTINCT source) AS num_active_sources
# MAGIC   FROM (
# MAGIC     -- Self assessments
# MAGIC     SELECT employee_id, assessed_at AS activity_date, 'self_assessment' AS source
# MAGIC     FROM skills_demo.skills_empleados.skill_self_assessments WHERE is_current = TRUE
# MAGIC     UNION ALL
# MAGIC     -- Endorsements recibidos
# MAGIC     SELECT employee_id, endorsed_at, 'endorsement'
# MAGIC     FROM skills_demo.skills_empleados.skill_endorsements WHERE is_active = TRUE
# MAGIC     UNION ALL
# MAGIC     -- Evidencia detectada
# MAGIC     SELECT employee_id, detected_at, 'evidence'
# MAGIC     FROM skills_demo.skills_empleados.skill_evidence
# MAGIC     UNION ALL
# MAGIC     -- Certificaciones
# MAGIC     SELECT employee_id, CAST(issue_date AS TIMESTAMP), 'certification'
# MAGIC     FROM skills_demo.skills_empleados.skill_certifications
# MAGIC   ) all_activity
# MAGIC   GROUP BY employee_id
# MAGIC ),
# MAGIC
# MAGIC profile_metrics AS (
# MAGIC   SELECT
# MAGIC     la.employee_id,
# MAGIC     la.last_activity_date,
# MAGIC     la.num_active_sources,
# MAGIC     DATEDIFF(current_date(), DATE(la.last_activity_date)) AS days_since_last_update,
# MAGIC     -- Skills con datos
# MAGIC     COUNT(DISTINCT gc.skill_canonical_id) AS total_skills_tracked,
# MAGIC     -- Skills con evidencia reciente (< 180 dias)
# MAGIC     SUM(CASE WHEN gc.days_since_last_use <= 180 THEN 1 ELSE 0 END) AS skills_recently_active,
# MAGIC     -- Skills sin endorsement
# MAGIC     SUM(CASE WHEN gc.num_manager_endorsements = 0 AND gc.num_peer_endorsers = 0 THEN 1 ELSE 0 END) AS skills_no_endorsement,
# MAGIC     -- Profile confidence
# MAGIC     ROUND(AVG(gc.confidence_score), 1) AS avg_confidence
# MAGIC   FROM last_activity la
# MAGIC   LEFT JOIN skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC     ON la.employee_id = gc.employee_id
# MAGIC   GROUP BY la.employee_id, la.last_activity_date, la.num_active_sources
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   last_activity_date,
# MAGIC   days_since_last_update,
# MAGIC   num_active_sources,
# MAGIC   total_skills_tracked,
# MAGIC   skills_recently_active,
# MAGIC   skills_no_endorsement,
# MAGIC   avg_confidence,
# MAGIC   
# MAGIC   -- Tier de frescura
# MAGIC   CASE
# MAGIC     WHEN days_since_last_update <= 90 THEN 'Fresh'
# MAGIC     WHEN days_since_last_update <= 180 THEN 'Aging'
# MAGIC     WHEN days_since_last_update <= 365 THEN 'Stale'
# MAGIC     WHEN days_since_last_update <= 730 THEN 'Very Stale'
# MAGIC     ELSE 'Abandoned'
# MAGIC   END AS staleness_tier,
# MAGIC   
# MAGIC   -- Completitud del perfil (0-100)
# MAGIC   ROUND(
# MAGIC     LEAST(100,
# MAGIC       (LEAST(num_active_sources, 4) * 15) +  -- Hasta 60 pts por fuentes diversas
# MAGIC       (LEAST(total_skills_tracked, 10) * 3) + -- Hasta 30 pts por skills
# MAGIC       (CASE WHEN days_since_last_update <= 90 THEN 10 ELSE 0 END) -- 10 pts por frescura
# MAGIC     )
# MAGIC   , 0) AS profile_completeness,
# MAGIC   
# MAGIC   -- Acción recomendada (en castellano)
# MAGIC   CASE
# MAGIC     WHEN days_since_last_update <= 90 THEN 'Sin accion requerida'
# MAGIC     WHEN days_since_last_update <= 180 THEN 'Enviar recordatorio suave: actualizar skills recientes'
# MAGIC     WHEN days_since_last_update <= 365 THEN 'Recordatorio formal: revisar perfil de skills en la proxima 1:1'
# MAGIC     WHEN days_since_last_update <= 730 THEN 'Escalar a HRBP: perfil muy desactualizado, programar sesion'
# MAGIC     ELSE 'Intervencion directa: posible cambio de rol no registrado'
# MAGIC   END AS recommended_action,
# MAGIC   
# MAGIC   -- Nudge type para la App
# MAGIC   CASE
# MAGIC     WHEN days_since_last_update <= 90 THEN 'none'
# MAGIC     WHEN days_since_last_update <= 180 THEN 'soft_nudge'
# MAGIC     WHEN days_since_last_update <= 365 THEN 'email_reminder'
# MAGIC     WHEN days_since_last_update <= 730 THEN 'hrbp_alert'
# MAGIC     ELSE 'escalation'
# MAGIC   END AS nudge_type,
# MAGIC   
# MAGIC   -- Prioridad (combinación de staleness + importancia)
# MAGIC   ROUND(
# MAGIC     (days_since_last_update / 365.0) * (1 + (skills_no_endorsement * 0.1))
# MAGIC   , 2) AS urgency_score,
# MAGIC   
# MAGIC   current_timestamp() AS calculated_at
# MAGIC
# MAGIC FROM profile_metrics;
# MAGIC
# MAGIC -- Resumen
# MAGIC SELECT staleness_tier, 
# MAGIC   COUNT(*) AS employees,
# MAGIC   ROUND(AVG(days_since_last_update), 0) AS avg_days_stale,
# MAGIC   ROUND(AVG(profile_completeness), 0) AS avg_completeness,
# MAGIC   ROUND(AVG(avg_confidence), 1) AS avg_confidence
# MAGIC FROM skills_demo.skills_empleados.gold_profile_staleness
# MAGIC GROUP BY staleness_tier
# MAGIC ORDER BY avg_days_stale;

# COMMAND ----------

# DBTITLE 1,Narrative Header
# MAGIC %md
# MAGIC ## Paso 5: Resumen Narrativo con IA
# MAGIC
# MAGIC Generar un resumen en **castellano** por empleado usando `ai_query` con un prompt estructurado. El resumen es consumido por HRBPs en la App y en Genie.

# COMMAND ----------

# DBTITLE 1,Step 5 - AI Narrative Summary (gold_employee_narrative)
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD_EMPLOYEE_NARRATIVE: Resumen IA en castellano
# MAGIC -- ============================================================
# MAGIC -- Usa ai_query para generar una narrativa estructurada por empleado.
# MAGIC -- Template: Fortalezas | Gaps | Posición vs Peers | Recomendaciones
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.gold_employee_narrative AS
# MAGIC
# MAGIC WITH employee_context AS (
# MAGIC   SELECT
# MAGIC     gs.employee_id,
# MAGIC     
# MAGIC     -- Top 3 fortalezas (mayor confidence)
# MAGIC     CONCAT_WS(', ', SLICE(
# MAGIC       TRANSFORM(
# MAGIC         FILTER(
# MAGIC           COLLECT_LIST(NAMED_STRUCT('skill', gs.skill_name_en, 'score', gs.confidence_score, 'tier', gs.confidence_tier)),
# MAGIC           x -> x.tier IN ('Expert Verified', 'Confident')
# MAGIC         ),
# MAGIC         x -> CONCAT(x.skill, ' (', CAST(x.score AS INT), ')')
# MAGIC       ), 1, 5)
# MAGIC     ) AS top_strengths,
# MAGIC     
# MAGIC     -- Gaps críticos
# MAGIC     CONCAT_WS(', ', SLICE(
# MAGIC       TRANSFORM(
# MAGIC         FILTER(
# MAGIC           COLLECT_LIST(NAMED_STRUCT('skill', gs.skill_name_en, 'score', gs.confidence_score, 'tier', gs.confidence_tier)),
# MAGIC           x -> x.tier IN ('Unverified', 'Declared')
# MAGIC         ),
# MAGIC         x -> CONCAT(x.skill, ' (', CAST(x.score AS INT), ')')
# MAGIC       ), 1, 3)
# MAGIC     ) AS weak_areas,
# MAGIC     
# MAGIC     COUNT(*) AS total_skills,
# MAGIC     ROUND(AVG(gs.confidence_score), 0) AS avg_confidence,
# MAGIC     SUM(CASE WHEN gs.confidence_tier IN ('Expert Verified', 'Confident') THEN 1 ELSE 0 END) AS strong_skills,
# MAGIC     SUM(CASE WHEN gs.confidence_tier IN ('Unverified', 'Declared') THEN 1 ELSE 0 END) AS weak_skills,
# MAGIC     ps.staleness_tier,
# MAGIC     ps.days_since_last_update,
# MAGIC     ps.profile_completeness
# MAGIC     
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence gs
# MAGIC   LEFT JOIN skills_demo.skills_empleados.gold_profile_staleness ps
# MAGIC     ON gs.employee_id = ps.employee_id
# MAGIC   GROUP BY gs.employee_id, ps.staleness_tier, ps.days_since_last_update, ps.profile_completeness
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   
# MAGIC   -- Resumen narrativo generado con IA
# MAGIC   ai_query(
# MAGIC     'databricks-meta-llama-3-3-70b-instruct',
# MAGIC     CONCAT(
# MAGIC       'Genera un resumen ejecutivo en CASTELLANO (4-5 frases) para un HRBP sobre este empleado. ',
# MAGIC       'Usa tono profesional y constructivo. Estructura: 1) Fortalezas principales, ',
# MAGIC       '2) Areas de mejora, 3) Estado del perfil, 4) Recomendacion clave. ',
# MAGIC       'NO uses bullet points, solo prosa. ',
# MAGIC       'Datos del empleado: ',
# MAGIC       'Skills fuertes: ', COALESCE(top_strengths, 'Ninguna verificada'), '. ',
# MAGIC       'Areas debiles: ', COALESCE(weak_areas, 'Sin gaps detectados'), '. ',
# MAGIC       'Total skills: ', CAST(total_skills AS STRING), '. ',
# MAGIC       'Confianza promedio: ', CAST(avg_confidence AS STRING), '/100. ',
# MAGIC       'Skills verificadas: ', CAST(strong_skills AS STRING), '/', CAST(total_skills AS STRING), '. ',
# MAGIC       'Frescura del perfil: ', staleness_tier, ' (', CAST(days_since_last_update AS STRING), ' dias sin actualizar). ',
# MAGIC       'Completitud: ', CAST(profile_completeness AS STRING), '%'
# MAGIC     )
# MAGIC   ) AS narrative_summary_es,
# MAGIC   
# MAGIC   -- Metadata para filtros
# MAGIC   total_skills,
# MAGIC   avg_confidence,
# MAGIC   strong_skills,
# MAGIC   weak_skills,
# MAGIC   top_strengths,
# MAGIC   weak_areas,
# MAGIC   staleness_tier,
# MAGIC   days_since_last_update,
# MAGIC   profile_completeness,
# MAGIC   
# MAGIC   -- Indicador de riesgo
# MAGIC   CASE
# MAGIC     WHEN weak_skills > strong_skills AND days_since_last_update > 180 THEN 'high'
# MAGIC     WHEN weak_skills > strong_skills OR days_since_last_update > 365 THEN 'medium'
# MAGIC     ELSE 'low'
# MAGIC   END AS attention_level,
# MAGIC   
# MAGIC   current_timestamp() AS generated_at
# MAGIC
# MAGIC FROM employee_context;
# MAGIC
# MAGIC -- Preview
# MAGIC SELECT employee_id, avg_confidence, staleness_tier, attention_level,
# MAGIC        LEFT(narrative_summary_es, 200) AS narrative_preview
# MAGIC FROM skills_demo.skills_empleados.gold_employee_narrative
# MAGIC ORDER BY avg_confidence DESC
# MAGIC LIMIT 5;

# COMMAND ----------

# DBTITLE 1,Step 5B - Template Narrative (No LLM Fallback)
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- ALTERNATIVA SIN AI_QUERY: Template SQL puro
# MAGIC -- ============================================================
# MAGIC -- Para entornos sin acceso a Foundation Models,
# MAGIC -- usamos un template basado en reglas.
# MAGIC
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_employee_narrative_template AS
# MAGIC
# MAGIC WITH ctx AS (
# MAGIC   SELECT
# MAGIC     gs.employee_id,
# MAGIC     COUNT(*) AS total_skills,
# MAGIC     ROUND(AVG(gs.confidence_score), 0) AS avg_confidence,
# MAGIC     SUM(CASE WHEN gs.confidence_tier = 'Expert Verified' THEN 1 ELSE 0 END) AS expert_count,
# MAGIC     SUM(CASE WHEN gs.confidence_tier = 'Confident' THEN 1 ELSE 0 END) AS confident_count,
# MAGIC     SUM(CASE WHEN gs.confidence_tier IN ('Unverified', 'Declared') THEN 1 ELSE 0 END) AS weak_count,
# MAGIC     ps.staleness_tier,
# MAGIC     ps.days_since_last_update,
# MAGIC     ps.profile_completeness
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence gs
# MAGIC   LEFT JOIN skills_demo.skills_empleados.gold_profile_staleness ps
# MAGIC     ON gs.employee_id = ps.employee_id
# MAGIC   GROUP BY gs.employee_id, ps.staleness_tier, ps.days_since_last_update, ps.profile_completeness
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   CONCAT(
# MAGIC     -- Frase 1: Fortalezas
# MAGIC     CASE
# MAGIC       WHEN expert_count >= 3 THEN CONCAT('Este profesional destaca con ', expert_count, ' skills en nivel Expert Verified, demostrando un perfil altamente cualificado. ')
# MAGIC       WHEN expert_count + confident_count >= 3 THEN CONCAT('Perfil sólido con ', expert_count + confident_count, ' skills verificadas por multiples fuentes. ')
# MAGIC       ELSE 'Perfil en construcción con pocas skills verificadas aún. '
# MAGIC     END,
# MAGIC     -- Frase 2: Gaps
# MAGIC     CASE
# MAGIC       WHEN weak_count = 0 THEN 'No se detectan brechas significativas en las skills evaluadas. '
# MAGIC       WHEN weak_count <= 2 THEN CONCAT('Se identifican ', weak_count, ' area(s) con evidencia insuficiente que requieren validacion. ')
# MAGIC       ELSE CONCAT('Atencion: ', weak_count, ' skills carecen de evidencia solida; se recomienda plan de desarrollo. ')
# MAGIC     END,
# MAGIC     -- Frase 3: Estado
# MAGIC     CASE staleness_tier
# MAGIC       WHEN 'Fresh' THEN 'El perfil esta actualizado y refleja el estado actual del empleado. '
# MAGIC       WHEN 'Aging' THEN CONCAT('El perfil lleva ', days_since_last_update, ' dias sin actualizarse; conviene una revision proxima. ')
# MAGIC       WHEN 'Stale' THEN CONCAT('Perfil desactualizado (', days_since_last_update, ' dias). Se requiere revision en la proxima 1:1. ')
# MAGIC       ELSE CONCAT('ALERTA: perfil sin actividad en ', days_since_last_update, ' dias. Requiere intervencion del HRBP. ')
# MAGIC     END,
# MAGIC     -- Frase 4: Recomendacion
# MAGIC     CASE
# MAGIC       WHEN weak_count > expert_count + confident_count THEN 'Recomendacion: priorizar endorsements de manager para las skills principales del rol.'
# MAGIC       WHEN staleness_tier IN ('Stale', 'Very Stale', 'Abandoned') THEN 'Recomendacion: programar sesion de actualizacion de perfil con el empleado.'
# MAGIC       WHEN avg_confidence >= 70 THEN 'Recomendacion: considerar para roles de mayor responsabilidad o como mentor interno.'
# MAGIC       ELSE 'Recomendacion: incluir desarrollo de skills en el proximo IDP trimestral.'
# MAGIC     END
# MAGIC   ) AS narrative_template_es,
# MAGIC   
# MAGIC   avg_confidence,
# MAGIC   total_skills,
# MAGIC   expert_count,
# MAGIC   weak_count,
# MAGIC   staleness_tier,
# MAGIC   profile_completeness
# MAGIC
# MAGIC FROM ctx;
# MAGIC
# MAGIC -- Preview
# MAGIC SELECT employee_id, avg_confidence, staleness_tier,
# MAGIC        narrative_template_es
# MAGIC FROM skills_demo.skills_empleados.v_employee_narrative_template
# MAGIC LIMIT 3;

# COMMAND ----------

# DBTITLE 1,Gold Profile Header
# MAGIC %md
# MAGIC ## Paso 6: Consolidación Gold Employee Profile
# MAGIC
# MAGIC Perfil 360º que une todas las señales en una fila por empleado para el dashboard.

# COMMAND ----------

# DBTITLE 1,Step 6 - Gold Employee Profile 360
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD_EMPLOYEE_PROFILE: Perfil 360 consolidado
# MAGIC -- ============================================================
# MAGIC -- Una fila por empleado con todos los indicadores clave
# MAGIC -- para consumo directo en Dashboard y Genie.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.gold_employee_profile AS
# MAGIC
# MAGIC WITH skill_summary AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     COUNT(*) AS total_skills,
# MAGIC     ROUND(AVG(confidence_score), 1) AS avg_skill_confidence,
# MAGIC     -- Top skills (top 5 by confidence)
# MAGIC     CONCAT_WS(' | ', SLICE(
# MAGIC       TRANSFORM(
# MAGIC         ARRAY_SORT(
# MAGIC           COLLECT_LIST(NAMED_STRUCT('s', skill_name_en, 'c', CAST(ROUND(confidence_score, 0) AS INT))),
# MAGIC           (l, r) -> CASE WHEN l.c > r.c THEN -1 WHEN l.c < r.c THEN 1 ELSE 0 END
# MAGIC         ),
# MAGIC         x -> CONCAT(x.s, ':', x.c)
# MAGIC       ), 1, 5)
# MAGIC     ) AS top_skills,
# MAGIC     -- Distribución de tiers
# MAGIC     SUM(CASE WHEN confidence_tier = 'Expert Verified' THEN 1 ELSE 0 END) AS expert_verified_count,
# MAGIC     SUM(CASE WHEN confidence_tier = 'Confident' THEN 1 ELSE 0 END) AS confident_count,
# MAGIC     SUM(CASE WHEN confidence_tier = 'Developing' THEN 1 ELSE 0 END) AS developing_count,
# MAGIC     SUM(CASE WHEN confidence_tier = 'Declared' THEN 1 ELSE 0 END) AS declared_count,
# MAGIC     SUM(CASE WHEN confidence_tier = 'Unverified' THEN 1 ELSE 0 END) AS unverified_count,
# MAGIC     -- Categorías representadas
# MAGIC     CONCAT_WS(', ', COLLECT_SET(category_l1)) AS skill_categories,
# MAGIC     -- Certificaciones activas
# MAGIC     MAX(active_certification) AS latest_certification
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC   GROUP BY employee_id
# MAGIC ),
# MAGIC
# MAGIC gap_summary AS (
# MAGIC   SELECT
# MAGIC     employee_id,
# MAGIC     role_title,
# MAGIC     SUM(CASE WHEN gap_severity = 'critical_gap' THEN 1 ELSE 0 END) AS critical_gaps,
# MAGIC     SUM(CASE WHEN gap_severity = 'moderate_gap' THEN 1 ELSE 0 END) AS moderate_gaps,
# MAGIC     SUM(CASE WHEN gap_severity = 'growth_opportunity' THEN 1 ELSE 0 END) AS growth_opportunities,
# MAGIC     SUM(CASE WHEN gap_severity IN ('strength', 'superstar') THEN 1 ELSE 0 END) AS strengths,
# MAGIC     ROUND(AVG(priority_score), 2) AS avg_gap_priority
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_gap
# MAGIC   GROUP BY employee_id, role_title
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   ss.employee_id,
# MAGIC   
# MAGIC   -- Skill metrics
# MAGIC   ss.total_skills,
# MAGIC   ss.avg_skill_confidence,
# MAGIC   ss.top_skills,
# MAGIC   ss.skill_categories,
# MAGIC   ss.expert_verified_count,
# MAGIC   ss.confident_count,
# MAGIC   ss.developing_count,
# MAGIC   ss.declared_count,
# MAGIC   ss.unverified_count,
# MAGIC   ss.latest_certification,
# MAGIC   
# MAGIC   -- Gap metrics
# MAGIC   gs.role_title AS assigned_role,
# MAGIC   COALESCE(gs.critical_gaps, 0) AS critical_gaps,
# MAGIC   COALESCE(gs.moderate_gaps, 0) AS moderate_gaps,
# MAGIC   COALESCE(gs.growth_opportunities, 0) AS growth_opportunities,
# MAGIC   COALESCE(gs.strengths, 0) AS role_strengths,
# MAGIC   COALESCE(gs.avg_gap_priority, 0) AS avg_gap_priority,
# MAGIC   
# MAGIC   -- Staleness
# MAGIC   ps.staleness_tier,
# MAGIC   ps.days_since_last_update,
# MAGIC   ps.profile_completeness,
# MAGIC   ps.nudge_type,
# MAGIC   
# MAGIC   -- Narrative
# MAGIC   nar.narrative_template_es AS ai_summary,
# MAGIC   
# MAGIC   -- Profile Confidence Score (agregado)
# MAGIC   ROUND(
# MAGIC     ss.avg_skill_confidence
# MAGIC     * (CASE WHEN ps.staleness_tier = 'Fresh' THEN 1.0
# MAGIC             WHEN ps.staleness_tier = 'Aging' THEN 0.95
# MAGIC             WHEN ps.staleness_tier = 'Stale' THEN 0.85
# MAGIC             WHEN ps.staleness_tier = 'Very Stale' THEN 0.70
# MAGIC             ELSE 0.50 END)
# MAGIC     * (1 - COALESCE(gs.critical_gaps, 0) * 0.05)  -- Penalización por gaps críticos
# MAGIC   , 1) AS profile_confidence_score,
# MAGIC   
# MAGIC   -- Flight risk indicator
# MAGIC   CASE
# MAGIC     WHEN COALESCE(gs.critical_gaps, 0) >= 3 AND ps.days_since_last_update > 180 THEN 'high'
# MAGIC     WHEN COALESCE(gs.critical_gaps, 0) >= 2 OR ps.staleness_tier IN ('Stale', 'Very Stale') THEN 'medium'
# MAGIC     ELSE 'low'
# MAGIC   END AS flight_risk_indicator,
# MAGIC   
# MAGIC   -- Readiness for promotion
# MAGIC   CASE
# MAGIC     WHEN ss.expert_verified_count >= 3 AND COALESCE(gs.critical_gaps, 0) = 0 AND ps.staleness_tier = 'Fresh'
# MAGIC       THEN 'Ready Now'
# MAGIC     WHEN ss.expert_verified_count + ss.confident_count >= 4 AND COALESCE(gs.critical_gaps, 0) <= 1
# MAGIC       THEN 'Ready in 6-12 months'
# MAGIC     WHEN ss.avg_skill_confidence >= 50 AND COALESCE(gs.critical_gaps, 0) <= 2
# MAGIC       THEN 'Developing (12-24 months)'
# MAGIC     ELSE 'Not Ready'
# MAGIC   END AS promotion_readiness,
# MAGIC   
# MAGIC   current_timestamp() AS updated_at
# MAGIC
# MAGIC FROM skill_summary ss
# MAGIC LEFT JOIN gap_summary gs ON ss.employee_id = gs.employee_id
# MAGIC LEFT JOIN skills_demo.skills_empleados.gold_profile_staleness ps ON ss.employee_id = ps.employee_id
# MAGIC LEFT JOIN skills_demo.skills_empleados.v_employee_narrative_template nar ON ss.employee_id = nar.employee_id;
# MAGIC
# MAGIC -- Resumen
# MAGIC SELECT promotion_readiness, flight_risk_indicator, COUNT(*) AS employees,
# MAGIC        ROUND(AVG(profile_confidence_score), 1) AS avg_profile_score
# MAGIC FROM skills_demo.skills_empleados.gold_employee_profile
# MAGIC GROUP BY promotion_readiness, flight_risk_indicator
# MAGIC ORDER BY avg_profile_score DESC;

# COMMAND ----------

# DBTITLE 1,Step 6 - Example: Data Engineer Gaps
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- EJEMPLO: Gap analysis completo para un rol (Data Engineer)
# MAGIC -- ============================================================
# MAGIC -- Vista de como un HRBP vería los gaps de todos sus reportes.
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   skill_name_en,
# MAGIC   gap_severity,
# MAGIC   actual_confidence,
# MAGIC   required_confidence,
# MAGIC   gap_points,
# MAGIC   peer_position,
# MAGIC   recommended_action
# MAGIC FROM skills_demo.skills_empleados.gold_skill_gap
# MAGIC WHERE role_title = 'Data Engineer'
# MAGIC   AND gap_severity IN ('critical_gap', 'moderate_gap')
# MAGIC ORDER BY priority_score DESC
# MAGIC LIMIT 15;

# COMMAND ----------

# DBTITLE 1,Step 6 - Example: Promotion Readiness
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- EJEMPLO: Top empleados "listos para promoción"
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   assigned_role,
# MAGIC   profile_confidence_score,
# MAGIC   promotion_readiness,
# MAGIC   top_skills,
# MAGIC   critical_gaps,
# MAGIC   staleness_tier,
# MAGIC   flight_risk_indicator
# MAGIC FROM skills_demo.skills_empleados.gold_employee_profile
# MAGIC WHERE promotion_readiness IN ('Ready Now', 'Ready in 6-12 months')
# MAGIC ORDER BY profile_confidence_score DESC
# MAGIC LIMIT 10;

# COMMAND ----------

# DBTITLE 1,People Questions & Recommendations
# MAGIC %md
# MAGIC ## Paso 7: Preguntas para Equipos de People & Recomendaciones
# MAGIC
# MAGIC ### Preguntas que Genie debe responder (People/HRBPs)
# MAGIC
# MAGIC **Diagnóstico individual:**
# MAGIC 1. "¿Cuál es el resumen del perfil de [empleado_id]?"
# MAGIC 2. "¿Qué gaps críticos tiene [empleado_id] para su rol actual?"
# MAGIC 3. "¿Cómo se compara [empleado_id] con sus peers en Machine Learning?"
# MAGIC 4. "¿Qué certificaciones le faltan a [empleado_id] para cerrar sus gaps?"
# MAGIC 5. "¿Cuándo fue la última vez que se actualizó el perfil de [empleado_id]?"
# MAGIC
# MAGIC **Análisis de equipo:**
# MAGIC 6. "Dame todos los empleados con gaps críticos en mi departamento"
# MAGIC 7. "¿Qué skills tienen mayor gap promedio en el equipo de Cloud?"
# MAGIC 8. "¿Cuántos perfiles están desactualizados (>180 días)?"
# MAGIC 9. "Lista los empleados 'Ready Now' para promoción en Data & AI"
# MAGIC 10. "¿Qué porcentaje del equipo tiene flight_risk = high?"
# MAGIC
# MAGIC **Talento y desarrollo:**
# MAGIC 11. "¿Quiénes son los top referentes (superstar) en Kubernetes?"
# MAGIC 12. "¿Qué oportunidades de crecimiento son las más frecuentes en el equipo?"
# MAGIC 13. "Dame un plan de desarrollo para los 5 empleados con peor gap_priority"
# MAGIC 14. "¿Cuántos empleados necesitan nudge de actualización esta semana?"
# MAGIC
# MAGIC **Benchmarking:**
# MAGIC 15. "¿Cuál es el peer_p75 de Python para ML Engineers?"
# MAGIC 16. "Compara la confianza promedio entre Data Engineers y Cloud Engineers"
# MAGIC 17. "¿Qué skills están mejor cubiertas vs peor cubiertas en toda la org?"
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Instrucciones para Genie Space
# MAGIC
# MAGIC ```
# MAGIC Tablas principales:
# MAGIC - skills_demo.skills_empleados.gold_employee_profile    -- Perfil 360 por empleado
# MAGIC - skills_demo.skills_empleados.gold_skill_gap           -- Gap analysis detallado
# MAGIC - skills_demo.skills_empleados.gold_role_peer_baseline  -- Benchmark por rol
# MAGIC - skills_demo.skills_empleados.gold_profile_staleness   -- Frescura de perfiles
# MAGIC - skills_demo.skills_empleados.gold_employee_narrative  -- Resumen IA
# MAGIC
# MAGIC Glosario:
# MAGIC - gap_severity: critical_gap > moderate_gap > growth_opportunity > on_track > strength > superstar
# MAGIC - peer_position: Bottom Quartile < Below Median < Above Median < Above P75
# MAGIC - staleness_tier: Fresh < Aging < Stale < Very Stale < Abandoned
# MAGIC - promotion_readiness: Ready Now | Ready in 6-12 months | Developing | Not Ready
# MAGIC - flight_risk_indicator: low | medium | high
# MAGIC - profile_confidence_score: 0-100, mayor es mejor
# MAGIC - gap_points: negativo = por debajo del requerido, positivo = supera
# MAGIC - priority_score: mayor = más urgente de desarrollar
# MAGIC - nudge_type: none | soft_nudge | email_reminder | hrbp_alert | escalation
# MAGIC
# MAGIC Reglas:
# MAGIC - Para filtrar por departamento, usar la columna 'department' en gold_skill_gap
# MAGIC - Para filtrar por rol, usar 'role_title' o 'assigned_role'
# MAGIC - El narrative_summary está en castellano
# MAGIC - profile_completeness va de 0 a 100
# MAGIC ```
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Recomendaciones de Dashboard (AI/BI Lakeview)
# MAGIC
# MAGIC **Panel 1 - KPIs del equipo:**
# MAGIC - % perfiles Fresh vs Stale
# MAGIC - Avg Profile Confidence Score
# MAGIC - # Gaps críticos totales
# MAGIC - # Empleados Ready Now
# MAGIC
# MAGIC **Panel 2 - Heatmap de Gaps:**
# MAGIC - Eje X: skill_name_en
# MAGIC - Eje Y: employee_id (o agrupar por department)
# MAGIC - Color: gap_severity (rojo crítico, amarillo moderado, verde strength)
# MAGIC
# MAGIC **Panel 3 - Scatter: Confidence vs Peer Baseline:**
# MAGIC - X: peer_median (benchmark)
# MAGIC - Y: actual_confidence (empleado)
# MAGIC - Línea diagonal = paridad
# MAGIC - Puntos por encima = supera peers
# MAGIC - Color por gap_severity
# MAGIC
# MAGIC **Panel 4 - Funnel de Promoción:**
# MAGIC - Barras: Ready Now | 6-12m | Developing | Not Ready
# MAGIC - Con drill-down a empleados individuales
# MAGIC
# MAGIC **Panel 5 - Timeline de Staleness:**
# MAGIC - Línea temporal mostrando cuándo se actualizó cada perfil
# MAGIC - Alertas para > 180 días
# MAGIC
# MAGIC **Panel 6 - Narrativa:**
# MAGIC - Card individual con ai_summary al seleccionar un empleado
# MAGIC - Incluir indicadores: 🟢 Fresh | 🟡 Aging | 🔴 Stale