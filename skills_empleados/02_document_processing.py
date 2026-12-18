# Databricks notebook source
# DBTITLE 1,Architecture Overview
# MAGIC %md
# MAGIC # 📄 Document Processing Pipeline, CV Parsing & Extraction
# MAGIC
# MAGIC ## Arquitectura de Procesamiento
# MAGIC
# MAGIC ```
# MAGIC /Volumes/.../cvs_raw/{lang}/*.pdf
# MAGIC         │
# MAGIC         ▼
# MAGIC ┌───────────────────────────────────────────────────────┐
# MAGIC │  PASO 1: ai_parse_document (v2.0)                     │
# MAGIC │  PDF bytes → VARIANT (elements, pages, metadata)      │
# MAGIC │  Output: cv_parse_raw                                 │
# MAGIC └───────────────────────────────────────────────────────┘
# MAGIC         │
# MAGIC         ▼
# MAGIC ┌───────────────────────────────────────────────────────┐
# MAGIC │  PASO 2: ai_extract (v2.0, typed schema)               │
# MAGIC │  VARIANT → JSON estructurado (17 campos)              │
# MAGIC │  Output: cv_extraction_raw                            │
# MAGIC └───────────────────────────────────────────────────────┘
# MAGIC         │
# MAGIC         ▼
# MAGIC ┌───────────────────────────────────────────────────────┐
# MAGIC │  PASO 3: Flatten & Quality Check                      │
# MAGIC │  JSON exploded → columnas tipadas + scores            │
# MAGIC │  Output: cv_extracted_fields (staging for silver)     │
# MAGIC └───────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC ## Trazabilidad
# MAGIC - `cv_registry.cv_id` → `cv_parse_raw.cv_id` → `cv_extraction_raw.cv_id`
# MAGIC - Cada paso conserva el `cv_id` como FK y añade su propio UUID
# MAGIC - Timestamps de procesamiento en cada capa para auditoria
# MAGIC
# MAGIC ## Modelo LLM utilizado
# MAGIC - Parsing: `ai_parse_document` (modelo interno de Databricks, doc-intelligence)
# MAGIC - Extraction: `ai_extract` v2.0 con schema tipado (modelo foundation interno)

# COMMAND ----------

# DBTITLE 1,Set Context
# MAGIC %sql
# MAGIC USE CATALOG skills_demo;
# MAGIC USE SCHEMA skills_empleados;

# COMMAND ----------

# DBTITLE 1,Step 1 Header
# MAGIC %md
# MAGIC ## Paso 1: Parsing de PDFs con `ai_parse_document`
# MAGIC
# MAGIC Lee los ficheros binarios del Volume y extrae contenido estructurado (texto, tablas, secciones).
# MAGIC
# MAGIC **Input**: PDF bytes desde `READ_FILES`
# MAGIC **Output**: VARIANT con `document.elements` (texto por bloques), `document.pages`, `metadata`

# COMMAND ----------

