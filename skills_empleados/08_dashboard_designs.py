# Databricks notebook source
# DBTITLE 1,Dashboard Overview & Demo Order
# MAGIC %md
# MAGIC # 📊 Diseño de Dashboards - Skills Intelligence Demo
# MAGIC
# MAGIC ## Orden de Lectura en la Demo (Storytelling)
# MAGIC
# MAGIC | # | Dashboard | Audiencia | Mensaje clave | Duración |
# MAGIC |---|-----------|-----------|---------------|----------|
# MAGIC | 1 | **Adopción y Cobertura** | Sponsor / Director RRHH | "La plataforma está viva y creciendo" | 2 min |
# MAGIC | 2 | **Taxonomía y Normalización** | Data Governance / CoE | "El catálogo es inteligente y autogestivo" | 2 min |
# MAGIC | 3 | **Confianza y Validación** | HRBPs / People Analytics | "Sabemos cuánto confiar en cada dato" | 3 min |
# MAGIC | 4 | **Gaps de Skills** | HRBPs / L&D | "Sabemos exactamente qué desarrollar" | 3 min |
# MAGIC | 5 | **Movilidad Interna / Recruiting** | Talent Acquisition | "Matching automático con explicación" | 3 min |
# MAGIC | 6 | **Perfiles Desactualizados** | People Ops / Managers | "Ningún perfil se queda atrás" | 2 min |
# MAGIC
# MAGIC **Total demo dashboards: ~15 min**
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## Convenciones
# MAGIC - Cada visual tiene un **SQL listo para copiar** en AI/BI Dashboard (Lakeview)
# MAGIC - Los filtros globales sugeridos: `department`, `role_title`, `employee_id`
# MAGIC - Paleta recomendada: verde (bueno), amarillo (atención), rojo (acción)
# MAGIC - Todos los títulos en **castellano** para la demo

# COMMAND ----------

# DBTITLE 1,Set Context
# MAGIC %sql
# MAGIC USE CATALOG skills_demo;
# MAGIC USE SCHEMA skills_empleados;

# COMMAND ----------

# DBTITLE 1,D1 - Adoption Header
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## Dashboard 1: Adopción y Cobertura
# MAGIC
# MAGIC **Audiencia**: Sponsor ejecutivo, Director de People  
# MAGIC **Mensaje**: *"La plataforma Skills Intelligence está activa: X empleados perfilados, Y skills mapeadas, Z% de la org cubierta"*  
# MAGIC **Filtros globales**: `department`

# COMMAND ----------

# DBTITLE 1,D1-V1: KPIs de Plataforma
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D1-V1: KPI Cards (fila superior)
# MAGIC -- Titulo: "Estado de la Plataforma"
# MAGIC -- Tipo: Counter / KPI cards (4 tarjetas)
# MAGIC -- Objetivo: Vista rapida de volumetria y salud
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   (SELECT COUNT(DISTINCT employee_id) FROM skills_demo.skills_empleados.gold_skill_confidence) AS empleados_perfilados,
# MAGIC   (SELECT COUNT(*) FROM skills_demo.skills_empleados.skill_taxonomy_silver) AS skills_en_catalogo,
# MAGIC   (SELECT COUNT(*) FROM skills_demo.skills_empleados.gold_skill_confidence) AS asignaciones_skill_empleado,
# MAGIC   (SELECT ROUND(AVG(total_skills), 1) FROM skills_demo.skills_empleados.gold_employee_profile) AS skills_promedio_por_persona;

# COMMAND ----------

# DBTITLE 1,D1-V2: Cobertura por Departamento
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D1-V2: Cobertura por Departamento
# MAGIC -- Titulo: "Cobertura de Perfiles por Departamento"
# MAGIC -- Tipo: Bar chart horizontal
# MAGIC -- Objetivo: Que departamentos estan mas/menos cubiertos
# MAGIC -- Metrica: % de empleados con al menos 5 skills verificadas
# MAGIC -- Dimension: department
# MAGIC -- Grano: 1 barra por departamento
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   g.department AS departamento,
# MAGIC   COUNT(DISTINCT g.employee_id) AS empleados_con_gaps,
# MAGIC   COUNT(DISTINCT CASE WHEN gc.confidence_tier IN ('Expert Verified', 'Confident') THEN gc.employee_id END) AS empleados_verificados,
# MAGIC   ROUND(
# MAGIC     COUNT(DISTINCT CASE WHEN gc.confidence_tier IN ('Expert Verified', 'Confident') THEN gc.employee_id END) * 100.0 
# MAGIC     / NULLIF(COUNT(DISTINCT g.employee_id), 0)
# MAGIC   , 1) AS pct_cobertura_verificada
# MAGIC FROM skills_demo.skills_empleados.gold_skill_gap g
# MAGIC LEFT JOIN skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC   ON g.employee_id = gc.employee_id
# MAGIC GROUP BY g.department
# MAGIC ORDER BY pct_cobertura_verificada DESC;

# COMMAND ----------

# DBTITLE 1,D1-V3: Histograma Skills por Persona
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D1-V3: Distribucion de Skills por Empleado
# MAGIC -- Titulo: "Distribucion: Skills Verificadas por Persona"
# MAGIC -- Tipo: Histogram
# MAGIC -- Objetivo: Ver la forma de la distribucion (hay gente con 0?)
# MAGIC -- Metrica: COUNT de skills con confidence >= 50
# MAGIC -- Grano: 1 punto por empleado
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   SUM(CASE WHEN confidence_tier IN ('Expert Verified', 'Confident', 'Developing') THEN 1 ELSE 0 END) AS skills_verificadas
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC GROUP BY employee_id
# MAGIC ORDER BY skills_verificadas;

# COMMAND ----------

# DBTITLE 1,D1-V4: Fuentes de Evidencia
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D1-V4: Fuentes de Evidencia Activas
# MAGIC -- Titulo: "Fuentes de Evidencia Activas"
# MAGIC -- Tipo: Donut / Pie chart
# MAGIC -- Objetivo: Mostrar diversidad de inputs al sistema
# MAGIC -- Metrica: COUNT por tipo de fuente
# MAGIC -- Dimension: evidence_source
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   evidence_source AS fuente,
# MAGIC   COUNT(*) AS registros,
# MAGIC   ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct
# MAGIC FROM skills_demo.skills_empleados.skill_evidence
# MAGIC GROUP BY evidence_source
# MAGIC ORDER BY registros DESC;

