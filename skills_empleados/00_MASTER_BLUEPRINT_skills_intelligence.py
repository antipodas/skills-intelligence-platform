# Databricks notebook source
# DBTITLE 1,Master Blueprint
# MAGIC %md
# MAGIC # Master Blueprint, Demo End-to-End Skills Intelligence
# MAGIC
# MAGIC ## Objetivo
# MAGIC
# MAGIC Este notebook consolida todo el diseño reusable y accionable de la demo end-to-end de **People + Recruiting centrada en skills** sobre el schema `skills_demo.skills_empleados`.
# MAGIC
# MAGIC Está organizado en el orden exacto pedido y sirve como índice maestro hacia los notebooks especializados ya diseñados.
# MAGIC
# MAGIC ## Entregables ya creados
# MAGIC
# MAGIC * 13_demo_walkthrough_completo
# MAGIC
# MAGIC ## Índice
# MAGIC
# MAGIC 1. Arquitectura objetivo
# MAGIC 2. Objetos de Unity Catalog
# MAGIC 3. SQL DDL base
# MAGIC 4. Diseño y generación de CVs sintéticos
# MAGIC 5. Parsing e Information Extraction
# MAGIC 6. Traducción y normalización de skills
# MAGIC 7. Confidence score y endorsements
# MAGIC 8. Gap analysis y perfiles enriquecidos
# MAGIC 9. Matching de vacantes
# MAGIC 10. Configuración de Genie Space
# MAGIC 11. Dashboards
# MAGIC 12. Knowledge Assistant
# MAGIC 13. Blueprint de Databricks App
# MAGIC 14. Walkthrough completo en castellano
# MAGIC 15. Talk track ejecutivo de 2 minutos
# MAGIC 16. Próximos pasos para pasar de demo a MVP

# COMMAND ----------

# DBTITLE 1,1 Arquitectura objetivo
# MAGIC %md
# MAGIC ## 1. Arquitectura objetivo
# MAGIC
# MAGIC ### Capas funcionales
# MAGIC
# MAGIC * **Ingesta documental**: PDFs de CVs multilingües + documentos HR/políticas en Volumes.
# MAGIC * **Extracción con IA**: `ai_parse_document` + `ai_extract` para transformar PDF → JSON estructurado.
# MAGIC * **Normalización semántica**: traducción implícita, sinónimos, similitud semántica y taxonomía canónica.
# MAGIC * **Enriquecimiento People**: confidence score, endorsements, gap analysis, readiness, narrativa IA.
# MAGIC * **Enriquecimiento Recruiting**: matching 7D, shortlist, demand-supply, explicación IA.
# MAGIC * **Experiencia de consumo**: Genie, dashboards, Knowledge Assistant, App.
# MAGIC
# MAGIC ### Arquitectura lógica
# MAGIC
# MAGIC ```text
# MAGIC PDF CVs + HR Docs
# MAGIC       │
# MAGIC       ▼
# MAGIC Volumes (Unity Catalog)
# MAGIC       │
# MAGIC       ▼
# MAGIC Bronze
# MAGIC * cv_registry
# MAGIC * cv_parse_raw
# MAGIC * cv_extraction_raw
# MAGIC       │
# MAGIC       ▼
# MAGIC Silver
# MAGIC * cv_extracted_fields
# MAGIC * cv_skills_exploded
# MAGIC * skill_taxonomy_silver
# MAGIC * skill_synonyms_silver
# MAGIC * role_skill_requirements_silver
# MAGIC * vacancies_silver
# MAGIC * endorsements / assessments / evidence / certifications / preferences
# MAGIC       │
# MAGIC       ▼
# MAGIC Gold
# MAGIC * gold_skill_confidence
# MAGIC * gold_skill_gap
# MAGIC * gold_employee_profile
# MAGIC * gold_employee_narrative
# MAGIC * gold_internal_mobility_match
# MAGIC * gold_recruiting_shortlist
# MAGIC * gold_profile_staleness
# MAGIC * gold_skill_normalization
# MAGIC       │
# MAGIC       ├── Genie Space
# MAGIC       ├── Dashboards Lakeview
# MAGIC       ├── Knowledge Assistant
# MAGIC       └── Databricks App
# MAGIC ```
# MAGIC
# MAGIC ### Principios de diseño
# MAGIC
# MAGIC * Todo explicable y trazable
# MAGIC * Multilingüe desde origen
# MAGIC * Demoable en 12-15 minutos
# MAGIC * Reusable hacia MVP
# MAGIC * SQL-first donde aporta velocidad de demo
# MAGIC * IA donde aporta diferenciación clara