# DBTITLE 1,Step 1 - Parse PDFs
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PASO 1: PARSING DE CVs CON ai_parse_document
# MAGIC -- ============================================================
# MAGIC -- Parsea TODOS los PDFs del Volume y almacena el resultado crudo.
# MAGIC -- Usamos ai_parse_document v2.0 sobre los bytes binarios.
# MAGIC -- Procesamos en batch por idioma para mejor trazabilidad.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.cv_parse_raw AS
# MAGIC
# MAGIC WITH raw_files AS (
# MAGIC   SELECT
# MAGIC     path,
# MAGIC     content,
# MAGIC     -- Extraer metadata del path
# MAGIC     regexp_extract(path, '/cvs_raw/([a-z]{2})/', 1) AS source_language,
# MAGIC     regexp_extract(path, '/([^/]+)\\.pdf$', 1) AS file_stem
# MAGIC   FROM READ_FILES(
# MAGIC     '/Volumes/skills_demo/skills_empleados/cvs_raw/',
# MAGIC     format => 'binaryFile',
# MAGIC     pathGlobFilter => '*.pdf',
# MAGIC     recursiveFileLookup => true
# MAGIC   )
# MAGIC ),
# MAGIC
# MAGIC parsed AS (
# MAGIC   SELECT
# MAGIC     path,
# MAGIC     source_language,
# MAGIC     file_stem,
# MAGIC     length(content) AS file_size_bytes,
# MAGIC     ai_parse_document(content, MAP('version', '2.0')) AS parsed_result
# MAGIC   FROM raw_files
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   -- IDs y trazabilidad
# MAGIC   uuid() AS parse_id,
# MAGIC   r.cv_id,
# MAGIC   p.path AS file_path,
# MAGIC   p.source_language,
# MAGIC   
# MAGIC   -- Texto completo concatenado de todos los elementos
# MAGIC   concat_ws('\n\n',
# MAGIC     transform(
# MAGIC       try_cast(p.parsed_result:document:elements AS ARRAY<VARIANT>),
# MAGIC       el -> try_cast(el:content AS STRING)
# MAGIC     )
# MAGIC   ) AS raw_text,
# MAGIC   
# MAGIC   -- Metadata de parsing
# MAGIC   try_cast(p.parsed_result:document:pages AS VARIANT) AS pages_metadata,
# MAGIC   size(try_cast(p.parsed_result:document:pages AS ARRAY<VARIANT>)) AS num_pages,
# MAGIC   try_cast(p.parsed_result:metadata AS VARIANT) AS parse_metadata_json,
# MAGIC   
# MAGIC   -- El VARIANT completo para downstream extraction
# MAGIC   p.parsed_result AS parsed_variant,
# MAGIC   
# MAGIC   -- Quality check
# MAGIC   CASE 
# MAGIC     WHEN try_cast(p.parsed_result:error_status AS STRING) IS NOT NULL THEN 'failed'
# MAGIC     ELSE 'success'
# MAGIC   END AS parse_status,
# MAGIC   try_cast(p.parsed_result:error_status AS STRING) AS error_message,
# MAGIC   
# MAGIC   -- Modelo y timestamps
# MAGIC   'ai_parse_document_v2' AS parse_model,
# MAGIC   p.file_size_bytes,
# MAGIC   current_timestamp() AS parsed_at,
# MAGIC   current_timestamp() AS _ingested_at
# MAGIC
# MAGIC FROM parsed p
# MAGIC -- Join con cv_registry para obtener cv_id
# MAGIC LEFT JOIN skills_demo.skills_empleados.cv_registry r
# MAGIC   ON p.path LIKE '%' || r.file_name;

# COMMAND ----------

# DBTITLE 1,Step 1 - Verify Parsing Results
# MAGIC %sql
# MAGIC -- Verificar resultado del parsing
# MAGIC SELECT 
# MAGIC   parse_status,
# MAGIC   source_language,
# MAGIC   COUNT(*) AS num_docs,
# MAGIC   AVG(num_pages) AS avg_pages,
# MAGIC   AVG(LENGTH(raw_text)) AS avg_text_length,
# MAGIC   AVG(file_size_bytes) AS avg_file_size
# MAGIC FROM skills_demo.skills_empleados.cv_parse_raw
# MAGIC GROUP BY parse_status, source_language
# MAGIC ORDER BY parse_status, source_language;

# COMMAND ----------