# COMMAND ----------

# DBTITLE 1,D1-V5: Evolucion Temporal
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D1-V5: Evolucion Temporal de Perfilamiento
# MAGIC -- Titulo: "Ritmo de Perfilamiento (ultimos 12 meses)"
# MAGIC -- Tipo: Line chart / Area chart
# MAGIC -- Objetivo: Mostrar crecimiento de adopcion
# MAGIC -- Metrica: Nuevas asignaciones skill-empleado por mes
# MAGIC -- Dimension: mes
# MAGIC -- Grano: mensual
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   DATE_TRUNC('month', detected_at) AS mes,
# MAGIC   COUNT(*) AS nuevas_evidencias,
# MAGIC   COUNT(DISTINCT employee_id) AS empleados_activos
# MAGIC FROM skills_demo.skills_empleados.skill_evidence
# MAGIC WHERE detected_at >= DATEADD(MONTH, -12, current_timestamp())
# MAGIC GROUP BY DATE_TRUNC('month', detected_at)
# MAGIC ORDER BY mes;

# COMMAND ----------

# DBTITLE 1,D2 - Taxonomy Header
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## Dashboard 2: Taxonomía y Normalización
# MAGIC
# MAGIC **Audiencia**: Data Governance, CoE de Skills  
# MAGIC **Mensaje**: *"El catálogo se autogestiona: 92% normalización automática, trazabilidad total, sinónimos inteligentes"*  
# MAGIC **Filtros globales**: `category_l1`, `normalization_method`

# COMMAND ----------

# DBTITLE 1,D2-V1: Normalizacion por Metodo
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D2-V1: Tasa de Normalizacion por Metodo
# MAGIC -- Titulo: "Tasa de Normalizacion Automatica"
# MAGIC -- Tipo: Stacked bar chart (o donut)
# MAGIC -- Objetivo: Mostrar que la cascada funciona sin intervencion
# MAGIC -- Metrica: COUNT por metodo
# MAGIC -- Dimension: normalization_method
# MAGIC -- Grano: 1 segmento por metodo
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   normalization_method AS metodo,
# MAGIC   COUNT(*) AS skills_normalizadas,
# MAGIC   ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct_total,
# MAGIC   ROUND(AVG(similarity_score), 2) AS confianza_promedio
# MAGIC FROM skills_demo.skills_empleados.gold_skill_normalization
# MAGIC GROUP BY normalization_method
# MAGIC ORDER BY skills_normalizadas DESC;

# COMMAND ----------

# DBTITLE 1,D2-V2: Treemap Taxonomia
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D2-V2: Arbol de Taxonomia
# MAGIC -- Titulo: "Catalogo de Skills por Categoria"
# MAGIC -- Tipo: Treemap
# MAGIC -- Objetivo: Visualizar la jerarquia L1 > L2 > L3
# MAGIC -- Metrica: COUNT de skills por nodo
# MAGIC -- Dimension: category_l1 / l2 / l3
# MAGIC -- Grano: 1 celda por L3
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   category_l1,
# MAGIC   category_l2,
# MAGIC   category_l3,
# MAGIC   COUNT(*) AS num_skills,
# MAGIC   SUM(frequency_in_org) AS uso_total_org,
# MAGIC   SUM(CASE WHEN is_emerging THEN 1 ELSE 0 END) AS emergentes
# MAGIC FROM skills_demo.skills_empleados.skill_taxonomy_silver
# MAGIC GROUP BY category_l1, category_l2, category_l3
# MAGIC ORDER BY category_l1, category_l2, num_skills DESC;

# COMMAND ----------

# DBTITLE 1,D2-V3: Skills Pendientes
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D2-V3: Skills Pendientes de Revision
# MAGIC -- Titulo: "Skills Pendientes de Aprobacion"
# MAGIC -- Tipo: Table con acciones
# MAGIC -- Objetivo: Mostrar el backlog de gobernanza (actionable)
# MAGIC -- Metrica: COUNT + texto original
# MAGIC -- Dimension: original_text, occurrence_count
# MAGIC -- Grano: 1 fila por skill nueva propuesta
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   original_text AS skill_detectada,
# MAGIC   original_language AS idioma,
# MAGIC   COUNT(*) AS apariciones,
# MAGIC   COUNT(DISTINCT source_cv_id) AS cvs_distintos,
# MAGIC   MIN(normalized_at) AS primera_vez,
# MAGIC   MAX(normalized_at) AS ultima_vez
# MAGIC FROM skills_demo.skills_empleados.gold_skill_normalization
# MAGIC WHERE is_new_skill = TRUE
# MAGIC GROUP BY original_text, original_language
# MAGIC ORDER BY apariciones DESC
# MAGIC LIMIT 20;

# COMMAND ----------

# DBTITLE 1,D2-V4: Cobertura Idiomatica
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D2-V4: Cobertura Idiomatica
# MAGIC -- Titulo: "Normalizacion por Idioma de Origen"
# MAGIC -- Tipo: Bar chart agrupado
# MAGIC -- Objetivo: Mostrar que el sistema maneja 4 idiomas
# MAGIC -- Metrica: COUNT por idioma y metodo
# MAGIC -- Dimension: original_language, normalization_method
# MAGIC -- Grano: 1 barra por idioma, color por metodo
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   CASE original_language
# MAGIC     WHEN 'en' THEN 'Ingles'
# MAGIC     WHEN 'es' THEN 'Espanol'
# MAGIC     WHEN 'de' THEN 'Aleman'
# MAGIC     WHEN 'fr' THEN 'Frances'
# MAGIC     ELSE 'Otro'
# MAGIC   END AS idioma_origen,
# MAGIC   normalization_method AS metodo,
# MAGIC   COUNT(*) AS total
# MAGIC FROM skills_demo.skills_empleados.gold_skill_normalization
# MAGIC WHERE skill_canonical_id IS NOT NULL
# MAGIC GROUP BY original_language, normalization_method
# MAGIC ORDER BY idioma_origen, total DESC;