# COMMAND ----------

# DBTITLE 1,2 Objetos de Unity Catalog
# MAGIC %md
# MAGIC ## 2. Objetos de Unity Catalog
# MAGIC
# MAGIC ### Schema principal
# MAGIC * `skills_demo.skills_empleados`
# MAGIC
# MAGIC ### Volumes
# MAGIC * `cvs_raw`
# MAGIC * `hr_documents`
# MAGIC * `role_profiles`
# MAGIC * `design_assets`
# MAGIC * `app_assets`
# MAGIC
# MAGIC ### Bronze
# MAGIC * `cv_registry`
# MAGIC * `cv_parse_raw`
# MAGIC * `cv_extraction_raw`
# MAGIC
# MAGIC ### Silver
# MAGIC * `cv_extracted_fields`
# MAGIC * `cv_skills_exploded`
# MAGIC * `skill_taxonomy_silver`
# MAGIC * `skill_synonyms_silver`
# MAGIC * `role_skill_requirements_silver`
# MAGIC * `vacancies_silver`
# MAGIC * `skill_self_assessments`
# MAGIC * `skill_endorsements`
# MAGIC * `skill_certifications`
# MAGIC * `skill_evidence`
# MAGIC * `employee_preferences`
# MAGIC
# MAGIC ### Gold
# MAGIC * `gold_skill_confidence`
# MAGIC * `gold_skill_gap`
# MAGIC * `gold_role_peer_baseline`
# MAGIC * `gold_profile_staleness`
# MAGIC * `gold_employee_profile`
# MAGIC * `gold_employee_narrative`
# MAGIC * `gold_skill_normalization`
# MAGIC * `gold_internal_mobility_match`
# MAGIC * `gold_recruiting_shortlist`
# MAGIC
# MAGIC ### Views
# MAGIC * `v_skill_autocomplete`
# MAGIC * `v_skill_adjacency`
# MAGIC * `v_profile_confidence`
# MAGIC * `v_employee_skill_scorecard`
# MAGIC * `v_recruiting_pipeline`
# MAGIC * `v_skill_demand_supply`
# MAGIC * `v_quarterly_new_skill_proposals`
# MAGIC * `v_quarterly_emerging_trends`
# MAGIC * `v_quarterly_synonym_review`
# MAGIC * `v_expiring_certifications`
# MAGIC * `v_skill_discrepancies`
# MAGIC * `v_employee_narrative_template`

# COMMAND ----------

# DBTITLE 1,3 SQL DDL base
# MAGIC %md
# MAGIC ## 3. SQL DDL base
# MAGIC
# MAGIC ### Decisiones
# MAGIC
# MAGIC * Sin `DEFAULT` clauses para compatibilidad serverless.
# MAGIC * Tipado simple y portable.
# MAGIC * Trazabilidad por `id`, `created_at`, `updated_at` cuando aplica.
# MAGIC
# MAGIC ### Base ya diseñada
# MAGIC
# MAGIC La base DDL está contemplada en el notebook de setup inicial y se complementa con los diseños posteriores.
# MAGIC
# MAGIC ### Recomendación de construcción real
# MAGIC
# MAGIC * Notebook `00_setup_schema_ddl`
# MAGIC * Separar por bloques:
# MAGIC   * Volumes
# MAGIC   * Bronze
# MAGIC   * Silver
# MAGIC   * Gold
# MAGIC   * Views
# MAGIC * Añadir comentarios de negocio en cada tabla y columna clave
# MAGIC * Publicar DDL final versionado
# MAGIC
# MAGIC ### Contenido mínimo de DDL
# MAGIC
# MAGIC * tablas de registro documental
# MAGIC * tablas perfil/skill
# MAGIC * taxonomía y sinónimos
# MAGIC * tablas de endorsements/certificaciones/evidencias
# MAGIC * tablas de vacantes
# MAGIC * tablas gold de score, gaps, matching y narrativa