# DBTITLE 1,Step 2 Header
# MAGIC %md
# MAGIC ## Paso 2: Extraction Estructurada con `ai_extract`
# MAGIC
# MAGIC A partir del VARIANT parseado, extraemos 17 campos estructurados del CV usando un schema tipado.
# MAGIC
# MAGIC **Input**: `parsed_variant` (VARIANT de ai_parse_document)
# MAGIC **Output**: JSON con campos tipados: identidad, skills, experiencia, educacion, aspiraciones
# MAGIC
# MAGIC ### Schema de Extraction
# MAGIC
# MAGIC | Campo | Tipo | Descripcion |
# MAGIC |-------|------|-------------|
# MAGIC | candidate_name | string | Nombre completo |
# MAGIC | current_title | string | Puesto actual |
# MAGIC | current_company | string | Empresa actual |
# MAGIC | city | string | Ciudad de residencia |
# MAGIC | country | string | Pais (ISO alpha-2) |
# MAGIC | email | string | Email de contacto |
# MAGIC | phone | string | Telefono |
# MAGIC | years_experience | integer | Anos totales de experiencia |
# MAGIC | languages | array[object] | Idiomas con nivel CEFR |
# MAGIC | education | array[object] | Formacion academica |
# MAGIC | certifications | array[object] | Certificaciones profesionales |
# MAGIC | skills_raw | array[object] | Skills tal como aparecen en el CV |
# MAGIC | recent_roles | array[object] | Ultimas posiciones laborales |
# MAGIC | target_roles | string | Roles objetivo / aspiraciones |
# MAGIC | mobility_preference | enum | Disponibilidad de reubicacion |
# MAGIC | work_mode_preference | enum | Modalidad: onsite/hybrid/remote |
# MAGIC | profile_summary | string | Resumen profesional |

# COMMAND ----------

