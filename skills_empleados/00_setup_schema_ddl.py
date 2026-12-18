# Databricks notebook source
# DBTITLE 1,Demo Header
# MAGIC %md
# MAGIC # 🏗️ Setup, Skills Empleados Demo
# MAGIC ## Paquete técnico: Schema, Volúmenes y Tablas DDL
# MAGIC
# MAGIC **Caso de uso**: Demo end-to-end de People Analytics & Recruiting centrada en Skills.
# MAGIC
# MAGIC **Schema**: `skills_demo.skills_empleados`
# MAGIC
# MAGIC **Casos de uso cubiertos**:
# MAGIC 1. Taxonomía Universal de Skills automatizada
# MAGIC 2. Validación y Endorsement de Skills
# MAGIC 3. Perfil Enriquecido con IA para equipos de People
# MAGIC 4. Matching de Vacantes Mejorado para equipos de Recruiting
# MAGIC
# MAGIC **Diseñado para**: Genie Spaces, Dashboards AI/BI, Knowledge Assistant, Databricks Apps

# COMMAND ----------

# DBTITLE 1,Create Schema
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- SCHEMA
# MAGIC -- ============================================================
# MAGIC -- El catálogo `skills_demo` se crea fuera de este notebook. En metastores con
# MAGIC -- Default Storage, CREATE CATALOG requiere MANAGED LOCATION explícito.
# MAGIC --DROP SCHEMA IF EXISTS skills_demo.skills_empleados CASCADE;
# MAGIC CREATE SCHEMA IF NOT EXISTS skills_demo.skills_empleados
# MAGIC COMMENT 'Demo de People Analytics y Recruiting basada en skills. Cubre taxonomía universal, validación, perfiles enriquecidos con IA y matching de vacantes.';
# MAGIC
# MAGIC USE CATALOG skills_demo;
# MAGIC USE SCHEMA skills_empleados;

# COMMAND ----------

# DBTITLE 1,Volumes Header
# MAGIC %md
# MAGIC ## 📁 Volúmenes
# MAGIC Almacenamiento de ficheros no estructurados y assets de aplicación.

# COMMAND ----------

# DBTITLE 1,Create Volumes
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- VOLÚMENES
# MAGIC -- ============================================================
# MAGIC
# MAGIC -- CVs en PDF multiidioma (EN, DE, FR, ES)
# MAGIC CREATE VOLUME IF NOT EXISTS skills_demo.skills_empleados.cvs_raw
# MAGIC COMMENT 'CVs sintéticos en PDF organizados por idioma (es/, en/, de/, fr/). Fuente primaria para extracción de skills con ai_parse_document.';
# MAGIC
# MAGIC -- Documentos de RRHH: políticas, manuales de competencias, marcos de carrera
# MAGIC CREATE VOLUME IF NOT EXISTS skills_demo.skills_empleados.hr_documents
# MAGIC COMMENT 'Documentos internos de RRHH: políticas de promoción, marcos de competencias, planes de carrera. Usados por Knowledge Assistant.';
# MAGIC
# MAGIC -- Role Profiles: descripciones de rol con skills requeridas
# MAGIC CREATE VOLUME IF NOT EXISTS skills_demo.skills_empleados.role_profiles
# MAGIC COMMENT 'Perfiles de rol en formato JSON/PDF con skills requeridas y deseables por nivel. Fuente para role_skill_requirements.';
# MAGIC
# MAGIC -- Design assets: imágenes, templates de dashboard
# MAGIC CREATE VOLUME IF NOT EXISTS skills_demo.skills_empleados.design_assets
# MAGIC COMMENT 'Assets de diseño para dashboards y presentaciones: screenshots, plantillas HTML, iconos del design system.';
# MAGIC
# MAGIC -- App assets: código frontend de la Databricks App
# MAGIC CREATE VOLUME IF NOT EXISTS skills_demo.skills_empleados.app_assets
# MAGIC COMMENT 'Código fuente y assets estáticos de la Databricks App Skills Copilot: HTML, CSS, JS, config.';

# COMMAND ----------

# DBTITLE 1,Bronze Layer Header
# MAGIC %md
# MAGIC ## 🥉 Capa Bronze, Datos crudos
# MAGIC Datos tal como llegan de las fuentes, sin transformación. Append-only con timestamp de ingesta.