# COMMAND ----------

# DBTITLE 1,4 Diseño y generación de CVs
# MAGIC %md
# MAGIC ## 4. Diseño y generación de CVs sintéticos
# MAGIC
# MAGIC ### Objetivo
# MAGIC Crear un corpus de CVs realista, multilingüe y suficientemente diverso para demostrar parsing, extracción, traducción, normalización y matching.
# MAGIC
# MAGIC ### Especificación
# MAGIC
# MAGIC * **500 CVs PDF**
# MAGIC * Idiomas: 125 EN, 125 ES, 125 DE, 125 FR
# MAGIC * Formatos: modern, europass, two_column, compact, creative
# MAGIC * Distribución laboral:
# MAGIC   * 7 departamentos
# MAGIC   * 10 job levels (IC1-IC5, M1-M3, D1-D2)
# MAGIC   * 8-25 skills por perfil
# MAGIC * 15% con ruido documental para robustez demo
# MAGIC
# MAGIC ### Artefactos
# MAGIC
# MAGIC * PDFs en `/Volumes/skills_demo/skills_empleados/cvs_raw/{en|es|de|fr}/`
# MAGIC * Ground truth en `/Volumes/skills_demo/skills_empleados/cvs_raw/profiles_metadata.json`
# MAGIC
# MAGIC ### Qué incluir en cada CV
# MAGIC
# MAGIC * Identidad y contacto
# MAGIC * Ubicación y país
# MAGIC * Resumen profesional
# MAGIC * Historial laboral
# MAGIC * Educación
# MAGIC * Certificaciones
# MAGIC * Idiomas
# MAGIC * Skills hard y soft
# MAGIC * Proyectos/logros
# MAGIC
# MAGIC ### Qué hace reusable este set
# MAGIC
# MAGIC * Permite medir precisión de extracción
# MAGIC * Sirve para skills_demo repetibles
# MAGIC * Ayuda a construir dashboards consistentes
# MAGIC * Se puede extender con nuevos roles fácilmente

# COMMAND ----------

# DBTITLE 1,5 Parsing e Information Extraction
# MAGIC %md
# MAGIC ## 5. Parsing e Information Extraction
# MAGIC
# MAGIC ### Diseño
# MAGIC
# MAGIC Pipeline en 5 pasos:
# MAGIC
# MAGIC 1. PDF bytes desde Volume
# MAGIC 2. `ai_parse_document` v2.0
# MAGIC 3. `ai_extract` v2.0 sobre el `VARIANT` devuelto
# MAGIC 4. Flatten a columnas tipadas
# MAGIC 5. Explode de skills a nivel fila
# MAGIC
# MAGIC ### Campos extraídos
# MAGIC
# MAGIC 17 campos estructurados, por ejemplo:
# MAGIC
# MAGIC * nombre
# MAGIC * email
# MAGIC * teléfono
# MAGIC * país (ISO alpha-2)
# MAGIC * ciudad
# MAGIC * years_experience
# MAGIC * current_role
# MAGIC * seniority
# MAGIC * education
# MAGIC * certifications
# MAGIC * languages
# MAGIC * skills
# MAGIC * profile_summary_en
# MAGIC
# MAGIC ### Reglas clave
# MAGIC
# MAGIC * Pasar el `VARIANT` de `ai_parse_document` directamente a `ai_extract`
# MAGIC * En `ai_extract`, usar tipos en minúscula: `string`, `integer`, `array`, `object`, `enum`
# MAGIC * No usar keywords JSON Schema
# MAGIC * Traducir a inglés solo el `profile_summary`
# MAGIC
# MAGIC ### Outputs esperados
# MAGIC
# MAGIC * `cv_parse_raw`
# MAGIC * `cv_extraction_raw`
# MAGIC * `cv_skills_exploded` como base intermedia reusable

# COMMAND ----------