# COMMAND ----------

# DBTITLE 1,D2-V5: Sinonimos IA
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D2-V5: Top Sinonimos Detectados por IA
# MAGIC -- Titulo: "Sinonimos Detectados Automaticamente"
# MAGIC -- Tipo: Table
# MAGIC -- Objetivo: Mostrar la inteligencia del sistema
# MAGIC -- Metrica: synonym_text -> skill_name_en
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   s.synonym_text AS sinonimo_detectado,
# MAGIC   t.skill_name_en AS skill_canonica,
# MAGIC   s.synonym_language AS idioma,
# MAGIC   s.synonym_type AS tipo,
# MAGIC   s.similarity_score AS similitud,
# MAGIC   s.source AS origen
# MAGIC FROM skills_demo.skills_empleados.skill_synonyms_silver s
# MAGIC JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC   ON s.skill_canonical_id = t.skill_canonical_id
# MAGIC WHERE s.source = 'ai_detected'
# MAGIC ORDER BY s.similarity_score DESC
# MAGIC LIMIT 15;

# COMMAND ----------

# DBTITLE 1,D3 - Confidence Header
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## Dashboard 3: Confianza y Validación
# MAGIC
# MAGIC **Audiencia**: HRBPs, People Analytics  
# MAGIC **Mensaje**: *"Cada skill tiene un score de confianza explicable; sabemos qué fuentes lo sostienen"*  
# MAGIC **Filtros globales**: `department`, `confidence_tier`, `employee_id`

# COMMAND ----------

# DBTITLE 1,D3-V1: Distribucion de Tiers
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D3-V1: Distribucion de Confidence Tiers
# MAGIC -- Titulo: "Distribucion de Confianza en Skills"
# MAGIC -- Tipo: Stacked bar horizontal (1 barra) o donut
# MAGIC -- Objetivo: Vista rapida de la calidad general
# MAGIC -- Metrica: COUNT por tier
# MAGIC -- Dimension: confidence_tier
# MAGIC -- Grano: Global o por department
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   confidence_tier AS nivel_confianza,
# MAGIC   COUNT(*) AS total_asignaciones,
# MAGIC   ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct,
# MAGIC   ROUND(AVG(confidence_score), 1) AS score_promedio
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC GROUP BY confidence_tier
# MAGIC ORDER BY 
# MAGIC   CASE confidence_tier
# MAGIC     WHEN 'Expert Verified' THEN 1
# MAGIC     WHEN 'Confident' THEN 2
# MAGIC     WHEN 'Developing' THEN 3
# MAGIC     WHEN 'Declared' THEN 4
# MAGIC     WHEN 'Unverified' THEN 5
# MAGIC   END;

# COMMAND ----------

# DBTITLE 1,D3-V2: Contribucion de Fuentes
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D3-V2: Contribucion de Fuentes al Score
# MAGIC -- Titulo: "De donde viene la confianza?"
# MAGIC -- Tipo: Stacked bar chart (vertical)
# MAGIC -- Objetivo: Mostrar que cada fuente aporta al score total
# MAGIC -- Metrica: AVG de contrib_* por tier
# MAGIC -- Dimension: confidence_tier
# MAGIC -- Grano: 1 barra por tier, segmentos por fuente
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   confidence_tier AS tier,
# MAGIC   ROUND(AVG(cv_evidence_score * 0.20), 1) AS contrib_cv,
# MAGIC   ROUND(AVG(self_assessment_score * 0.10), 1) AS contrib_self,
# MAGIC   ROUND(AVG(manager_endorsement_score * 0.25), 1) AS contrib_manager,
# MAGIC   ROUND(AVG(peer_endorsement_score * 0.15), 1) AS contrib_peer,
# MAGIC   ROUND(AVG(certification_score * 0.15), 1) AS contrib_cert,
# MAGIC   ROUND(AVG(recency_score * 0.10), 1) AS contrib_recencia,
# MAGIC   ROUND(AVG(consistency_score * 0.05), 1) AS contrib_consistencia
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC GROUP BY confidence_tier
# MAGIC ORDER BY 
# MAGIC   CASE confidence_tier
# MAGIC     WHEN 'Expert Verified' THEN 1 WHEN 'Confident' THEN 2
# MAGIC     WHEN 'Developing' THEN 3 WHEN 'Declared' THEN 4 ELSE 5
# MAGIC   END;

# COMMAND ----------

# DBTITLE 1,D3-V3: Heatmap Skills x Tier
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D3-V3: Heatmap Skills x Tier
# MAGIC -- Titulo: "Mapa de Confianza por Skill"
# MAGIC -- Tipo: Heatmap
# MAGIC -- Objetivo: Donde estan las skills mas/menos verificadas
# MAGIC -- Metrica: COUNT de empleados por (skill, tier)
# MAGIC -- Dimension: skill_name_en (Y), confidence_tier (X)
# MAGIC -- Grano: celda por (skill, tier)
# MAGIC -- ============================================================
# MAGIC
# MAGIC WITH skill_counts AS (
# MAGIC   SELECT skill_name_en, COUNT(*) AS cnt
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC   GROUP BY skill_name_en
# MAGIC ),
# MAGIC top_skills AS (
# MAGIC   SELECT skill_name_en
# MAGIC   FROM skill_counts
# MAGIC   WHERE cnt >= 5
# MAGIC   ORDER BY cnt DESC
# MAGIC   LIMIT 15
# MAGIC )
# MAGIC SELECT
# MAGIC   gc.skill_name_en AS skill,
# MAGIC   gc.confidence_tier AS tier,
# MAGIC   COUNT(DISTINCT gc.employee_id) AS empleados
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence gc
# MAGIC INNER JOIN top_skills ts ON gc.skill_name_en = ts.skill_name_en
# MAGIC GROUP BY gc.skill_name_en, gc.confidence_tier
# MAGIC ORDER BY skill, 
# MAGIC   CASE tier WHEN 'Expert Verified' THEN 1 WHEN 'Confident' THEN 2 WHEN 'Developing' THEN 3 WHEN 'Declared' THEN 4 ELSE 5 END;