# COMMAND ----------

# DBTITLE 1,Bronze Tables
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- BRONZE: cv_registry
# MAGIC -- ============================================================
# MAGIC -- Registro maestro de CVs recibidos. Un registro por fichero PDF ingestado.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.cv_registry (
# MAGIC   cv_id              STRING        NOT NULL COMMENT 'Identificador único del CV (UUID generado en ingesta)',
# MAGIC   employee_id        STRING        COMMENT 'ID del empleado propietario del CV (FK a HRIS)',
# MAGIC   file_name          STRING        NOT NULL COMMENT 'Nombre original del fichero PDF',
# MAGIC   file_path          STRING        NOT NULL COMMENT 'Ruta completa en el Volume cvs_raw',
# MAGIC   file_size_bytes    LONG          COMMENT 'Tamaño del fichero en bytes',
# MAGIC   source_language    STRING        COMMENT 'Idioma detectado del CV: es, en, de, fr',
# MAGIC   upload_source      STRING        COMMENT 'Canal de entrada: skillsbank, recruiter_upload, bulk_import',
# MAGIC   upload_timestamp   TIMESTAMP     NOT NULL COMMENT 'Fecha y hora de ingesta del fichero',
# MAGIC   processing_status  STRING        COMMENT 'Estado del procesamiento: pending, parsed, extracted, failed',
# MAGIC   _ingested_at       TIMESTAMP     COMMENT 'Timestamp técnico de inserción en bronze'
# MAGIC )
# MAGIC COMMENT 'Registro maestro de CVs. Cada fila representa un documento PDF recibido para procesamiento. Fuente de verdad para trazabilidad del pipeline de extracción.'
# MAGIC TBLPROPERTIES ('quality' = 'bronze', 'domain' = 'people', 'pii' = 'true');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- BRONZE: cv_parse_raw
# MAGIC -- ============================================================
# MAGIC -- Resultado crudo de ai_parse_document. Texto completo extraído del PDF.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.cv_parse_raw (
# MAGIC   parse_id           STRING        NOT NULL COMMENT 'ID único del resultado de parsing (UUID)',
# MAGIC   cv_id              STRING        NOT NULL COMMENT 'FK al cv_registry',
# MAGIC   raw_text           STRING        COMMENT 'Texto completo extraído del PDF por ai_parse_document',
# MAGIC   num_pages          INT           COMMENT 'Número de páginas del documento',
# MAGIC   parse_model        STRING        COMMENT 'Modelo utilizado para el parsing (ej: databricks-doc-parse-v1)',
# MAGIC   confidence_score   DOUBLE        COMMENT 'Score de confianza global del parsing (0.0 a 1.0)',
# MAGIC   detected_language  STRING        COMMENT 'Idioma detectado automáticamente en el contenido',
# MAGIC   parse_metadata     STRING        COMMENT 'Metadatos adicionales del parsing en formato JSON (secciones detectadas, formato)',
# MAGIC   parsed_at          TIMESTAMP     NOT NULL COMMENT 'Timestamp de ejecución del parsing',
# MAGIC   _ingested_at       TIMESTAMP     COMMENT 'Timestamp técnico de inserción en bronze'
# MAGIC )
# MAGIC COMMENT 'Resultado crudo del parsing de CVs con ai_parse_document. Contiene el texto completo extraído y metadatos de calidad. Una fila por CV procesado.'
# MAGIC TBLPROPERTIES ('quality' = 'bronze', 'domain' = 'people', 'pii' = 'true');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- BRONZE: cv_extraction_raw
# MAGIC -- ============================================================
# MAGIC -- Resultado crudo de la extracción estructurada (ai_extract/ai_query).
# MAGIC -- Campos extraídos del texto: skills, experiencia, educación, certificaciones.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.cv_extraction_raw (
# MAGIC   extraction_id      STRING        NOT NULL COMMENT 'ID único de la extracción (UUID)',
# MAGIC   cv_id              STRING        NOT NULL COMMENT 'FK al cv_registry',
# MAGIC   parse_id           STRING        NOT NULL COMMENT 'FK al cv_parse_raw usado como input',
# MAGIC   extracted_skills   STRING        COMMENT 'Array JSON de skills extraídas: [{name, level, context}]',
# MAGIC   extracted_experience STRING      COMMENT 'Array JSON de experiencia laboral: [{company, role, years, description}]',
# MAGIC   extracted_education STRING       COMMENT 'Array JSON de formación: [{institution, degree, field, year}]',
# MAGIC   extracted_certifications STRING  COMMENT 'Array JSON de certificaciones: [{name, issuer, year, valid_until}]',
# MAGIC   extracted_languages STRING       COMMENT 'Array JSON de idiomas: [{language, level}]',
# MAGIC   extraction_model   STRING        COMMENT 'Modelo LLM usado para la extracción',
# MAGIC   extraction_prompt_version STRING COMMENT 'Versión del prompt de extracción utilizado',
# MAGIC   extracted_at       TIMESTAMP     NOT NULL COMMENT 'Timestamp de ejecución de la extracción',
# MAGIC   _ingested_at       TIMESTAMP     COMMENT 'Timestamp técnico de inserción en bronze'
# MAGIC )
# MAGIC COMMENT 'Resultado crudo de la extracción estructurada de CVs mediante LLM. Contiene skills, experiencia, educación y certificaciones en formato JSON. Una fila por CV extraído.'
# MAGIC TBLPROPERTIES ('quality' = 'bronze', 'domain' = 'people', 'pii' = 'true');