# DBTITLE 1,6 Traducción y normalización
# MAGIC %md
# MAGIC ## 6. Traducción y normalización de skills
# MAGIC
# MAGIC ### Objetivo
# MAGIC Convertir skills libres y multilingües en un lenguaje común y comparable.
# MAGIC
# MAGIC ### Diseño de taxonomía
# MAGIC
# MAGIC * 68 skills canónicas
# MAGIC * 4 idiomas visibles: EN, ES, DE, FR
# MAGIC * Jerarquía L1/L2/L3
# MAGIC * Mapeo opcional a ESCO / O*NET
# MAGIC
# MAGIC ### Cascade de normalización
# MAGIC
# MAGIC 1. `exact_match` → score 1.00
# MAGIC 2. `synonym_match` → 0.85-0.98
# MAGIC 3. `embedding_similarity` con `ai_similarity` → umbral >= 0.75
# MAGIC 4. `unmatched` → propuesta a gobernanza
# MAGIC
# MAGIC ### Tabla gold de trazabilidad
# MAGIC
# MAGIC `gold_skill_normalization`
# MAGIC
# MAGIC Campos clave:
# MAGIC
# MAGIC * original_text
# MAGIC * translated_text
# MAGIC * normalized_skill
# MAGIC * canonical_skill_id
# MAGIC * method
# MAGIC * normalization_score
# MAGIC * review_status
# MAGIC
# MAGIC ### Vistas útiles
# MAGIC
# MAGIC * `v_skill_autocomplete`
# MAGIC * `v_skill_adjacency`
# MAGIC * `v_quarterly_new_skill_proposals`
# MAGIC
# MAGIC ### Valor demo
# MAGIC
# MAGIC * Resuelve sinónimos, abreviaturas y errores comunes
# MAGIC * Hace comparables perfiles de 4 idiomas
# MAGIC * Permite enseñar gobernanza del catálogo

# COMMAND ----------

# DBTITLE 1,7 Confidence score y endorsements
# MAGIC %md
# MAGIC ## 7. Confidence score y endorsements
# MAGIC
# MAGIC ### Objetivo
# MAGIC No tratar todas las skills declaradas como igual de fiables.
# MAGIC
# MAGIC ### Fuentes de señal
# MAGIC
# MAGIC * evidencia en CV
# MAGIC * self-assessment
# MAGIC * endorsement manager
# MAGIC * endorsement peer
# MAGIC * certificación
# MAGIC * recencia
# MAGIC * consistencia
# MAGIC
# MAGIC ### Fórmula
# MAGIC
# MAGIC `cv_evidence×0.20 + self_assessment×0.10 + manager_endorsement×0.25 + peer_endorsement×0.15 + certification×0.15 + recency×0.10 + consistency×0.05`
# MAGIC
# MAGIC Todo multiplicado por freshness multiplier (1.0 → 0.50).
# MAGIC
# MAGIC ### Tiers
# MAGIC
# MAGIC * Expert Verified ≥85
# MAGIC * Confident ≥70
# MAGIC * Developing ≥50
# MAGIC * Declared ≥30
# MAGIC * Unverified <30
# MAGIC
# MAGIC ### Tablas soporte
# MAGIC
# MAGIC * `skill_self_assessments`
# MAGIC * `skill_endorsements`
# MAGIC * `skill_certifications`
# MAGIC * `skill_evidence`
# MAGIC
# MAGIC ### Output Gold
# MAGIC
# MAGIC * `gold_skill_confidence`
# MAGIC * `v_employee_skill_scorecard`
# MAGIC * `v_expiring_certifications`
# MAGIC * `v_skill_discrepancies`
# MAGIC
# MAGIC ### Mensaje de negocio
# MAGIC
# MAGIC Esto convierte un inventario subjetivo en una base de decisión cuantificable.

# COMMAND ----------