# COMMAND ----------

# DBTITLE 1,D3-V4: Endorsements Pendientes
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D3-V4: Endorsements Pendientes
# MAGIC -- Titulo: "Skills sin Validacion de Manager"
# MAGIC -- Tipo: Bar chart + KPI counter
# MAGIC -- Objetivo: Mostrar oportunidad de mejorar scores
# MAGIC -- Metrica: COUNT de skills sin manager endorsement
# MAGIC -- Dimension: department (via gap table)
# MAGIC -- Grano: por departamento
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   category_l1 AS categoria,
# MAGIC   COUNT(*) AS total_skills,
# MAGIC   SUM(CASE WHEN manager_endorsement_score = 0 THEN 1 ELSE 0 END) AS sin_endorsement_manager,
# MAGIC   ROUND(
# MAGIC     SUM(CASE WHEN manager_endorsement_score = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)
# MAGIC   , 1) AS pct_sin_manager
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC GROUP BY category_l1
# MAGIC ORDER BY pct_sin_manager DESC;

# COMMAND ----------

# DBTITLE 1,D3-V5: Scatter Self vs Manager
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D3-V5: Discrepancias Self vs Manager
# MAGIC -- Titulo: "Donde Difieren Empleado y Manager?"
# MAGIC -- Tipo: Scatter plot
# MAGIC -- Objetivo: Detectar over/under-confidence
# MAGIC -- Metrica: self_declared_level (X) vs manager_assessed_level (Y)
# MAGIC -- Dimension: confidence_tier (color)
# MAGIC -- Grano: 1 punto por (employee, skill)
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   skill_name_en,
# MAGIC   self_declared_level AS nivel_autodeclarado,
# MAGIC   ROUND(manager_assessed_level, 1) AS nivel_manager,
# MAGIC   confidence_tier AS tier,
# MAGIC   confidence_score,
# MAGIC   CASE
# MAGIC     WHEN self_declared_level > manager_assessed_level + 1 THEN 'Sobreestimacion'
# MAGIC     WHEN manager_assessed_level > self_declared_level + 1 THEN 'Infraestimacion'
# MAGIC     ELSE 'Alineado'
# MAGIC   END AS tipo_discrepancia
# MAGIC FROM skills_demo.skills_empleados.gold_skill_confidence
# MAGIC WHERE self_declared_level > 0 AND manager_assessed_level > 0
# MAGIC ORDER BY ABS(self_declared_level - manager_assessed_level) DESC
# MAGIC LIMIT 100;

# COMMAND ----------

# DBTITLE 1,D4 - Gaps Header
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## Dashboard 4: Gaps de Skills
# MAGIC
# MAGIC **Audiencia**: HRBPs, L&D, Managers  
# MAGIC **Mensaje**: *"Sabemos exactamente qué skills faltan, a quién y con qué prioridad desarrollarlas"*  
# MAGIC **Filtros globales**: `department`, `role_title`, `gap_severity`

# COMMAND ----------

# DBTITLE 1,D4-V1: KPIs de Gaps
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D4-V1: KPI de Gaps
# MAGIC -- Titulo: "Resumen de Brechas"
# MAGIC -- Tipo: KPI cards (4)
# MAGIC -- Objetivo: Volumetria rapida de gaps
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   SUM(CASE WHEN gap_severity = 'critical_gap' THEN 1 ELSE 0 END) AS gaps_criticos,
# MAGIC   SUM(CASE WHEN gap_severity = 'moderate_gap' THEN 1 ELSE 0 END) AS gaps_moderados,
# MAGIC   SUM(CASE WHEN gap_severity = 'growth_opportunity' THEN 1 ELSE 0 END) AS oportunidades_crecimiento,
# MAGIC   SUM(CASE WHEN gap_severity IN ('strength', 'superstar') THEN 1 ELSE 0 END) AS fortalezas
# MAGIC FROM skills_demo.skills_empleados.gold_skill_gap;

# COMMAND ----------

# DBTITLE 1,D4-V2: Heatmap Gaps
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D4-V2: Heatmap Gaps por Rol y Skill
# MAGIC -- Titulo: "Mapa de Brechas: Rol x Skill"
# MAGIC -- Tipo: Heatmap
# MAGIC -- Objetivo: Donde estan concentrados los gaps criticos
# MAGIC -- Metrica: AVG(gap_points), negativo = brecha
# MAGIC -- Dimension X: skill_name_en
# MAGIC -- Dimension Y: role_title
# MAGIC -- Color: gap_severity (rojo critico, amarillo moderado, verde ok)
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   role_title AS rol,
# MAGIC   skill_name_en AS skill,
# MAGIC   ROUND(AVG(gap_points), 1) AS gap_promedio,
# MAGIC   ROUND(AVG(actual_confidence), 1) AS confidence_promedio,
# MAGIC   ROUND(AVG(required_confidence), 1) AS requerido,
# MAGIC   COUNT(DISTINCT employee_id) AS empleados_afectados,
# MAGIC   MAX(gap_severity) AS severidad_max
# MAGIC FROM skills_demo.skills_empleados.gold_skill_gap
# MAGIC WHERE gap_severity IN ('critical_gap', 'moderate_gap')
# MAGIC GROUP BY role_title, skill_name_en
# MAGIC HAVING COUNT(DISTINCT employee_id) >= 2
# MAGIC ORDER BY gap_promedio ASC;

# COMMAND ----------