# COMMAND ----------

# DBTITLE 1,Silver Layer Header
# MAGIC %md
# MAGIC ## 🥈 Capa Silver, Datos limpios y normalizados
# MAGIC Datos transformados, tipados y enriquecidos. Listos para cruce y análisis.

# COMMAND ----------

# DBTITLE 1,Silver Tables - Taxonomy and Synonyms
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- SILVER: skill_taxonomy_silver
# MAGIC -- ============================================================
# MAGIC -- Taxonomía universal de skills. Catálogo maestro jerárquico.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.skill_taxonomy_silver (
# MAGIC   skill_canonical_id STRING        NOT NULL COMMENT 'Identificador canónico único de la skill (ej: SKILL-0042)',
# MAGIC   skill_name_en      STRING        NOT NULL COMMENT 'Nombre canónico en inglés (referencia principal)',
# MAGIC   skill_name_es      STRING        COMMENT 'Nombre en castellano',
# MAGIC   skill_name_de      STRING        COMMENT 'Nombre en alemán',
# MAGIC   skill_name_fr      STRING        COMMENT 'Nombre en francés',
# MAGIC   category_l1        STRING        NOT NULL COMMENT 'Categoría nivel 1: Technology, Business, Leadership, Language, Domain',
# MAGIC   category_l2        STRING        COMMENT 'Categoría nivel 2 (ej: Cloud Computing, Project Management)',
# MAGIC   category_l3        STRING        COMMENT 'Categoría nivel 3 más específica (ej: Container Orchestration)',
# MAGIC   esco_uri           STRING        COMMENT 'URI de la skill en la taxonomía ESCO europea (si aplica)',
# MAGIC   onet_code          STRING        COMMENT 'Código O*NET de la skill (si aplica)',
# MAGIC   is_technical       BOOLEAN       COMMENT 'Si la skill es técnica (true) o soft/transversal (false)',
# MAGIC   is_emerging        BOOLEAN       COMMENT 'Si la skill está marcada como emergente/trending',
# MAGIC   skill_description  STRING        COMMENT 'Descripción breve de la skill y su alcance',
# MAGIC   frequency_in_org   INT           COMMENT 'Número de empleados que poseen esta skill en la organización',
# MAGIC   created_at         TIMESTAMP     COMMENT 'Fecha de alta en la taxonomía',
# MAGIC   updated_at         TIMESTAMP     COMMENT 'Última actualización'
# MAGIC )
# MAGIC COMMENT 'Taxonomía universal de skills de la organización. Catálogo maestro jerárquico con nombres multiidioma, clasificación ESCO/O*NET y categorización interna. Base para toda normalización.'
# MAGIC TBLPROPERTIES ('quality' = 'silver', 'domain' = 'people', 'pii' = 'false');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- SILVER: skill_synonyms_silver
# MAGIC -- ============================================================
# MAGIC -- Tabla de sinónimos y variantes para deduplicación semántica.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.skill_synonyms_silver (
# MAGIC   synonym_id         STRING        NOT NULL COMMENT 'ID único del sinónimo (UUID)',
# MAGIC   skill_canonical_id STRING        NOT NULL COMMENT 'FK a skill_taxonomy_silver (skill canónica destino)',
# MAGIC   synonym_text       STRING        NOT NULL COMMENT 'Texto del sinónimo o variante (ej: K8s, Kube, Container Orchestration)',
# MAGIC   synonym_language   STRING        COMMENT 'Idioma del sinónimo: es, en, de, fr, multi',
# MAGIC   synonym_type       STRING        COMMENT 'Tipo: abbreviation, alternate_name, brand_name, misspelling, translation',
# MAGIC   similarity_score   DOUBLE        COMMENT 'Score de similitud semántica con el nombre canónico (0.0 a 1.0)',
# MAGIC   source             STRING        COMMENT 'Origen del sinónimo: manual, ai_detected, esco_mapping, cv_extraction',
# MAGIC   is_approved        BOOLEAN       COMMENT 'Si el sinónimo ha sido aprobado por un curator',
# MAGIC   created_at         TIMESTAMP     COMMENT 'Fecha de detección/creación'
# MAGIC )
# MAGIC COMMENT 'Sinónimos y variantes de skills para deduplicación semántica multiidioma. Permite mapear K8s a Kubernetes, Apprentissage automatique a Machine Learning, etc.'
# MAGIC TBLPROPERTIES ('quality' = 'silver', 'domain' = 'people', 'pii' = 'false');