# DBTITLE 1,8 Gap analysis y perfiles enriquecidos
# MAGIC %md
# MAGIC ## 8. Gap analysis y perfiles enriquecidos
# MAGIC
# MAGIC ### Diseño
# MAGIC
# MAGIC Cruzar skills del empleado con requirements por rol y con baseline de peers.
# MAGIC
# MAGIC ### Tablas clave
# MAGIC
# MAGIC * `role_skill_requirements_silver`
# MAGIC * `gold_role_peer_baseline`
# MAGIC * `gold_skill_gap`
# MAGIC * `gold_profile_staleness`
# MAGIC * `gold_employee_profile`
# MAGIC * `gold_employee_narrative`
# MAGIC
# MAGIC ### Severidades de gap
# MAGIC
# MAGIC * `critical_gap`
# MAGIC * `moderate_gap`
# MAGIC * `growth_opportunity`
# MAGIC * `strength`
# MAGIC * `superstar`
# MAGIC
# MAGIC ### Señales derivadas
# MAGIC
# MAGIC * promotion_readiness
# MAGIC * flight_risk_indicator
# MAGIC * freshness tier
# MAGIC * nudge_type
# MAGIC * urgency_score
# MAGIC
# MAGIC ### IA en el perfil
# MAGIC
# MAGIC Narrativa en castellano con resumen de:
# MAGIC
# MAGIC * fortalezas
# MAGIC * gaps prioritarios
# MAGIC * recomendaciones de desarrollo
# MAGIC * preparación para promoción
# MAGIC
# MAGIC ### Valor demo
# MAGIC
# MAGIC Permite pasar de score técnico a una conversación HR accionable.

# COMMAND ----------

# DBTITLE 1,9 Matching de vacantes
# MAGIC %md
# MAGIC ## 9. Matching de vacantes
# MAGIC
# MAGIC ### Objetivo
# MAGIC Priorizar candidatos internos con explicación multidimensional.
# MAGIC
# MAGIC ### Inputs
# MAGIC
# MAGIC * `vacancies_silver`
# MAGIC * `employee_preferences`
# MAGIC * `gold_skill_confidence`
# MAGIC * `gold_skill_gap`
# MAGIC * `gold_employee_profile`
# MAGIC
# MAGIC ### Fórmula de matching
# MAGIC
# MAGIC * exact_skill_match × 0.35
# MAGIC * adjacent_skill × 0.10
# MAGIC * learning_potential × 0.10
# MAGIC * profile_confidence × 0.15
# MAGIC * geo_mobility × 0.10
# MAGIC * work_mode × 0.05
# MAGIC * aspiration_alignment × 0.15
# MAGIC
# MAGIC ### Tiers
# MAGIC
# MAGIC * Top Match ≥80
# MAGIC * Strong Fit ≥65
# MAGIC * Potential Fit ≥50
# MAGIC * Weak Fit <50
# MAGIC
# MAGIC ### Outputs
# MAGIC
# MAGIC * `gold_internal_mobility_match`
# MAGIC * `gold_recruiting_shortlist`
# MAGIC * `v_recruiting_pipeline`
# MAGIC * `v_skill_demand_supply`
# MAGIC
# MAGIC ### Mensaje de negocio
# MAGIC
# MAGIC No solo se ordenan candidatos: se explica si encajan hoy, si podrían encajar con desarrollo, o si conviene contratar fuera.

# COMMAND ----------

# DBTITLE 1,10 Configuración de Genie Space
# MAGIC %md
# MAGIC ## 10. Configuración de Genie Space
# MAGIC
# MAGIC ### Objetivo
# MAGIC Permitir preguntas de negocio en lenguaje natural sobre datos estructurados.
# MAGIC
# MAGIC ### Tablas a incluir prioritariamente
# MAGIC
# MAGIC * `gold_employee_profile`
# MAGIC * `gold_skill_confidence`
# MAGIC * `gold_skill_gap`
# MAGIC * `gold_internal_mobility_match`
# MAGIC * `gold_recruiting_shortlist`
# MAGIC * `v_recruiting_pipeline`
# MAGIC * `v_skill_demand_supply`
# MAGIC * `skill_taxonomy_silver`
# MAGIC * `gold_skill_normalization`
# MAGIC
# MAGIC ### Instrucciones de optimización
# MAGIC
# MAGIC * definir sinónimos de negocio: skill, capability, competencia, expertise
# MAGIC * fijar métricas canónicas: confidence score, gap severity, match score
# MAGIC * añadir ejemplos de preguntas buenas
# MAGIC * restringir tablas irrelevantes para evitar ruido
# MAGIC * descripciones de columnas en castellano y orientadas a negocio
# MAGIC
# MAGIC ### Preguntas estrella
# MAGIC
# MAGIC * quién está listo para promoción
# MAGIC * shortlist por vacante
# MAGIC * qué skills faltan por departamento
# MAGIC * qué vacantes tienen pipeline crítico
# MAGIC * qué skills emergentes aparecieron este trimestre