# DBTITLE 1,D4-V3: Top 10 Gaps Urgentes
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D4-V3: Top 10 Gaps mas Urgentes
# MAGIC -- Titulo: "Top 10 Brechas mas Urgentes (por prioridad)"
# MAGIC -- Tipo: Bar chart horizontal
# MAGIC -- Objetivo: Actionable - cuales atacar primero
# MAGIC -- Metrica: SUM(priority_score) por skill
# MAGIC -- Dimension: skill_name_en
# MAGIC -- Grano: 1 barra por skill (agregado across employees)
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   skill_name_en AS skill,
# MAGIC   role_title AS rol,
# MAGIC   ROUND(SUM(priority_score), 1) AS prioridad_total,
# MAGIC   COUNT(DISTINCT employee_id) AS empleados_afectados,
# MAGIC   ROUND(AVG(actual_confidence), 0) AS confidence_actual_avg,
# MAGIC   ROUND(AVG(required_confidence), 0) AS requerido_avg
# MAGIC FROM skills_demo.skills_empleados.gold_skill_gap
# MAGIC WHERE gap_severity IN ('critical_gap', 'moderate_gap')
# MAGIC GROUP BY skill_name_en, role_title
# MAGIC ORDER BY prioridad_total DESC
# MAGIC LIMIT 10;

# COMMAND ----------

# DBTITLE 1,D4-V4: Posicion vs Peers
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D4-V4: Posicion vs Peers
# MAGIC -- Titulo: "Posicion de Empleados vs sus Peers"
# MAGIC -- Tipo: Bar chart agrupado o scatter
# MAGIC -- Objetivo: Quien esta por debajo/encima del benchmark
# MAGIC -- Metrica: actual_confidence vs peer_median
# MAGIC -- Dimension: peer_position
# MAGIC -- Grano: COUNT por categoria de posicion
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   peer_position AS posicion_vs_peers,
# MAGIC   COUNT(*) AS total,
# MAGIC   ROUND(AVG(actual_confidence), 1) AS confidence_promedio,
# MAGIC   ROUND(AVG(peer_median), 1) AS peer_median_promedio
# MAGIC FROM skills_demo.skills_empleados.gold_skill_gap
# MAGIC WHERE peer_position IS NOT NULL
# MAGIC GROUP BY peer_position
# MAGIC ORDER BY 
# MAGIC   CASE peer_position
# MAGIC     WHEN 'Above P75 (Top Quartile)' THEN 1
# MAGIC     WHEN 'Above Median' THEN 2
# MAGIC     WHEN 'Below Median' THEN 3
# MAGIC     WHEN 'Bottom Quartile' THEN 4
# MAGIC   END;

# COMMAND ----------

# DBTITLE 1,D4-V5: Plan de Desarrollo
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D4-V5: Acciones Recomendadas (Plan de Desarrollo)
# MAGIC -- Titulo: "Plan de Desarrollo: Acciones por Severidad"
# MAGIC -- Tipo: Table con filtro
# MAGIC -- Objetivo: Dar acciones concretas a HRBPs
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   role_title AS rol,
# MAGIC   skill_name_en AS skill,
# MAGIC   gap_severity AS severidad,
# MAGIC   actual_confidence AS confidence_actual,
# MAGIC   required_confidence AS requerido,
# MAGIC   gap_points AS brecha,
# MAGIC   peer_position AS vs_peers,
# MAGIC   recommended_action AS accion_recomendada
# MAGIC FROM skills_demo.skills_empleados.gold_skill_gap
# MAGIC WHERE gap_severity IN ('critical_gap', 'moderate_gap')
# MAGIC ORDER BY priority_score DESC
# MAGIC LIMIT 25;

# COMMAND ----------

# DBTITLE 1,D5 - Recruiting Header
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## Dashboard 5: Movilidad Interna / Recruiting
# MAGIC
# MAGIC **Audiencia**: Talent Acquisition, Hiring Managers  
# MAGIC **Mensaje**: *"Para cada vacante, un ranking explicable de candidatos internos con probabilidad de éxito"*  
# MAGIC **Filtros globales**: `vacancy_title`, `match_tier`, `department`

# COMMAND ----------

# DBTITLE 1,D5-V1: Pipeline Health
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D5-V1: Pipeline Health por Vacante
# MAGIC -- Titulo: "Salud del Pipeline de Movilidad Interna"
# MAGIC -- Tipo: Bar chart horizontal con color por health
# MAGIC -- Objetivo: Que vacantes tienen candidatos y cuales no
# MAGIC -- Metrica: total por tier
# MAGIC -- Dimension: vacancy_title
# MAGIC -- Color: pipeline_health (verde healthy, rojo critical)
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   vacancy_title AS vacante,
# MAGIC   vacancy_department AS departamento,
# MAGIC   vacancy_priority AS prioridad,
# MAGIC   total_shortlisted AS candidatos_shortlist,
# MAGIC   top_matches,
# MAGIC   strong_fits,
# MAGIC   potential_fits,
# MAGIC   best_fit_score AS mejor_score,
# MAGIC   pipeline_health AS salud_pipeline,
# MAGIC   days_to_fill_target AS dias_para_cubrir,
# MAGIC   pipeline_recommendation AS recomendacion
# MAGIC FROM skills_demo.skills_empleados.v_recruiting_pipeline
# MAGIC ORDER BY 
# MAGIC   CASE pipeline_health WHEN 'Critical' THEN 1 WHEN 'At Risk' THEN 2 WHEN 'Moderate' THEN 3 ELSE 4 END;

# COMMAND ----------

# DBTITLE 1,D5-V2: Shortlist Detalle
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D5-V2: Shortlist de una Vacante (detail view)
# MAGIC -- Titulo: "Shortlist: [Vacante seleccionada]"
# MAGIC -- Tipo: Table con score bars
# MAGIC -- Objetivo: Ver candidatos rankeados con explicacion
# MAGIC -- Metrica: overall_fit_score + desglose
# MAGIC -- Dimension: employee_id, rank
# MAGIC -- Grano: 1 fila por candidato
# MAGIC -- NOTA: Filtrar por vacancy_title con parametro
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   rank_position AS `#`,
# MAGIC   employee_id,
# MAGIC   overall_fit_score AS score_total,
# MAGIC   match_tier AS tier,
# MAGIC   CONCAT(required_matched, '/', required_total) AS skills_cubiertas,
# MAGIC   exact_skill_match_score AS skill_score,
# MAGIC   adjacent_skill_score AS adyacentes,
# MAGIC   learning_potential_score AS potencial,
# MAGIC   geo_mobility_score AS geo,
# MAGIC   aspiration_alignment_score AS aspiracion,
# MAGIC   candidate_city AS ciudad,
# MAGIC   candidate_work_mode AS modalidad,
# MAGIC   recruiter_action AS siguiente_paso
# MAGIC FROM skills_demo.skills_empleados.gold_recruiting_shortlist
# MAGIC WHERE vacancy_title = 'ML Engineer - GenAI'  -- Parametrizar en dashboard
# MAGIC ORDER BY rank_position
# MAGIC LIMIT 10;