# DBTITLE 1,Step 2 - Extract Structured Fields
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PASO 2: EXTRACTION ESTRUCTURADA CON ai_extract
# MAGIC -- ============================================================
# MAGIC -- Extrae 17 campos tipados directamente del VARIANT parseado.
# MAGIC -- ai_extract v2.0 acepta VARIANT como input (no necesita flatten).
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.cv_extraction_raw AS
# MAGIC
# MAGIC SELECT
# MAGIC   uuid() AS extraction_id,
# MAGIC   parse_id,
# MAGIC   cv_id,
# MAGIC   source_language,
# MAGIC   file_path,
# MAGIC   
# MAGIC   -- Extraction estructurada
# MAGIC   ai_extract(
# MAGIC     parsed_variant,
# MAGIC     '{
# MAGIC       "candidate_name": {
# MAGIC         "type": "string",
# MAGIC         "description": "Full name of the candidate as it appears on the CV"
# MAGIC       },
# MAGIC       "current_title": {
# MAGIC         "type": "string",
# MAGIC         "description": "Current or most recent job title"
# MAGIC       },
# MAGIC       "current_company": {
# MAGIC         "type": "string",
# MAGIC         "description": "Current or most recent employer"
# MAGIC       },
# MAGIC       "city": {
# MAGIC         "type": "string",
# MAGIC         "description": "City of residence or work location"
# MAGIC       },
# MAGIC       "country": {
# MAGIC         "type": "string",
# MAGIC         "description": "Country as ISO 3166-1 alpha-2 code (e.g. ES, DE, FR, GB)"
# MAGIC       },
# MAGIC       "email": {
# MAGIC         "type": "string",
# MAGIC         "description": "Contact email address"
# MAGIC       },
# MAGIC       "phone": {
# MAGIC         "type": "string",
# MAGIC         "description": "Phone number including country code"
# MAGIC       },
# MAGIC       "years_experience": {
# MAGIC         "type": "integer",
# MAGIC         "description": "Total years of professional experience, estimated from work history"
# MAGIC       },
# MAGIC       "languages": {
# MAGIC         "type": "array",
# MAGIC         "description": "Languages spoken with proficiency level",
# MAGIC         "items": {
# MAGIC           "type": "object",
# MAGIC           "properties": {
# MAGIC             "language": {"type": "string", "description": "Language name in English"},
# MAGIC             "level": {"type": "string", "description": "CEFR level: A1, A2, B1, B2, C1, C2, or native"}
# MAGIC           }
# MAGIC         }
# MAGIC       },
# MAGIC       "education": {
# MAGIC         "type": "array",
# MAGIC         "description": "Academic qualifications",
# MAGIC         "items": {
# MAGIC           "type": "object",
# MAGIC           "properties": {
# MAGIC             "institution": {"type": "string"},
# MAGIC             "degree": {"type": "string", "description": "Degree type: BSc, MSc, MBA, PhD, etc."},
# MAGIC             "field": {"type": "string", "description": "Field of study"},
# MAGIC             "year": {"type": "integer", "description": "Graduation year"}
# MAGIC           }
# MAGIC         }
# MAGIC       },
# MAGIC       "certifications": {
# MAGIC         "type": "array",
# MAGIC         "description": "Professional certifications",
# MAGIC         "items": {
# MAGIC           "type": "object",
# MAGIC           "properties": {
# MAGIC             "name": {"type": "string", "description": "Certification name"},
# MAGIC             "issuer": {"type": "string", "description": "Issuing organization"},
# MAGIC             "year": {"type": "integer", "description": "Year obtained"}
# MAGIC           }
# MAGIC         }
# MAGIC       },
# MAGIC       "skills_raw": {
# MAGIC         "type": "array",
# MAGIC         "description": "All technical and soft skills mentioned in the CV",
# MAGIC         "items": {
# MAGIC           "type": "object",
# MAGIC           "properties": {
# MAGIC             "name": {"type": "string", "description": "Skill name exactly as written in the CV"},
# MAGIC             "level": {"type": "string", "description": "Proficiency if stated: beginner, intermediate, advanced, expert"},
# MAGIC             "category": {"type": "string", "description": "Category: technical, soft, language, tool, methodology"}
# MAGIC           }
# MAGIC         }
# MAGIC       },
# MAGIC       "recent_roles": {
# MAGIC         "type": "array",
# MAGIC         "description": "Most recent work positions (max 5)",
# MAGIC         "items": {
# MAGIC           "type": "object",
# MAGIC           "properties": {
# MAGIC             "title": {"type": "string"},
# MAGIC             "company": {"type": "string"},
# MAGIC             "start_year": {"type": "integer"},
# MAGIC             "end_year": {"type": "integer", "description": "null if current position"},
# MAGIC             "location": {"type": "string"}
# MAGIC           }
# MAGIC         }
# MAGIC       },
# MAGIC       "target_roles": {
# MAGIC         "type": "string",
# MAGIC         "description": "Career goals or target roles mentioned in aspirations section, if any"
# MAGIC       },
# MAGIC       "mobility_preference": {
# MAGIC         "type": "enum",
# MAGIC         "labels": ["willing_to_relocate", "not_willing", "unknown"],
# MAGIC         "description": "Whether the candidate is open to relocation"
# MAGIC       },
# MAGIC       "work_mode_preference": {
# MAGIC         "type": "enum",
# MAGIC         "labels": ["onsite", "hybrid", "remote", "unknown"],
# MAGIC         "description": "Preferred work modality"
# MAGIC       },
# MAGIC       "profile_summary": {
# MAGIC         "type": "string",
# MAGIC         "description": "Professional summary or personal statement from the CV, translated to English if in another language"
# MAGIC       }
# MAGIC     }',
# MAGIC     MAP(
# MAGIC       'version', '2.0',
# MAGIC       'instructions', 'This is a professional CV/resume. Extract all fields precisely. For skills, include ALL skills mentioned anywhere in the document (technical, soft, tools, methodologies). For years_experience, calculate from the earliest job start date to 2026. Country should be ISO alpha-2 code. If a field is not found, return null. Translate non-English content to English for the profile_summary field only.'
# MAGIC     )
# MAGIC   ) AS extraction_result,
# MAGIC   
# MAGIC   -- Metadata
# MAGIC   'ai_extract_v2' AS extraction_model,
# MAGIC   'v1.0' AS extraction_prompt_version,
# MAGIC   current_timestamp() AS extracted_at,
# MAGIC   current_timestamp() AS _ingested_at
# MAGIC
# MAGIC FROM skills_demo.skills_empleados.cv_parse_raw
# MAGIC WHERE parse_status = 'success';

# COMMAND ----------