# COMMAND ----------

# DBTITLE 1,11 Dashboards
# MAGIC %md
# MAGIC ## 11. Dashboards
# MAGIC
# MAGIC ### Set recomendado: 6 dashboards
# MAGIC
# MAGIC 1. **Adoption & Coverage**
# MAGIC 2. **Taxonomy & Normalization**
# MAGIC 3. **Confidence & Validation**
# MAGIC 4. **Gaps de Skills**
# MAGIC 5. **Recruiting**
# MAGIC 6. **Staleness**
# MAGIC
# MAGIC ### Principios visuales
# MAGIC
# MAGIC * títulos en castellano
# MAGIC * 5 visuales por dashboard
# MAGIC * KPI arriba, detalle abajo
# MAGIC * colores consistentes para severidad/tier
# MAGIC * evitar exceso de tablas
# MAGIC
# MAGIC ### Visuales clave
# MAGIC
# MAGIC * KPIs de cobertura
# MAGIC * treemap taxonomía
# MAGIC * donut de tiers de confianza
# MAGIC * heatmap rol × skill
# MAGIC * radar de match 7D
# MAGIC * lista de acciones pendientes / nudges
# MAGIC
# MAGIC ### Resultado
# MAGIC
# MAGIC Una historia ejecutiva consistente en 12-15 minutos.

# COMMAND ----------

# DBTITLE 1,12 Knowledge Assistant
# MAGIC %md
# MAGIC ## 12. Knowledge Assistant
# MAGIC
# MAGIC ### Objetivo
# MAGIC Responder preguntas sobre políticas, procesos, role profiles y FAQs con citación documental.
# MAGIC
# MAGIC ### Corpus
# MAGIC
# MAGIC 23 PDFs en `hr_documents`, incluyendo:
# MAGIC
# MAGIC * framework de skills
# MAGIC * niveles
# MAGIC * guidelines de endorsement
# MAGIC * política de movilidad interna
# MAGIC * recruiting criteria
# MAGIC * role profiles
# MAGIC * FAQs
# MAGIC
# MAGIC ### Reglas del sistema
# MAGIC
# MAGIC * responder en castellano
# MAGIC * citar siempre `[Documento: X.pdf, página Y]`
# MAGIC * no inventar políticas
# MAGIC * si no encuentra respuesta, decirlo explícitamente
# MAGIC
# MAGIC ### Valor
# MAGIC
# MAGIC Complementa Genie:
# MAGIC
# MAGIC * Genie responde el **qué** con datos estructurados
# MAGIC * Assistant responde el **cómo/por qué** con documentos y políticas

# COMMAND ----------

# DBTITLE 1,13 Blueprint de Databricks App
# MAGIC %md
# MAGIC ## 13. Blueprint de Databricks App
# MAGIC
# MAGIC ### Páginas
# MAGIC
# MAGIC 1. Home
# MAGIC 2. People
# MAGIC 3. Recruiting
# MAGIC 4. Taxonomy
# MAGIC 5. CV Explorer
# MAGIC 6. Copilot
# MAGIC
# MAGIC ### Componentes reutilizables
# MAGIC
# MAGIC * kpi_card
# MAGIC * confidence_badge
# MAGIC * skill_radar
# MAGIC * score_bar
# MAGIC * candidate_card
# MAGIC * gap_indicator
# MAGIC * chat_panel
# MAGIC * navigation
# MAGIC * data_table
# MAGIC * tree_view
# MAGIC
# MAGIC ### Servicios backend
# MAGIC
# MAGIC * `dbsql_client.py`
# MAGIC * `genie_client.py`
# MAGIC * `assistant_client.py`
# MAGIC * `ai_client.py`
# MAGIC
# MAGIC ### Look & feel
# MAGIC
# MAGIC * navy/white
# MAGIC * diseño limpio ejecutivo
# MAGIC * responsive
# MAGIC * dark mode opcional
# MAGIC
# MAGIC ### Objetivo demo
# MAGIC
# MAGIC Tener un front coherente donde convergen dashboards, búsqueda, recruiting y copilot.

# COMMAND ----------