# COMMAND ----------

# DBTITLE 1,D5-V3: Radar de Match
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D5-V3: Radar de Match (un candidato)
# MAGIC -- Titulo: "Radar de Compatibilidad"
# MAGIC -- Tipo: Radar / spider chart (o bar chart como fallback)
# MAGIC -- Objetivo: Ver fortalezas y debilidades del match
# MAGIC -- Metrica: 7 sub-scores del candidato #1
# MAGIC -- Dimension: dimension del score
# MAGIC -- Grano: 1 punto por dimension
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT dimension, score FROM (
# MAGIC   SELECT 'Skills Exactas' AS dimension, exact_skill_match_score AS score, 1 AS ord
# MAGIC   FROM skills_demo.skills_empleados.gold_recruiting_shortlist WHERE vacancy_title = 'ML Engineer - GenAI' AND rank_position = 1
# MAGIC   UNION ALL
# MAGIC   SELECT 'Skills Adyacentes', adjacent_skill_score, 2
# MAGIC   FROM skills_demo.skills_empleados.gold_recruiting_shortlist WHERE vacancy_title = 'ML Engineer - GenAI' AND rank_position = 1
# MAGIC   UNION ALL
# MAGIC   SELECT 'Potencial Aprendizaje', learning_potential_score, 3
# MAGIC   FROM skills_demo.skills_empleados.gold_recruiting_shortlist WHERE vacancy_title = 'ML Engineer - GenAI' AND rank_position = 1
# MAGIC   UNION ALL
# MAGIC   SELECT 'Confianza Perfil', profile_confidence_score, 4
# MAGIC   FROM skills_demo.skills_empleados.gold_recruiting_shortlist WHERE vacancy_title = 'ML Engineer - GenAI' AND rank_position = 1
# MAGIC   UNION ALL
# MAGIC   SELECT 'Movilidad Geografica', geo_mobility_score, 5
# MAGIC   FROM skills_demo.skills_empleados.gold_recruiting_shortlist WHERE vacancy_title = 'ML Engineer - GenAI' AND rank_position = 1
# MAGIC   UNION ALL
# MAGIC   SELECT 'Modalidad Trabajo', work_mode_score, 6
# MAGIC   FROM skills_demo.skills_empleados.gold_recruiting_shortlist WHERE vacancy_title = 'ML Engineer - GenAI' AND rank_position = 1
# MAGIC   UNION ALL
# MAGIC   SELECT 'Aspiraciones', aspiration_alignment_score, 7
# MAGIC   FROM skills_demo.skills_empleados.gold_recruiting_shortlist WHERE vacancy_title = 'ML Engineer - GenAI' AND rank_position = 1
# MAGIC ) t
# MAGIC ORDER BY ord;

# COMMAND ----------

# DBTITLE 1,D5-V4: Demand vs Supply
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D5-V4: Demand-Supply de Skills
# MAGIC -- Titulo: "Escasez de Skills: Demanda vs Oferta Interna"
# MAGIC -- Tipo: Bar chart con dos series (demand, supply)
# MAGIC -- Objetivo: Que skills son dificiles de cubrir internamente
# MAGIC -- Metrica: vacancies_requiring vs supply_confident
# MAGIC -- Dimension: skill_name_en
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   skill_name_en AS skill,
# MAGIC   demand_vacancies AS vacantes_que_piden,
# MAGIC   supply_confident AS empleados_con_confidence,
# MAGIC   supply_expert AS empleados_expertos,
# MAGIC   supply_demand_status AS estado
# MAGIC FROM skills_demo.skills_empleados.v_skill_demand_supply
# MAGIC WHERE demand_vacancies > 0
# MAGIC ORDER BY 
# MAGIC   CASE supply_demand_status 
# MAGIC     WHEN 'Critical Shortage' THEN 1 
# MAGIC     WHEN 'Shortage' THEN 2 
# MAGIC     ELSE 3 
# MAGIC   END,
# MAGIC   demand_vacancies DESC;

# COMMAND ----------

# DBTITLE 1,D5-V5: Narrativa del Match
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D5-V5: Narrativa del Match (texto)
# MAGIC -- Titulo: "Explicacion del Matching"
# MAGIC -- Tipo: Text card / detail panel
# MAGIC -- Objetivo: Mostrar la narrativa generada en castellano
# MAGIC -- Metrica: ai_explanation
# MAGIC -- Grano: 1 texto por candidato seleccionado
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   vacancy_title AS vacante,
# MAGIC   employee_id,
# MAGIC   rank_position AS posicion,
# MAGIC   overall_fit_score AS score,
# MAGIC   match_tier AS tier,
# MAGIC   ai_explanation AS explicacion_ia,
# MAGIC   recruiter_action AS accion
# MAGIC FROM skills_demo.skills_empleados.gold_recruiting_shortlist
# MAGIC WHERE rank_position <= 3
# MAGIC ORDER BY vacancy_title, rank_position;

# COMMAND ----------

# DBTITLE 1,D6 - Staleness Header
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## Dashboard 6: Perfiles Desactualizados
# MAGIC
# MAGIC **Audiencia**: People Ops, Managers directos  
# MAGIC **Mensaje**: *"Ningún perfil se queda atrás: alertas escalonadas y campañas de actualización"*  
# MAGIC **Filtros globales**: `staleness_tier`, `department`, `nudge_type`

# COMMAND ----------

# DBTITLE 1,D6-V1: Distribucion Frescura
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D6-V1: Distribucion de Frescura
# MAGIC -- Titulo: "Estado de Frescura de Perfiles"
# MAGIC -- Tipo: Donut o stacked bar (1 barra)
# MAGIC -- Objetivo: Cuantos perfiles estan al dia vs desactualizados
# MAGIC -- Metrica: COUNT por staleness_tier
# MAGIC -- Dimension: staleness_tier
# MAGIC -- Color: verde (Fresh) -> rojo (Abandoned)
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   staleness_tier AS estado,
# MAGIC   COUNT(*) AS empleados,
# MAGIC   ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct,
# MAGIC   ROUND(AVG(days_since_last_update), 0) AS dias_promedio,
# MAGIC   ROUND(AVG(profile_completeness), 0) AS completitud_promedio
# MAGIC FROM skills_demo.skills_empleados.gold_profile_staleness
# MAGIC GROUP BY staleness_tier
# MAGIC ORDER BY 
# MAGIC   CASE staleness_tier
# MAGIC     WHEN 'Fresh' THEN 1 WHEN 'Aging' THEN 2 WHEN 'Stale' THEN 3
# MAGIC     WHEN 'Very Stale' THEN 4 ELSE 5
# MAGIC   END;

# COMMAND ----------

# DBTITLE 1,D6-V2: Timeline Actividad
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D6-V2: Timeline de Ultima Actividad
# MAGIC -- Titulo: "Cuando se actualizo cada perfil por ultima vez"
# MAGIC -- Tipo: Scatter / strip plot
# MAGIC -- Objetivo: Ver la distribucion temporal de actualizaciones
# MAGIC -- Metrica: last_activity_date (X), avg_confidence (Y)
# MAGIC -- Color: staleness_tier
# MAGIC -- Grano: 1 punto por empleado
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   last_activity_date AS ultima_actividad,
# MAGIC   days_since_last_update AS dias_sin_actualizar,
# MAGIC   avg_confidence AS confianza_promedio,
# MAGIC   staleness_tier AS estado,
# MAGIC   profile_completeness AS completitud,
# MAGIC   nudge_type AS tipo_alerta
# MAGIC FROM skills_demo.skills_empleados.gold_profile_staleness
# MAGIC ORDER BY days_since_last_update DESC;

# COMMAND ----------

# DBTITLE 1,D6-V3: Nudges Pendientes
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D6-V3: Campana de Nudges Pendientes
# MAGIC -- Titulo: "Alertas de Actualizacion Pendientes"
# MAGIC -- Tipo: Bar chart agrupado
# MAGIC -- Objetivo: Cuantos nudges de cada tipo hay que enviar
# MAGIC -- Metrica: COUNT por nudge_type
# MAGIC -- Dimension: nudge_type
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   CASE nudge_type
# MAGIC     WHEN 'none' THEN 'Sin accion'
# MAGIC     WHEN 'soft_nudge' THEN 'Recordatorio suave'
# MAGIC     WHEN 'email_reminder' THEN 'Email formal'
# MAGIC     WHEN 'hrbp_alert' THEN 'Alerta a HRBP'
# MAGIC     WHEN 'escalation' THEN 'Escalado urgente'
# MAGIC   END AS tipo_alerta,
# MAGIC   nudge_type,
# MAGIC   COUNT(*) AS empleados,
# MAGIC   ROUND(AVG(days_since_last_update), 0) AS dias_promedio,
# MAGIC   ROUND(AVG(avg_confidence), 1) AS confianza_promedio
# MAGIC FROM skills_demo.skills_empleados.gold_profile_staleness
# MAGIC GROUP BY nudge_type
# MAGIC ORDER BY 
# MAGIC   CASE nudge_type
# MAGIC     WHEN 'none' THEN 5 WHEN 'soft_nudge' THEN 4 WHEN 'email_reminder' THEN 3
# MAGIC     WHEN 'hrbp_alert' THEN 2 ELSE 1
# MAGIC   END;

# COMMAND ----------

# DBTITLE 1,D6-V4: Impacto Staleness
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D6-V4: Impacto de Staleness en Confianza
# MAGIC -- Titulo: "Impacto: Perfiles Antiguos Pierden Confianza"
# MAGIC -- Tipo: Line chart o scatter
# MAGIC -- Objetivo: Demostrar correlacion staleness <> baja confianza
# MAGIC -- Metrica: days_since_last_update (X), avg_confidence (Y)
# MAGIC -- Grano: 1 punto por empleado
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   staleness_tier AS estado,
# MAGIC   ROUND(AVG(days_since_last_update), 0) AS dias_sin_actualizar,
# MAGIC   ROUND(AVG(avg_confidence), 1) AS confianza_promedio,
# MAGIC   ROUND(AVG(profile_completeness), 0) AS completitud_promedio,
# MAGIC   COUNT(*) AS empleados
# MAGIC FROM skills_demo.skills_empleados.gold_profile_staleness
# MAGIC GROUP BY staleness_tier
# MAGIC ORDER BY dias_sin_actualizar;

# COMMAND ----------

# DBTITLE 1,D6-V5: Lista de Accion
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- D6-V5: Lista de Accion (empleados que necesitan atencion)
# MAGIC -- Titulo: "Empleados que Requieren Intervencion"
# MAGIC -- Tipo: Table filtrable con urgencia
# MAGIC -- Objetivo: Lista actionable para People Ops
# MAGIC -- ============================================================
# MAGIC
# MAGIC SELECT
# MAGIC   employee_id,
# MAGIC   staleness_tier AS estado,
# MAGIC   days_since_last_update AS dias_sin_actualizar,
# MAGIC   profile_completeness AS completitud,
# MAGIC   skills_no_endorsement AS skills_sin_validar,
# MAGIC   avg_confidence AS confianza,
# MAGIC   recommended_action AS accion,
# MAGIC   ROUND(urgency_score, 2) AS urgencia
# MAGIC FROM skills_demo.skills_empleados.gold_profile_staleness
# MAGIC WHERE nudge_type NOT IN ('none')
# MAGIC ORDER BY urgency_score DESC
# MAGIC LIMIT 30;

# COMMAND ----------

# DBTITLE 1,Summary & Layout Recommendations
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## Resumen de Especificaciones para Creación
# MAGIC
# MAGIC ### Inventario Completo: 30 Visuales en 6 Dashboards
# MAGIC
# MAGIC | Dashboard | Visual | Título | Tipo de Gráfico | Tabla Principal |
# MAGIC |-----------|--------|--------|----------------|------------------|
# MAGIC | 1. Adopción | V1 | Estado de la Plataforma | KPI Cards (4) | gold_skill_confidence |
# MAGIC | 1. Adopción | V2 | Cobertura por Departamento | Bar horizontal | gold_skill_gap + gold_skill_confidence |
# MAGIC | 1. Adopción | V3 | Skills Verificadas por Persona | Histogram | gold_skill_confidence |
# MAGIC | 1. Adopción | V4 | Fuentes de Evidencia | Donut | skill_evidence |
# MAGIC | 1. Adopción | V5 | Ritmo de Perfilamiento | Line chart | skill_evidence |
# MAGIC | 2. Taxonomía | V1 | Tasa de Normalización | Stacked bar / donut | gold_skill_normalization |
# MAGIC | 2. Taxonomía | V2 | Catálogo por Categoría | Treemap | skill_taxonomy_silver |
# MAGIC | 2. Taxonomía | V3 | Skills Pendientes | Table | gold_skill_normalization |
# MAGIC | 2. Taxonomía | V4 | Normalización por Idioma | Bar agrupado | gold_skill_normalization |
# MAGIC | 2. Taxonomía | V5 | Sinónimos IA | Table | skill_synonyms_silver |
# MAGIC | 3. Confianza | V1 | Distribución de Tiers | Stacked bar / donut | gold_skill_confidence |
# MAGIC | 3. Confianza | V2 | Contribución de Fuentes | Stacked bar | gold_skill_confidence |
# MAGIC | 3. Confianza | V3 | Mapa Skills x Tier | Heatmap | gold_skill_confidence |
# MAGIC | 3. Confianza | V4 | Endorsements Pendientes | Bar chart | gold_skill_confidence |
# MAGIC | 3. Confianza | V5 | Self vs Manager | Scatter | gold_skill_confidence |
# MAGIC | 4. Gaps | V1 | Resumen de Brechas | KPI Cards (4) | gold_skill_gap |
# MAGIC | 4. Gaps | V2 | Mapa Rol x Skill | Heatmap | gold_skill_gap |
# MAGIC | 4. Gaps | V3 | Top 10 Urgentes | Bar horizontal | gold_skill_gap |
# MAGIC | 4. Gaps | V4 | Posición vs Peers | Bar agrupado | gold_skill_gap |
# MAGIC | 4. Gaps | V5 | Plan de Desarrollo | Table | gold_skill_gap |
# MAGIC | 5. Recruiting | V1 | Pipeline Health | Bar + colores | v_recruiting_pipeline |
# MAGIC | 5. Recruiting | V2 | Shortlist Detalle | Table | gold_recruiting_shortlist |
# MAGIC | 5. Recruiting | V3 | Radar de Match | Radar / Bar | gold_recruiting_shortlist |
# MAGIC | 5. Recruiting | V4 | Demand vs Supply | Bar 2 series | v_skill_demand_supply |
# MAGIC | 5. Recruiting | V5 | Narrativa del Match | Text card | gold_recruiting_shortlist |
# MAGIC | 6. Staleness | V1 | Frescura de Perfiles | Donut | gold_profile_staleness |
# MAGIC | 6. Staleness | V2 | Timeline Actividad | Scatter | gold_profile_staleness |
# MAGIC | 6. Staleness | V3 | Nudges Pendientes | Bar chart | gold_profile_staleness |
# MAGIC | 6. Staleness | V4 | Impacto en Confianza | Line chart | gold_profile_staleness |
# MAGIC | 6. Staleness | V5 | Lista de Acción | Table | gold_profile_staleness |
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Layout Recomendado por Dashboard (Lakeview)
# MAGIC
# MAGIC ```
# MAGIC ┌─────────────────────────────────────────────────────────┐
# MAGIC │  [KPI 1]  [KPI 2]  [KPI 3]  [KPI 4]               │  <- Fila 1: Counter cards
# MAGIC ├─────────────────────────────┬───────────────────────────┤
# MAGIC │  Visual principal (V2)      │  Visual secundario (V3)   │  <- Fila 2: 60%/40%
# MAGIC │  (heatmap / bar chart)      │  (donut / histogram)      │
# MAGIC ├─────────────────────────────┼───────────────────────────┤
# MAGIC │  Visual detalle (V4)        │  Visual insight (V5)      │  <- Fila 3: 50%/50%
# MAGIC │  (bar chart)                │  (scatter / table)        │
# MAGIC └─────────────────────────────┴───────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC ### Tips para la Demo
# MAGIC
# MAGIC 1. **Empezar siempre por los KPIs**, Dan contexto numérico inmediato
# MAGIC 2. **Un click = un drill-down**, Cada visual filtra los demás (cross-filter en Lakeview)
# MAGIC 3. **Color consistente**, Verde siempre = bueno, Rojo siempre = acción
# MAGIC 4. **Cerrar con la tabla actionable**, El último visual siempre es "qué hacer ahora"
# MAGIC 5. **Transición entre dashboards**, El último visual de uno conecta con el primero del siguiente
# MAGIC
# MAGIC ### Flujo Narrativo en la Demo
# MAGIC
# MAGIC ```
# MAGIC D1: "Tenemos 200 perfiles, 68 skills, 92% normalizacion"    (situacion)
# MAGIC       ↓
# MAGIC D2: "El catalogo se autogestiona con IA"                     (capacidad)
# MAGIC       ↓
# MAGIC D3: "Cada skill tiene confianza explicable"                  (credibilidad)
# MAGIC       ↓
# MAGIC D4: "Detectamos gaps criticos automaticamente"               (valor L&D)
# MAGIC       ↓
# MAGIC D5: "Matching inteligente con explicacion"                   (valor Recruiting)
# MAGIC       ↓
# MAGIC D6: "Nadie se queda atras: alertas proactivas"              (operacion)
# MAGIC ```