# DBTITLE 1,Step 2 - Verify Extraction Results
# MAGIC %sql
# MAGIC -- Verificar resultado de la extraction
# MAGIC SELECT 
# MAGIC   source_language,
# MAGIC   COUNT(*) AS num_extracted,
# MAGIC   SUM(CASE WHEN extraction_result:error_message IS NOT NULL THEN 1 ELSE 0 END) AS num_errors,
# MAGIC   SUM(CASE WHEN extraction_result:response:candidate_name IS NOT NULL THEN 1 ELSE 0 END) AS has_name,
# MAGIC   SUM(CASE WHEN extraction_result:response:email IS NOT NULL THEN 1 ELSE 0 END) AS has_email,
# MAGIC   SUM(CASE WHEN size(try_cast(extraction_result:response:skills_raw AS ARRAY<VARIANT>)) > 0 THEN 1 ELSE 0 END) AS has_skills
# MAGIC FROM skills_demo.skills_empleados.cv_extraction_raw
# MAGIC GROUP BY source_language
# MAGIC ORDER BY source_language;

# COMMAND ----------

# DBTITLE 1,Step 3 Header
# MAGIC %md
# MAGIC ## Paso 3: Flatten & Quality Check
# MAGIC
# MAGIC Explota el JSON de extraction en columnas tipadas y calcula scores de calidad para cada campo.

# COMMAND ----------

# DBTITLE 1,Step 3 - Flatten to Typed Columns
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PASO 3: FLATTEN EXTRACTION A TABLA TIPADA
# MAGIC -- ============================================================
# MAGIC -- Crea una vista materializada con los campos aplanados.
# MAGIC -- Esta tabla sirve como staging para la capa Silver.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.cv_extracted_fields AS
# MAGIC
# MAGIC SELECT
# MAGIC   -- Trazabilidad
# MAGIC   e.extraction_id,
# MAGIC   e.parse_id,
# MAGIC   e.cv_id,
# MAGIC   e.source_language,
# MAGIC   e.file_path,
# MAGIC   
# MAGIC   -- Campos extraidos (aplanados del JSON)
# MAGIC   try_cast(e.extraction_result:response:candidate_name AS STRING) AS candidate_name,
# MAGIC   try_cast(e.extraction_result:response:current_title AS STRING) AS current_title,
# MAGIC   try_cast(e.extraction_result:response:current_company AS STRING) AS current_company,
# MAGIC   try_cast(e.extraction_result:response:city AS STRING) AS city,
# MAGIC   try_cast(e.extraction_result:response:country AS STRING) AS country,
# MAGIC   try_cast(e.extraction_result:response:email AS STRING) AS email,
# MAGIC   try_cast(e.extraction_result:response:phone AS STRING) AS phone,
# MAGIC   try_cast(e.extraction_result:response:years_experience AS INT) AS years_experience,
# MAGIC   try_cast(e.extraction_result:response:profile_summary AS STRING) AS profile_summary,
# MAGIC   try_cast(e.extraction_result:response:target_roles AS STRING) AS target_roles,
# MAGIC   try_cast(e.extraction_result:response:mobility_preference AS STRING) AS mobility_preference,
# MAGIC   try_cast(e.extraction_result:response:work_mode_preference AS STRING) AS work_mode_preference,
# MAGIC   
# MAGIC   -- Arrays (se mantienen como JSON strings para flexibilidad)
# MAGIC   try_cast(e.extraction_result:response:languages AS STRING) AS languages_json,
# MAGIC   try_cast(e.extraction_result:response:education AS STRING) AS education_json,
# MAGIC   try_cast(e.extraction_result:response:certifications AS STRING) AS certifications_json,
# MAGIC   try_cast(e.extraction_result:response:skills_raw AS STRING) AS skills_raw_json,
# MAGIC   try_cast(e.extraction_result:response:recent_roles AS STRING) AS recent_roles_json,
# MAGIC   
# MAGIC   -- Conteos para quality check rapido
# MAGIC   size(try_cast(e.extraction_result:response:skills_raw AS ARRAY<VARIANT>)) AS num_skills_extracted,
# MAGIC   size(try_cast(e.extraction_result:response:recent_roles AS ARRAY<VARIANT>)) AS num_roles_extracted,
# MAGIC   size(try_cast(e.extraction_result:response:education AS ARRAY<VARIANT>)) AS num_education_extracted,
# MAGIC   size(try_cast(e.extraction_result:response:certifications AS ARRAY<VARIANT>)) AS num_certifications_extracted,
# MAGIC   size(try_cast(e.extraction_result:response:languages AS ARRAY<VARIANT>)) AS num_languages_extracted,
# MAGIC   
# MAGIC   -- Quality score: porcentaje de campos no-nulos (de 12 campos escalares)
# MAGIC   (
# MAGIC     (CASE WHEN e.extraction_result:response:candidate_name IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:current_title IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:current_company IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:city IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:country IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:email IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:phone IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:years_experience IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:profile_summary IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:target_roles IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:mobility_preference IS NOT NULL THEN 1 ELSE 0 END) +
# MAGIC     (CASE WHEN e.extraction_result:response:work_mode_preference IS NOT NULL THEN 1 ELSE 0 END)
# MAGIC   ) / 12.0 AS extraction_completeness_score,
# MAGIC   
# MAGIC   -- Error tracking
# MAGIC   try_cast(e.extraction_result:error_message AS STRING) AS extraction_error,
# MAGIC   
# MAGIC   -- Timestamps
# MAGIC   e.extracted_at,
# MAGIC   current_timestamp() AS flattened_at
# MAGIC
# MAGIC FROM skills_demo.skills_empleados.cv_extraction_raw e
# MAGIC WHERE try_cast(e.extraction_result:error_message AS STRING) IS NULL;