# COMMAND ----------

# DBTITLE 1,Silver Tables - Roles and Vacancies
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- SILVER: role_skill_requirements_silver
# MAGIC -- ============================================================
# MAGIC -- Skills requeridas y deseables por cada rol/puesto de la organización.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.role_skill_requirements_silver (
# MAGIC   requirement_id     STRING        NOT NULL COMMENT 'ID único del requisito (UUID)',
# MAGIC   role_id            STRING        NOT NULL COMMENT 'Identificador del rol (ej: ROLE-CloudArch-IC4)',
# MAGIC   role_title         STRING        NOT NULL COMMENT 'Título del rol (ej: Senior Cloud Architect)',
# MAGIC   job_level          STRING        COMMENT 'Nivel del rol: IC1-IC5, M1-M4, D1-D3',
# MAGIC   department         STRING        COMMENT 'Departamento al que pertenece el rol',
# MAGIC   skill_canonical_id STRING        NOT NULL COMMENT 'FK a skill_taxonomy_silver',
# MAGIC   requirement_type   STRING        NOT NULL COMMENT 'Tipo de requisito: required, desired, nice_to_have',
# MAGIC   minimum_level      STRING        COMMENT 'Nivel mínimo esperado: beginner, intermediate, advanced, expert',
# MAGIC   weight             DOUBLE        COMMENT 'Peso de la skill en el matching (0.0 a 1.0). Skills core pesan más.',
# MAGIC   created_at         TIMESTAMP     COMMENT 'Fecha de creación del requisito',
# MAGIC   updated_at         TIMESTAMP     COMMENT 'Última actualización'
# MAGIC )
# MAGIC COMMENT 'Requisitos de skills por rol. Define qué skills (y a qué nivel) se necesitan para cada puesto. Fuente para gap analysis y matching de vacantes.'
# MAGIC TBLPROPERTIES ('quality' = 'silver', 'domain' = 'people', 'pii' = 'false');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- SILVER: vacancies_silver
# MAGIC -- ============================================================
# MAGIC -- Vacantes activas con skills requeridas extraídas y normalizadas.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.vacancies_silver (
# MAGIC   vacancy_id         STRING        NOT NULL COMMENT 'Identificador único de la vacante',
# MAGIC   vacancy_title      STRING        NOT NULL COMMENT 'Título de la posición abierta',
# MAGIC   department         STRING        COMMENT 'Departamento que solicita la posición',
# MAGIC   business_unit      STRING        COMMENT 'Unidad de negocio',
# MAGIC   hiring_manager_id  STRING        COMMENT 'ID del manager que abre la vacante',
# MAGIC   location_country   STRING        COMMENT 'País de la vacante',
# MAGIC   location_city      STRING        COMMENT 'Ciudad de la vacante',
# MAGIC   job_level          STRING        COMMENT 'Nivel de la posición: IC1-IC5, M1-M4, D1-D3',
# MAGIC   employment_type    STRING        COMMENT 'Tipo: full_time, part_time, contract, intern',
# MAGIC   description_raw    STRING        COMMENT 'Descripción original de la vacante (texto libre)',
# MAGIC   skills_required    ARRAY<STRING> COMMENT 'Array de skill_canonical_ids requeridos (extraídos por IA)',
# MAGIC   skills_desired     ARRAY<STRING> COMMENT 'Array de skill_canonical_ids deseables (extraídos por IA)',
# MAGIC   min_experience_years DOUBLE      COMMENT 'Experiencia mínima requerida en años',
# MAGIC   publication_date   DATE          COMMENT 'Fecha de publicación de la vacante',
# MAGIC   closing_date       DATE          COMMENT 'Fecha límite para aplicar',
# MAGIC   status             STRING        COMMENT 'Estado: open, in_review, filled, cancelled',
# MAGIC   priority           STRING        COMMENT 'Prioridad: critical, high, normal, low',
# MAGIC   updated_at         TIMESTAMP     COMMENT 'Última actualización'
# MAGIC )
# MAGIC COMMENT 'Vacantes activas de la organización con skills requeridas extraídas y normalizadas contra la taxonomía. Base para el matching de candidatos internos.'
# MAGIC TBLPROPERTIES ('quality' = 'silver', 'domain' = 'recruiting', 'pii' = 'false');