# DBTITLE 1,14 Walkthrough completo
# MAGIC %md
# MAGIC ## 14. Walkthrough completo en castellano
# MAGIC
# MAGIC El walkthrough íntegro está en 13_demo_walkthrough_completo.
# MAGIC
# MAGIC ### Secuencia narrativa
# MAGIC
# MAGIC 1. dolor actual
# MAGIC 2. adopción básica
# MAGIC 3. taxonomía y normalización
# MAGIC 4. CV intelligence y traducción
# MAGIC 5. validación y confianza
# MAGIC 6. perfil enriquecido con IA
# MAGIC 7. matching de vacantes
# MAGIC 8. app con agentes
# MAGIC 9. cierre ejecutivo
# MAGIC
# MAGIC ### Incluye
# MAGIC
# MAGIC * opening
# MAGIC * narrativa de negocio
# MAGIC * orden exacto de pantallas
# MAGIC * preguntas exactas a Genie
# MAGIC * insight esperado en cada paso
# MAGIC * transiciones
# MAGIC * frases recomendadas
# MAGIC * cierre final
# MAGIC * versión ejecutiva de 2 minutos

# COMMAND ----------

# DBTITLE 1,15 Talk track ejecutivo
# MAGIC %md
# MAGIC ## 15. Talk track ejecutivo de 2 minutos
# MAGIC
# MAGIC ### Mensaje
# MAGIC
# MAGIC > Convertimos CVs en 4 idiomas en perfiles de skills validados con IA y los conectamos con vacantes internas con explicación completa.
# MAGIC
# MAGIC ### Secuencia
# MAGIC
# MAGIC * parseamos PDFs y extraemos skills
# MAGIC * normalizamos a una taxonomía universal
# MAGIC * asignamos confidence score explicable
# MAGIC * detectamos gaps y readiness
# MAGIC * generamos shortlist de movilidad interna
# MAGIC * respondemos preguntas con datos y políticas
# MAGIC
# MAGIC ### Impacto
# MAGIC
# MAGIC * de semanas a segundos en identificación de candidatos
# MAGIC * de autodeclaración a confianza cuantificada
# MAGIC * de dashboards pasivos a decisiones accionables
# MAGIC
# MAGIC ### Soporte
# MAGIC
# MAGIC La versión desarrollada está incluida en el walkthrough ejecutivo ya creado.

# COMMAND ----------

# DBTITLE 1,16 De demo a MVP
# MAGIC %md
# MAGIC ## 16. Próximos pasos para pasar de demo a MVP
# MAGIC
# MAGIC ### Fase 1, Harden demo
# MAGIC
# MAGIC * cerrar DDL final
# MAGIC * generar y validar datasets sintéticos
# MAGIC * construir pipelines demoables
# MAGIC * publicar dashboards
# MAGIC * preparar Genie y Assistant
# MAGIC * desplegar app con flujos principales
# MAGIC
# MAGIC ### Fase 2, MVP controlado
# MAGIC
# MAGIC * conectar 1-2 fuentes reales de HRIS/ATS/LMS
# MAGIC * definir modelo de permisos y PII
# MAGIC * calibrar confidence score con negocio
# MAGIC * validar taxonomía con comité funcional
# MAGIC * incluir feedback loop real de recruiters y managers
# MAGIC
# MAGIC ### Fase 3, Escalado
# MAGIC
# MAGIC * automatizar refrescos y observabilidad
# MAGIC * introducir scorecards por unidad organizativa
# MAGIC * ampliar memoria y personalización
# MAGIC * medir adopción, precisión, tiempo ahorrado y calidad de decisión
# MAGIC
# MAGIC ### Recomendaciones realistas
# MAGIC
# MAGIC * empezar con 2-3 roles prioritarios
# MAGIC * limitar el primer scope de skills a las críticas
# MAGIC * mantener narrativa en castellano pero modelo canónico en inglés
# MAGIC * diseñar desde el inicio trazabilidad y gobernanza
# MAGIC * no intentar cubrir todos los procesos HR en la primera iteración
# MAGIC
# MAGIC ## Siguiente uso recomendado
# MAGIC
# MAGIC Usar este notebook como índice maestro y construir/ejecutar cada notebook temático especializado en orden.