# COMMAND ----------

# DBTITLE 1,Step 3 - Quality Dashboard
# MAGIC %sql
# MAGIC -- Quality dashboard: distribucion de completitud
# MAGIC SELECT 
# MAGIC   source_language,
# MAGIC   COUNT(*) AS total_cvs,
# MAGIC   ROUND(AVG(extraction_completeness_score) * 100, 1) AS avg_completeness_pct,
# MAGIC   ROUND(AVG(num_skills_extracted), 1) AS avg_skills_per_cv,
# MAGIC   ROUND(AVG(num_roles_extracted), 1) AS avg_roles_per_cv,
# MAGIC   ROUND(AVG(num_languages_extracted), 1) AS avg_languages_per_cv,
# MAGIC   SUM(CASE WHEN extraction_completeness_score >= 0.8 THEN 1 ELSE 0 END) AS high_quality_count,
# MAGIC   SUM(CASE WHEN extraction_completeness_score < 0.5 THEN 1 ELSE 0 END) AS low_quality_count
# MAGIC FROM skills_demo.skills_empleados.cv_extracted_fields
# MAGIC GROUP BY source_language
# MAGIC ORDER BY source_language;

# COMMAND ----------

# DBTITLE 1,Step 4 Header
# MAGIC %md
# MAGIC ## Paso 4: Sample Extractions & Validation
# MAGIC
# MAGIC Ejemplos de extracciones reales para verificar calidad antes de pasar a silver.

# COMMAND ----------

# DBTITLE 1,Step 4 - Sample Profiles
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- MUESTRA DE EXTRACCIONES: Un CV por idioma
# MAGIC -- ============================================================
# MAGIC SELECT
# MAGIC   source_language,
# MAGIC   candidate_name,
# MAGIC   current_title,
# MAGIC   current_company,
# MAGIC   city || ', ' || country AS location,
# MAGIC   years_experience,
# MAGIC   num_skills_extracted,
# MAGIC   num_roles_extracted,
# MAGIC   work_mode_preference,
# MAGIC   mobility_preference,
# MAGIC   ROUND(extraction_completeness_score * 100) AS completeness_pct
# MAGIC FROM skills_demo.skills_empleados.cv_extracted_fields
# MAGIC WHERE extraction_completeness_score >= 0.7
# MAGIC ORDER BY source_language
# MAGIC LIMIT 8;

# COMMAND ----------