# COMMAND ----------

# DBTITLE 1,Gold Layer Header
# MAGIC %md
# MAGIC ## 🥇 Capa Gold, Modelos analíticos para consumo
# MAGIC Vistas y tablas optimizadas para dashboards, Genie y la App. Semántica de negocio clara.

# COMMAND ----------

# DBTITLE 1,Gold Tables - Profile and Confidence
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD: gold_employee_profile
# MAGIC -- ============================================================
# MAGIC -- Perfil 360 del empleado listo para consumo por People/HRBP.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.gold_employee_profile (
# MAGIC   employee_id            STRING    NOT NULL COMMENT 'Identificador único del empleado',
# MAGIC   full_name              STRING    NOT NULL COMMENT 'Nombre completo',
# MAGIC   department             STRING    COMMENT 'Departamento actual',
# MAGIC   business_unit          STRING    COMMENT 'Unidad de negocio',
# MAGIC   job_title              STRING    COMMENT 'Puesto actual',
# MAGIC   job_level              STRING    COMMENT 'Nivel: IC1-IC5, M1-M4, D1-D3',
# MAGIC   location               STRING    COMMENT 'Ubicación (ciudad, país)',
# MAGIC   hire_date              DATE      COMMENT 'Fecha de incorporación',
# MAGIC   tenure_years           DOUBLE    COMMENT 'Antigüedad en la empresa (años)',
# MAGIC   total_skills_count     INT       COMMENT 'Número total de skills identificadas',
# MAGIC   verified_skills_count  INT       COMMENT 'Número de skills verificadas (con endorsement o certificación)',
# MAGIC   top_skills             ARRAY<STRING> COMMENT 'Top 5 skills del empleado por confidence score',
# MAGIC   skill_categories       ARRAY<STRING> COMMENT 'Categorías L1 distintas de sus skills',
# MAGIC   profile_completeness   DOUBLE    COMMENT 'Porcentaje de completitud del perfil (0-100)',
# MAGIC   ai_summary             STRING    COMMENT 'Resumen ejecutivo del perfil generado por IA, en castellano',
# MAGIC   last_skill_update      DATE      COMMENT 'Fecha de la última actualización de skills',
# MAGIC   flight_risk_indicator  STRING    COMMENT 'Indicador de riesgo de rotación: low, medium, high (basado en staleness + mercado)',
# MAGIC   updated_at             TIMESTAMP COMMENT 'Última actualización del perfil gold'
# MAGIC )
# MAGIC COMMENT 'Perfil 360 consolidado por empleado para consumo de equipos de People y HRBP. Incluye métricas de completitud, top skills y resumen IA. Optimizado para dashboard y Genie.'
# MAGIC TBLPROPERTIES ('quality' = 'gold', 'domain' = 'people', 'pii' = 'true');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- GOLD: gold_skill_confidence
# MAGIC -- ============================================================
# MAGIC -- Score de confianza compuesto por skill y empleado.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.gold_skill_confidence (
# MAGIC   employee_id            STRING    NOT NULL COMMENT 'FK al empleado',
# MAGIC   skill_canonical_id     STRING    NOT NULL COMMENT 'FK a la skill en la taxonomía',
# MAGIC   skill_name_en          STRING    COMMENT 'Nombre canónico de la skill (inglés)',
# MAGIC   skill_name_es          STRING    COMMENT 'Nombre de la skill (castellano)',
# MAGIC   category_l1            STRING    COMMENT 'Categoría principal de la skill',
# MAGIC   declared_level         STRING    COMMENT 'Nivel auto-declarado por el empleado',
# MAGIC   assessed_level         STRING    COMMENT 'Nivel resultante tras validación multi-fuente',
# MAGIC   confidence_score       DOUBLE    NOT NULL COMMENT 'Score de confianza compuesto (0.0-1.0): (cv x 0.25 + skillsbank x 0.20 + endorsement x 0.35 + certification x 0.20)',
# MAGIC   cv_evidence            BOOLEAN   COMMENT 'Si la skill fue detectada en el CV',
# MAGIC   skillsbank_declared    BOOLEAN   COMMENT 'Si la skill fue declarada en Skillsbank',
# MAGIC   endorsement_count      INT       COMMENT 'Número de endorsements recibidos',
# MAGIC   has_certification      BOOLEAN   COMMENT 'Si existe certificación que avala la skill',
# MAGIC   confidence_tier        STRING    COMMENT 'Tier de confianza: unverified (<0.3), partial (0.3-0.6), verified (0.6-0.8), certified (>0.8)',
# MAGIC   last_endorsement_date  DATE      COMMENT 'Fecha del último endorsement recibido',
# MAGIC   updated_at             TIMESTAMP COMMENT 'Última actualización del score'
# MAGIC )
# MAGIC COMMENT 'Score de confianza compuesto para cada combinación empleado-skill. Combina evidencia de CV, Skillsbank, endorsements y certificaciones. Clave para validación y priorización de desarrollo.'
# MAGIC TBLPROPERTIES ('quality' = 'gold', 'domain' = 'people', 'pii' = 'false');