# DBTITLE 1,Step 4 - Sample Skills Detail
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- MUESTRA DE SKILLS EXTRAIDAS: Explode del array para ver detalle
# MAGIC -- ============================================================
# MAGIC SELECT
# MAGIC   e.source_language,
# MAGIC   e.candidate_name,
# MAGIC   s.name AS skill_name,
# MAGIC   s.level AS skill_level,
# MAGIC   s.category AS skill_category
# MAGIC FROM skills_demo.skills_empleados.cv_extracted_fields e
# MAGIC LATERAL VIEW OUTER explode(
# MAGIC   from_json(e.skills_raw_json, 'ARRAY<STRUCT<name: STRING, level: STRING, category: STRING>>')
# MAGIC ) AS s
# MAGIC WHERE e.candidate_name IS NOT NULL
# MAGIC ORDER BY e.candidate_name, s.category, s.name
# MAGIC LIMIT 30;

# COMMAND ----------

# DBTITLE 1,Step 4 - Sample Roles Detail
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- MUESTRA DE EXPERIENCIA: Roles recientes extraidos
# MAGIC -- ============================================================
# MAGIC SELECT
# MAGIC   e.source_language,
# MAGIC   e.candidate_name,
# MAGIC   r.title AS role_title,
# MAGIC   r.company,
# MAGIC   r.start_year,
# MAGIC   r.end_year,
# MAGIC   r.location
# MAGIC FROM skills_demo.skills_empleados.cv_extracted_fields e
# MAGIC LATERAL VIEW OUTER explode(
# MAGIC   from_json(e.recent_roles_json, 'ARRAY<STRUCT<title: STRING, company: STRING, start_year: INT, end_year: INT, location: STRING>>')
# MAGIC ) AS r
# MAGIC WHERE e.candidate_name IS NOT NULL
# MAGIC ORDER BY e.candidate_name, r.start_year DESC
# MAGIC LIMIT 20;

# COMMAND ----------

# DBTITLE 1,Step 5 Header
# MAGIC %md
# MAGIC ## Paso 5: Preparacion para Downstream Normalization
# MAGIC
# MAGIC Explota las skills crudas en formato listo para cruzar contra `skill_taxonomy_silver`.
# MAGIC Esta tabla es el input del pipeline de normalizacion (notebook 03).

# COMMAND ----------

# DBTITLE 1,Step 5 - Skills Exploded for Normalization
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PASO 5: SKILLS EXPLODED - Listo para normalizacion
# MAGIC -- ============================================================
# MAGIC -- Explode de skills_raw a una fila por skill por empleado.
# MAGIC -- Esta tabla alimenta el proceso de normalizacion semantica.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.cv_skills_exploded AS
# MAGIC
# MAGIC SELECT
# MAGIC   uuid() AS skill_extraction_id,
# MAGIC   e.cv_id,
# MAGIC   e.extraction_id,
# MAGIC   e.source_language,
# MAGIC   e.candidate_name,
# MAGIC   
# MAGIC   -- Skill individual
# MAGIC   s.name AS skill_original_text,
# MAGIC   s.level AS declared_level,
# MAGIC   s.category AS detected_category,
# MAGIC   
# MAGIC   -- Contexto para normalizacion
# MAGIC   e.current_title AS context_role,
# MAGIC   e.current_company AS context_company,
# MAGIC   e.source_language AS skill_source_language,
# MAGIC   
# MAGIC   -- Estado de normalizacion (sera actualizado por notebook 03)
# MAGIC   NULL AS skill_canonical_id,
# MAGIC   NULL AS normalization_method,
# MAGIC   NULL AS normalization_score,
# MAGIC   FALSE AS is_normalized,
# MAGIC   
# MAGIC   current_timestamp() AS created_at
# MAGIC   
# MAGIC FROM skills_demo.skills_empleados.cv_extracted_fields e
# MAGIC LATERAL VIEW OUTER explode(
# MAGIC   from_json(e.skills_raw_json, 'ARRAY<STRUCT<name: STRING, level: STRING, category: STRING>>')
# MAGIC ) AS s
# MAGIC WHERE s.name IS NOT NULL;

# COMMAND ----------

# DBTITLE 1,Step 5 - Skills Statistics
# MAGIC %sql
# MAGIC -- Estadisticas de skills exploded
# MAGIC SELECT
# MAGIC   source_language,
# MAGIC   COUNT(*) AS total_skill_mentions,
# MAGIC   COUNT(DISTINCT skill_original_text) AS unique_skills,
# MAGIC   COUNT(DISTINCT cv_id) AS num_cvs,
# MAGIC   ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT cv_id), 1) AS avg_skills_per_cv
# MAGIC FROM skills_demo.skills_empleados.cv_skills_exploded
# MAGIC GROUP BY source_language
# MAGIC ORDER BY source_language;

# COMMAND ----------

# DBTITLE 1,Step 5 - Top Skills Before Normalization
# MAGIC %sql
# MAGIC -- Top skills mas frecuentes (antes de normalizacion)
# MAGIC -- Esto muestra la diversidad y duplicacion que la normalizacion debe resolver
# MAGIC SELECT
# MAGIC   skill_original_text,
# MAGIC   detected_category,
# MAGIC   COUNT(*) AS frequency,
# MAGIC   COUNT(DISTINCT cv_id) AS in_num_cvs,
# MAGIC   COLLECT_SET(source_language) AS seen_in_languages
# MAGIC FROM skills_demo.skills_empleados.cv_skills_exploded
# MAGIC GROUP BY skill_original_text, detected_category
# MAGIC ORDER BY frequency DESC
# MAGIC LIMIT 30;

# COMMAND ----------

# DBTITLE 1,Step 5 - Update Registry Status
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- UPDATE cv_registry: Marcar documentos procesados
# MAGIC -- ============================================================
# MAGIC MERGE INTO skills_demo.skills_empleados.cv_registry AS target
# MAGIC USING (
# MAGIC   SELECT DISTINCT cv_id 
# MAGIC   FROM skills_demo.skills_empleados.cv_extraction_raw 
# MAGIC   WHERE try_cast(extraction_result:error_message AS STRING) IS NULL
# MAGIC ) AS source
# MAGIC ON target.cv_id = source.cv_id
# MAGIC WHEN MATCHED THEN UPDATE SET
# MAGIC   target.processing_status = 'extracted';

# COMMAND ----------

# DBTITLE 1,Pipeline Summary
# MAGIC %md
# MAGIC ## Resumen del Pipeline
# MAGIC
# MAGIC ### Tablas creadas/actualizadas en este notebook:
# MAGIC
# MAGIC | Tabla | Filas | Proposito |
# MAGIC |-------|-------|-----------|
# MAGIC | `cv_parse_raw` | 1 por PDF | Texto extraido + VARIANT completo |
# MAGIC | `cv_extraction_raw` | 1 por PDF | JSON de extraction con 17 campos |
# MAGIC | `cv_extracted_fields` | 1 por PDF | Campos aplanados + quality score |
# MAGIC | `cv_skills_exploded` | N por PDF | 1 fila por skill, listo para normalizar |
# MAGIC | `cv_registry` (update) | -- | processing_status = 'extracted' |
# MAGIC
# MAGIC ### Siguiente paso: Normalizacion (Notebook 03)
# MAGIC
# MAGIC El notebook `03_skill_normalization` tomara `cv_skills_exploded` y:
# MAGIC 1. Traducira skills no-EN al ingles canonico
# MAGIC 2. Buscara match exacto en `skill_taxonomy_silver`
# MAGIC 3. Buscara match por sinonimo en `skill_synonyms_silver`
# MAGIC 4. Para no-matches, usara embedding similarity via Vector Search
# MAGIC 5. Propondra nuevas skills para revision humana
# MAGIC
# MAGIC ### Metricas esperadas:
# MAGIC - **Parsing success rate**: >98% (PDFs limpios generados por nosotros)
# MAGIC - **Extraction completeness**: >80% avg (campos escalares no-nulos)
# MAGIC - **Skills per CV**: 8-25 (alineado con la generacion)
# MAGIC - **Unique skills before normalization**: ~150-300 (muchas variantes del mismo concepto)