# COMMAND ----------

# DBTITLE 1,Gold Tables - Gap and Normalization
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD: gold_skill_gap
# MAGIC -- ============================================================
# MAGIC -- Gap analysis: skills requeridas por el rol vs skills actuales del empleado.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.gold_skill_gap (
# MAGIC   employee_id            STRING    NOT NULL COMMENT 'FK al empleado',
# MAGIC   role_id                STRING    NOT NULL COMMENT 'FK al rol actual o rol objetivo',
# MAGIC   role_title             STRING    COMMENT 'Título del rol',
# MAGIC   skill_canonical_id     STRING    NOT NULL COMMENT 'FK a la skill',
# MAGIC   skill_name_es          STRING    COMMENT 'Nombre de la skill en castellano',
# MAGIC   requirement_type       STRING    COMMENT 'Tipo de requisito: required, desired, nice_to_have',
# MAGIC   required_level         STRING    COMMENT 'Nivel requerido para el rol',
# MAGIC   current_level          STRING    COMMENT 'Nivel actual del empleado (null si no tiene la skill)',
# MAGIC   gap_severity           STRING    NOT NULL COMMENT 'Severidad del gap: none, minor (1 nivel), moderate (2 niveles), critical (no tiene la skill)',
# MAGIC   gap_numeric            INT       COMMENT 'Gap numérico: 0=cubierto, 1=minor, 2=moderate, 3=critical',
# MAGIC   recommended_action     STRING    COMMENT 'Acción recomendada: training, certification, mentoring, project_assignment, none',
# MAGIC   priority_score         DOUBLE    COMMENT 'Prioridad de cierre del gap (0-1): combina weight del requisito x severidad',
# MAGIC   updated_at             TIMESTAMP COMMENT 'Última actualización'
# MAGIC )
# MAGIC COMMENT 'Gap analysis de skills por empleado vs su rol actual o rol objetivo. Identifica brechas de competencias con severidad y recomendaciones de acción. Base para planes de desarrollo individual.'
# MAGIC TBLPROPERTIES ('quality' = 'gold', 'domain' = 'people', 'pii' = 'false');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- GOLD: gold_skill_normalization
# MAGIC -- ============================================================
# MAGIC -- Log de normalización: trazabilidad de cómo cada skill cruda se mapeó a la taxonomía.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.gold_skill_normalization (
# MAGIC   normalization_id       STRING    NOT NULL COMMENT 'ID único del evento de normalización',
# MAGIC   original_text          STRING    NOT NULL COMMENT 'Texto original de la skill tal como apareció en la fuente',
# MAGIC   original_language      STRING    COMMENT 'Idioma original detectado',
# MAGIC   translated_text        STRING    COMMENT 'Texto traducido al inglés (si el original no era EN)',
# MAGIC   skill_canonical_id     STRING    COMMENT 'FK a skill_taxonomy_silver (resultado de la normalización)',
# MAGIC   skill_name_en          STRING    COMMENT 'Nombre canónico asignado',
# MAGIC   normalization_method   STRING    COMMENT 'Método usado: exact_match, synonym_match, embedding_similarity, llm_classification, manual',
# MAGIC   similarity_score       DOUBLE    COMMENT 'Score de similitud con el canónico (0.0-1.0)',
# MAGIC   matched_synonym_id     STRING    COMMENT 'FK a skill_synonyms_silver si se usó un sinónimo',
# MAGIC   is_new_skill           BOOLEAN   COMMENT 'Si la skill no existía en la taxonomía y se propuso como nueva',
# MAGIC   requires_review        BOOLEAN   COMMENT 'Si la normalización requiere revisión humana (baja confianza)',
# MAGIC   source_cv_id           STRING    COMMENT 'FK al CV de origen (si aplica)',
# MAGIC   source_employee_id     STRING    COMMENT 'FK al empleado de origen',
# MAGIC   normalized_at          TIMESTAMP COMMENT 'Timestamp de la normalización'
# MAGIC )
# MAGIC COMMENT 'Log de trazabilidad de normalización de skills. Documenta cómo cada skill cruda (en cualquier idioma) fue mapeada a la taxonomía canónica. Clave para auditoría y mejora continua del proceso.'
# MAGIC TBLPROPERTIES ('quality' = 'gold', 'domain' = 'people', 'pii' = 'false');

# COMMAND ----------

# DBTITLE 1,Gold Tables - Mobility Match and Staleness
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- GOLD: gold_internal_mobility_match
# MAGIC -- ============================================================
# MAGIC -- Matching de empleados a vacantes internas con score y explicabilidad.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.gold_internal_mobility_match (
# MAGIC   match_id               STRING    NOT NULL COMMENT 'ID único del match (UUID)',
# MAGIC   vacancy_id             STRING    NOT NULL COMMENT 'FK a la vacante',
# MAGIC   vacancy_title          STRING    COMMENT 'Título de la vacante',
# MAGIC   employee_id            STRING    NOT NULL COMMENT 'FK al candidato interno',
# MAGIC   employee_name          STRING    COMMENT 'Nombre del candidato',
# MAGIC   current_department     STRING    COMMENT 'Departamento actual del candidato',
# MAGIC   current_job_title      STRING    COMMENT 'Puesto actual del candidato',
# MAGIC   overall_fit_score      DOUBLE    NOT NULL COMMENT 'Score global de fit (0.0-1.0): promedio ponderado de skills match + experience + potential',
# MAGIC   skills_match_pct       DOUBLE    COMMENT 'Porcentaje de skills requeridas cubiertas (0-100)',
# MAGIC   skills_matched         ARRAY<STRING> COMMENT 'Lista de skills que el candidato cumple',
# MAGIC   skills_gap             ARRAY<STRING> COMMENT 'Lista de skills requeridas que le faltan o están por debajo del nivel',
# MAGIC   skills_bonus           ARRAY<STRING> COMMENT 'Skills del candidato que son deseables pero no requeridas',
# MAGIC   experience_fit_score   DOUBLE    COMMENT 'Score de ajuste por experiencia (0.0-1.0)',
# MAGIC   location_match         BOOLEAN   COMMENT 'Si la ubicación del candidato coincide con la vacante',
# MAGIC   ai_explanation         STRING    COMMENT 'Explicación en lenguaje natural del match generada por IA (castellano)',
# MAGIC   recommended_development STRING   COMMENT 'Plan de desarrollo sugerido si hay gaps menores',
# MAGIC   rank_position          INT       COMMENT 'Posición en el ranking de candidatos para esta vacante',
# MAGIC   computed_at            TIMESTAMP COMMENT 'Timestamp del cálculo del match'
# MAGIC )
# MAGIC COMMENT 'Matching de candidatos internos a vacantes con score de fit explicable. Ranking de los mejores candidatos por vacante con detalle de skills cubiertas, gaps y recomendaciones. Tabla principal para Recruiting.'
# MAGIC TBLPROPERTIES ('quality' = 'gold', 'domain' = 'recruiting', 'pii' = 'true');
# MAGIC
# MAGIC -- ============================================================
# MAGIC -- GOLD: gold_profile_staleness
# MAGIC -- ============================================================
# MAGIC -- Monitorización de frescura de perfiles para People Ops.
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.gold_profile_staleness (
# MAGIC   employee_id            STRING    NOT NULL COMMENT 'FK al empleado',
# MAGIC   full_name              STRING    COMMENT 'Nombre del empleado',
# MAGIC   department             STRING    COMMENT 'Departamento',
# MAGIC   last_cv_upload_date    DATE      COMMENT 'Fecha del último CV subido',
# MAGIC   last_skillsbank_update DATE      COMMENT 'Fecha de última actualización en Skillsbank',
# MAGIC   last_endorsement_date  DATE      COMMENT 'Fecha del último endorsement recibido',
# MAGIC   last_any_activity_date DATE      COMMENT 'Fecha de cualquier última actividad de skills',
# MAGIC   days_since_last_update INT       COMMENT 'Días desde la última actualización de cualquier fuente',
# MAGIC   staleness_tier         STRING    NOT NULL COMMENT 'Nivel de obsolescencia: fresh (<90 días), aging (90-180), stale (180-365), critical (>365)',
# MAGIC   profile_completeness   DOUBLE    COMMENT 'Completitud del perfil (0-100)',
# MAGIC   has_verified_skills    BOOLEAN   COMMENT 'Si tiene al menos una skill verificada',
# MAGIC   recommended_action     STRING    COMMENT 'Acción sugerida: none, remind_update, schedule_review, manager_escalation',
# MAGIC   computed_at            TIMESTAMP COMMENT 'Timestamp del cálculo'
# MAGIC )
# MAGIC COMMENT 'Monitorización de frescura y obsolescencia de perfiles de skills. Permite a People Ops identificar perfiles desactualizados y priorizar campañas de actualización. Métrica clave de adopción.'
# MAGIC TBLPROPERTIES ('quality' = 'gold', 'domain' = 'people', 'pii' = 'true');

# COMMAND ----------

# DBTITLE 1,Verification Header
# MAGIC %md
# MAGIC ## ✅ Verificación
# MAGIC Listado de objetos creados en el schema.

# COMMAND ----------

# DBTITLE 1,Verify Tables
# MAGIC %sql
# MAGIC -- Verificar tablas creadas
# MAGIC SHOW TABLES IN skills_demo.skills_empleados;

# COMMAND ----------

# DBTITLE 1,Verify Volumes
# MAGIC %sql
# MAGIC -- Verificar volúmenes creados
# MAGIC SHOW VOLUMES IN skills_demo.skills_empleados;

# COMMAND ----------

# DBTITLE 1,Next Steps
# MAGIC %md
# MAGIC ## ➡️ Siguientes pasos
# MAGIC
# MAGIC | Fase | Notebook | Descripción |
# MAGIC |------|----------|-------------|
# MAGIC | F0b | `01_generate_synthetic_data` | Generar CVs sintéticos multiidioma y datos de empleados |
# MAGIC | F2 | `03_ai_extraction_normalization` | Parsing, traducción y normalización con AI Functions |
# MAGIC | F3 | `04_gold_layer_aggregations` | Cálculo de scores, gaps y matching |
# MAGIC | F4 | `05_genie_space_setup` | Configuración del Genie Space para Recruiting |
# MAGIC | F6 | `07_app_deployment` | Databricks App Skills Copilot |