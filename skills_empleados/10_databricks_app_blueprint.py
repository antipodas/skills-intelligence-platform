# Databricks notebook source
# DBTITLE 1,1. Architecture Overview
# MAGIC %md
# MAGIC # 🚀 Databricks App Blueprint: Skills Intelligence Platform
# MAGIC
# MAGIC ## 1. Arquitectura Funcional
# MAGIC
# MAGIC ```
# MAGIC ┌─────────────────────────────────────────────────────────────────────────┐
# MAGIC │                        FRONTEND (Gradio / Streamlit)                        │
# MAGIC ├─────────────────────────────────────────────────────────────────────────┤
# MAGIC │                                                                           │
# MAGIC │  ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐  │
# MAGIC │  │  HOME    │ │  PEOPLE  │ │ RECRUITING│ │ TAXONOMY │ │  COPILOT  │  │
# MAGIC │  │ (KPIs)  │ │ (Perfil)│ │ (Matching)│ │ (Catalog)│ │  (Chat)  │  │
# MAGIC │  └───────────┘ └───────────┘ └───────────┘ └───────────┘ └───────────┘  │
# MAGIC │                                                                           │
# MAGIC ├─────────────────────────────────────────────────────────────────────────┤
# MAGIC │                        BACKEND SERVICES                                    │
# MAGIC │                                                                           │
# MAGIC │  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐ │
# MAGIC │  │  DBSQL Query   │  │  Genie API    │  │  Knowledge   │  │  Serving     │ │
# MAGIC │  │  Service       │  │  (Structured) │  │  Assistant   │  │  Endpoint    │ │
# MAGIC │  │  (tablas Gold) │  │              │  │  (RAG/Docs)  │  │  (ai_query)  │ │
# MAGIC │  └───────────────┘  └───────────────┘  └───────────────┘  └───────────────┘ │
# MAGIC │                                                                           │
# MAGIC ├─────────────────────────────────────────────────────────────────────────┤
# MAGIC │                        DATA LAYER (Unity Catalog)                          │
# MAGIC │                                                                           │
# MAGIC │  skills_demo.skills_empleados.*                                                 │
# MAGIC │  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌───────────┐ │
# MAGIC │  │  Gold       │ │  Silver     │ │  Bronze     │ │  Views      │ │  Volumes  │ │
# MAGIC │  │  Tables     │ │  Tables     │ │  Tables     │ │  (derived)  │ │  (PDFs)   │ │
# MAGIC │  └────────────┘ └────────────┘ └────────────┘ └────────────┘ └───────────┘ │
# MAGIC │                                                                           │
# MAGIC └─────────────────────────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC ### Principios de Diseño
# MAGIC
# MAGIC | Principio | Implementación |
# MAGIC |-----------|----------------|
# MAGIC | **Executive-first** | KPIs y acciones visibles en < 3 segundos |
# MAGIC | **Context-switching mínimo** | Chat disponible en TODAS las páginas (panel lateral) |
# MAGIC | **Data-driven** | Cada visual está respaldado por una query real |
# MAGIC | **Responsive** | Layout adaptable: sidebar + main content |
# MAGIC | **Branded** | Paleta dark/light, tipografía limpia, iconografía consistente |
# MAGIC | **Bilingual** | UI en castellano, datos en EN (internacionalización-ready) |

# COMMAND ----------

# DBTITLE 1,2. Folder Structure
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 2. Estructura de Carpetas del Proyecto
# MAGIC
# MAGIC ```
# MAGIC skills_intelligence_app/
# MAGIC │
# MAGIC ├── app.py                          # Entry point (Gradio Blocks)
# MAGIC ├── app.yaml                        # Databricks App config
# MAGIC │
# MAGIC ├── pages/
# MAGIC │   ├── __init__.py
# MAGIC │   ├── home.py                     # Dashboard ejecutivo (KPIs)
# MAGIC │   ├── people_profile.py           # Perfil enriquecido 360
# MAGIC │   ├── recruiting_matching.py      # Matching + Shortlists
# MAGIC │   ├── taxonomy_explorer.py        # Explorador de taxonomia
# MAGIC │   ├── cv_explorer.py              # Visor de CVs procesados
# MAGIC │   └── copilot.py                  # Chat agentic central
# MAGIC │
# MAGIC ├── components/
# MAGIC │   ├── __init__.py
# MAGIC │   ├── kpi_card.py                 # Tarjeta KPI reutilizable
# MAGIC │   ├── confidence_badge.py         # Badge de confidence tier
# MAGIC │   ├── skill_radar.py              # Radar chart de skills
# MAGIC │   ├── score_bar.py                # Barra de score 0-100
# MAGIC │   ├── candidate_card.py           # Card de candidato
# MAGIC │   ├── gap_indicator.py            # Indicador de gap severity
# MAGIC │   ├── chat_panel.py               # Panel de chat lateral
# MAGIC │   └── navigation.py               # Sidebar de navegacion
# MAGIC │
# MAGIC ├── services/
# MAGIC │   ├── __init__.py
# MAGIC │   ├── dbsql_client.py             # Queries a tablas Gold via DBSQL
# MAGIC │   ├── genie_client.py             # Genie Space API (NL to SQL)
# MAGIC │   ├── assistant_client.py         # Knowledge Assistant API (RAG)
# MAGIC │   ├── ai_client.py                # Foundation Model (ai_query)
# MAGIC │   └── cache.py                    # Cache layer (TTL 5 min)
# MAGIC │
# MAGIC ├── config/
# MAGIC │   ├── settings.py                 # Constantes, pesos, thresholds
# MAGIC │   ├── queries.py                  # SQL queries parametrizadas
# MAGIC │   └── theme.py                    # Colores, fuentes, estilos
# MAGIC │
# MAGIC ├── assets/
# MAGIC │   ├── logo.svg
# MAGIC │   ├── styles.css                  # Custom CSS overrides
# MAGIC │   └── favicon.ico
# MAGIC │
# MAGIC └── requirements.txt                # gradio, databricks-sql-connector, plotly
# MAGIC ```

# COMMAND ----------

# DBTITLE 1,3.1 Page: HOME
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 3. Páginas Principales
# MAGIC
# MAGIC ### 3.1 HOME: Panel Ejecutivo
# MAGIC
# MAGIC **Propósito**: Vista instantánea del estado de Skills Intelligence para un Director/VP  
# MAGIC **Tiempo de carga**: < 2 segundos
# MAGIC
# MAGIC ```
# MAGIC ┌──────────────────────────────────────────────────────────┐
# MAGIC │  Skills Intelligence Platform                    [?] Chat  │
# MAGIC ├─────────┬────────────────────────────────────────────────┤
# MAGIC │         │                                                │
# MAGIC │  🏠     │  [200]       [68]       [92%]      [4.2]    │
# MAGIC │  Home   │  Empleados   Skills     Normaliz.  Confianza │
# MAGIC │         │  perfilados  catalogo   automatica promedio   │
# MAGIC │  👥     │                                                │
# MAGIC │  People │  ┌──────────────────────────────────────────┐ │
# MAGIC │         │  │  Confidence Distribution (donut)        │ │
# MAGIC │  🎯     │  │  [==Expert 15%==][==Confident 35%==]    │ │
# MAGIC │  Recruit│  │  [==Developing 30%==][Declared 20%]     │ │
# MAGIC │         │  └──────────────────────────────────────────┘ │
# MAGIC │  📚     │                                                │
# MAGIC │  Taxon. │  ┌───────────────────┐  ┌───────────────────┐ │
# MAGIC │         │  │ Gaps Criticos: 23 │  │ Pipeline: 3/10   │ │
# MAGIC │  📄     │  │ (urgentes hoy)    │  │ vacantes healthy │ │
# MAGIC │  CVs    │  └───────────────────┘  └───────────────────┘ │
# MAGIC │         │                                                │
# MAGIC │  🤖     │  ┌──────────────────────────────────────────┐ │
# MAGIC │  Chat   │  │  Acciones Pendientes                    │ │
# MAGIC │         │  │  * 12 perfiles necesitan actualizacion  │ │
# MAGIC │         │  │  * 8 endorsements pendientes de manager │ │
# MAGIC │         │  │  * 2 vacantes criticas sin candidato    │ │
# MAGIC │         │  └──────────────────────────────────────────┘ │
# MAGIC └─────────┴────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC | Elemento | Fuente | Query |
# MAGIC |----------|--------|-------|
# MAGIC | KPI: Empleados perfilados | DBSQL | `SELECT COUNT(DISTINCT employee_id) FROM gold_skill_confidence` |
# MAGIC | KPI: Skills en catálogo | DBSQL | `SELECT COUNT(*) FROM skill_taxonomy_silver` |
# MAGIC | KPI: Normalización automática | DBSQL | `SELECT ROUND(SUM(CASE WHEN normalization_method != 'unmatched' THEN 1 ELSE 0 END)*100.0/COUNT(*),0) FROM gold_skill_normalization` |
# MAGIC | KPI: Confianza promedio | DBSQL | `SELECT ROUND(AVG(confidence_score)/20, 1) FROM gold_skill_confidence` |
# MAGIC | Donut: Confidence tiers | DBSQL | `SELECT confidence_tier, COUNT(*) FROM gold_skill_confidence GROUP BY 1` |
# MAGIC | Gaps críticos | DBSQL | `SELECT COUNT(*) FROM gold_skill_gap WHERE gap_severity = 'critical_gap'` |
# MAGIC | Pipeline health | DBSQL | `SELECT pipeline_health, COUNT(*) FROM v_recruiting_pipeline GROUP BY 1` |
# MAGIC | Acciones pendientes | DBSQL | Composite de staleness + endorsements + recruiting |

# COMMAND ----------

# DBTITLE 1,3.2 Page: PEOPLE
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ### 3.2 PEOPLE: Perfil Enriquecido 360º
# MAGIC
# MAGIC **Propósito**: Vista individual de un empleado con todas sus señales  
# MAGIC **Usuario principal**: HRBP, Manager directo
# MAGIC
# MAGIC ```
# MAGIC ┌───────────────────────────────────────────────────────┐
# MAGIC │  Buscar empleado: [________________] [Buscar]     │
# MAGIC ├───────────────────────────────────────────────────────┤
# MAGIC │                                                       │
# MAGIC │  ┌───────────────────────┐  ┌───────────────────────┐  │
# MAGIC │  │  PROFILE HEADER          │  │  INDICADORES CLAVE     │  │
# MAGIC │  │  Employee: EMP-0042      │  │  Score: 72.4           │  │
# MAGIC │  │  Rol: Data Engineer IC3  │  │  Tier: Trusted         │  │
# MAGIC │  │  Dept: Data & AI         │  │  Gaps criticos: 1      │  │
# MAGIC │  │  Fresh (32d)             │  │  Readiness: Ready 6-12m│  │
# MAGIC │  └───────────────────────┘  └───────────────────────┘  │
# MAGIC │                                                       │
# MAGIC │  ┌─────────────────────────────────────────────────┐  │
# MAGIC │  │  SKILLS SCORECARD (stacked bars)                    │  │
# MAGIC │  │  Python        [==CV==|Self|===MGR===|Peer|Cert]  85 │  │
# MAGIC │  │  SQL           [==CV==|Self|===MGR===|Peer|    ]  72 │  │
# MAGIC │  │  Apache Spark  [==CV==|Self|==MGR==|         ]  58 │  │
# MAGIC │  │  Databricks    [==CV==|Self|                  ]  41 │  │
# MAGIC │  │  Kafka         [==CV==|                       ]  28 │  │
# MAGIC │  └─────────────────────────────────────────────────┘  │
# MAGIC │                                                       │
# MAGIC │  ┌───────────────────────┐  ┌───────────────────────┐  │
# MAGIC │  │  GAP ANALYSIS            │  │  AI NARRATIVE          │  │
# MAGIC │  │  🟢 Python: +20 pts      │  │  "Este profesional     │  │
# MAGIC │  │  🟡 Spark: -2 pts       │  │  destaca en Python     │  │
# MAGIC │  │  🔴 Kafka: -12 pts      │  │  con 85 pts de        │  │
# MAGIC │  │  vs peer median: +8    │  │  confianza..."         │  │
# MAGIC │  └───────────────────────┘  └───────────────────────┘  │
# MAGIC └───────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC | Componente | Fuente | Detalles |
# MAGIC |------------|--------|----------|
# MAGIC | Profile Header | DBSQL | `gold_employee_profile WHERE employee_id = :id` |
# MAGIC | Indicadores | DBSQL | profile_confidence_score, promotion_readiness, staleness_tier |
# MAGIC | Skills Scorecard | DBSQL | `v_employee_skill_scorecard WHERE employee_id = :id` (contrib_*) |
# MAGIC | Gap Analysis | DBSQL | `gold_skill_gap WHERE employee_id = :id` |
# MAGIC | AI Narrative | DBSQL / LLM | `gold_employee_narrative.narrative_summary_es` (pre-calculado) |
# MAGIC | Peer Comparison | DBSQL | `gold_role_peer_baseline` joined con actual del empleado |

# COMMAND ----------

# DBTITLE 1,3.3 Page: RECRUITING
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ### 3.3 RECRUITING: Matching de Vacantes
# MAGIC
# MAGIC **Propósito**: Para cada vacante, ver la shortlist rankeada con explicación del match  
# MAGIC **Usuario principal**: Talent Acquisition, Hiring Manager
# MAGIC
# MAGIC ```
# MAGIC ┌───────────────────────────────────────────────────────┐
# MAGIC │  Vacante: [ML Engineer - GenAI      v]  Madrid     │
# MAGIC │  Prioridad: ALTA    Estado: 3 Top Matches          │
# MAGIC ├───────────────────────────────────────────────────────┤
# MAGIC │                                                       │
# MAGIC │  CANDIDATE CARDS (scroll horizontal)                  │
# MAGIC │  ┌───────────────┐ ┌───────────────┐ ┌───────────────┐  │
# MAGIC │  │ #1 EMP-0087   │ │ #2 EMP-0142   │ │ #3 EMP-0031   │  │
# MAGIC │  │ Score: 84.2   │ │ Score: 76.8   │ │ Score: 71.3   │  │
# MAGIC │  │ 🟢 Top Match  │ │ 🟡 Strong Fit│ │ 🟡 Strong Fit│  │
# MAGIC │  │ 4/4 skills   │ │ 3/4 skills   │ │ 3/4 skills   │  │
# MAGIC │  │ Madrid 🏠    │ │ Barcelona    │ │ London       │  │
# MAGIC │  │ [Contactar]  │ │ [Entrevistar]│ │ [Evaluar]    │  │
# MAGIC │  └───────────────┘ └───────────────┘ └───────────────┘  │
# MAGIC │                                                       │
# MAGIC ├───────────────────────────────────────────────────────┤
# MAGIC │  DETALLE CANDIDATO #1 (expandido al click)             │
# MAGIC │                                                       │
# MAGIC │  ┌───────────────────────┐  ┌───────────────────────┐  │
# MAGIC │  │  RADAR 7 DIMENSIONES   │  │  EXPLICACION IA        │  │
# MAGIC │  │     Skill 92          │  │  "Candidato ideal...   │  │
# MAGIC │  │  Asp    / \   Adj     │  │  Cubre 100% de las    │  │
# MAGIC │  │    \  /   \  /        │  │  skills requeridas.    │  │
# MAGIC │  │  Geo--+--+--Learn     │  │  Ubicacion compatible. │  │
# MAGIC │  │     Conf  Mode        │  │  Declaro interes en    │  │
# MAGIC │  │                       │  │  este tipo de rol."    │  │
# MAGIC │  └───────────────────────┘  └───────────────────────┘  │
# MAGIC └───────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC | Componente | Fuente | Detalles |
# MAGIC |------------|--------|----------|
# MAGIC | Selector de vacante | DBSQL | `SELECT vacancy_id, vacancy_title FROM vacancies_silver WHERE status='open'` |
# MAGIC | Candidate Cards | DBSQL | `gold_recruiting_shortlist WHERE vacancy_id = :id ORDER BY rank_position` |
# MAGIC | Radar Chart | DBSQL | 7 sub-scores del candidato seleccionado (plotly radar) |
# MAGIC | Explicación IA | DBSQL | `ai_explanation` (pre-generado) o **Knowledge Assistant** en vivo |
# MAGIC | Skills Match/Gap | DBSQL | `skills_matched_list`, `skills_gap_list` |
# MAGIC | Demand-Supply | DBSQL | `v_skill_demand_supply` para context panel |

# COMMAND ----------

# DBTITLE 1,3.4 Page: TAXONOMY
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ### 3.4 TAXONOMY: Explorador del Catálogo
# MAGIC
# MAGIC **Propósito**: Navegar y buscar skills, ver sinónimos, adyacencias y stats  
# MAGIC **Usuario principal**: Data Governance, CoE
# MAGIC
# MAGIC ```
# MAGIC ┌───────────────────────────────────────────────────────┐
# MAGIC │  Buscar skill: [Kub___] -> Kubernetes, K8s, Kube   │
# MAGIC ├───────────────────────────────────────────────────────┤
# MAGIC │                                                       │
# MAGIC │  ┌────────────────┐  ┌─────────────────────────────────┐  │
# MAGIC │  │  TREE VIEW     │  │  SKILL DETAIL                     │  │
# MAGIC │  │  Technology    │  │  Kubernetes                       │  │
# MAGIC │  │   > Data & AI │  │  ID: SKILL-0033                   │  │
# MAGIC │  │   > Cloud     │  │  Category: Technology > Cloud >   │  │
# MAGIC │  │     > K8s  <--│  │    Container Orchestration        │  │
# MAGIC │  │     > Docker  │  │  ES: Kubernetes                   │  │
# MAGIC │  │     > Terraform│  │  DE: Kubernetes                   │  │
# MAGIC │  │   > Network   │  │  FR: Kubernetes                   │  │
# MAGIC │  │  Business      │  │  Sinonimos: K8s, Kube, Container  │  │
# MAGIC │  │  Leadership    │  │    Orchestration, Kuberneets      │  │
# MAGIC │  │  Domain        │  │  Frequency: 34 empleados          │  │
# MAGIC │  │               │  │  Emerging: No                     │  │
# MAGIC │  │               │  │  Adjacent: Docker, Helm, Terraform│  │
# MAGIC │  └────────────────┘  └─────────────────────────────────┘  │
# MAGIC └───────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC | Componente | Fuente | Detalles |
# MAGIC |------------|--------|----------|
# MAGIC | Autocomplete search | DBSQL | `v_skill_autocomplete WHERE LOWER(display_name) LIKE :prefix` |
# MAGIC | Tree view | DBSQL | `skill_taxonomy_silver` agrupado por L1/L2/L3 |
# MAGIC | Skill detail | DBSQL | Taxonomy + synonyms + frequency joined |
# MAGIC | Adjacent skills | DBSQL | `v_skill_adjacency WHERE skill_a_id = :id` |
# MAGIC | Proposals pending | DBSQL | `gold_skill_normalization WHERE is_new_skill = TRUE` |

# COMMAND ----------

# DBTITLE 1,3.5 Page: CV EXPLORER
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ### 3.5 CV EXPLORER: Visor de CVs Procesados
# MAGIC
# MAGIC **Propósito**: Ver cómo se procesó un CV: texto raw → campos extraídos → skills normalizadas  
# MAGIC **Usuario principal**: Demo audience (mostrar el pipeline end-to-end)
# MAGIC
# MAGIC ```
# MAGIC ┌───────────────────────────────────────────────────────┐
# MAGIC │  CV: [en/cv_0042_modern.pdf  v]  Lang: EN          │
# MAGIC ├───────────────────────────────────────────────────────┤
# MAGIC │                                                       │
# MAGIC │  Tab: [Raw Text] [Extracted Fields] [Skills Map]      │
# MAGIC │                                                       │
# MAGIC │  ┌─────────────────────────────────────────────────┐  │
# MAGIC │  │  [Skills Map tab shown]                            │  │
# MAGIC │  │                                                   │  │
# MAGIC │  │  Original Text     Method       Canonical Skill   │  │
# MAGIC │  │  ──────────────    ────────     ─────────────   │  │
# MAGIC │  │  "K8s"             synonym      Kubernetes        │  │
# MAGIC │  │  "Python 3"        synonym      Python            │  │
# MAGIC │  │  "Machine Learn"   exact        Machine Learning  │  │
# MAGIC │  │  "Serverless"      semantic     Cloud & Infra     │  │
# MAGIC │  │  "Daten Qualit"    semantic     Data Governance   │  │
# MAGIC │  │                                                   │  │
# MAGIC │  └─────────────────────────────────────────────────┘  │
# MAGIC └───────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC | Tab | Fuente | Detalles |
# MAGIC |-----|--------|----------|
# MAGIC | Raw Text | DBSQL | `cv_parse_raw.raw_text WHERE cv_id = :id` |
# MAGIC | Extracted Fields | DBSQL | `cv_extracted_fields WHERE cv_id = :id` (17 campos tipados) |
# MAGIC | Skills Map | DBSQL | `gold_skill_normalization WHERE source_cv_id = :id` (original → canonical) |

# COMMAND ----------

# DBTITLE 1,3.6 Page: COPILOT (Agentic Chat)
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ### 3.6 COPILOT: Chat Agentic (Structured + Unstructured)
# MAGIC
# MAGIC **Propósito**: Interfaz conversacional que combina datos + documentos  
# MAGIC **Usuario principal**: Todos (accesible desde cualquier página via panel lateral)
# MAGIC
# MAGIC ```
# MAGIC ┌───────────────────────────────────────────────────────┐
# MAGIC │  Skills Copilot                                       │
# MAGIC ├───────────────────────────────────────────────────────┤
# MAGIC │                                                       │
# MAGIC │  👤 Dame la shortlist para People Analytics Manager    │
# MAGIC │                                                       │
# MAGIC │  🤖 He encontrado 6 candidatos internos. Los 3 mejores:│
# MAGIC │                                                       │
# MAGIC │     #1 EMP-0091 | Score: 78 | Strong Fit             │
# MAGIC │     #2 EMP-0156 | Score: 72 | Strong Fit             │
# MAGIC │     #3 EMP-0023 | Score: 64 | Potential Fit          │
# MAGIC │                                                       │
# MAGIC │     [Ver detalle completo]                            │
# MAGIC │                                                       │
# MAGIC │  👤 El candidato #1 cumple el tiempo minimo para       │
# MAGIC │     movilidad?                                        │
# MAGIC │                                                       │
# MAGIC │  🤖 Según la politica de movilidad interna, el minimo  │
# MAGIC │     es 18 meses en el rol actual. El candidato        │
# MAGIC │     EMP-0091 lleva 24 meses, por lo que SI cumple     │
# MAGIC │     el requisito de elegibilidad.                     │
# MAGIC │     [Documento: Internal_Mobility_Policy.pdf, p.1]    │
# MAGIC │                                                       │
# MAGIC │  ┌─────────────────────────────────────────────────┐  │
# MAGIC │  │  Pregunta...                           [→ Enviar] │  │
# MAGIC │  └─────────────────────────────────────────────────┘  │
# MAGIC └───────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC ### Routing Lógico del Copilot
# MAGIC
# MAGIC ```python
# MAGIC def route_query(user_message: str) -> str:
# MAGIC     """
# MAGIC     Clasificador de intención:
# MAGIC     - Si pide DATOS (shortlist, scores, gaps, KPIs) -> Genie / DBSQL
# MAGIC     - Si pide POLITICA (proceso, regla, criterio) -> Knowledge Assistant
# MAGIC     - Si pide AMBOS -> Orquestar secuencialmente
# MAGIC     """
# MAGIC     intent = classify_intent(user_message)  # LLM classifier
# MAGIC     
# MAGIC     if intent == 'data_query':
# MAGIC         # Genie API: Natural language -> SQL -> Results
# MAGIC         return genie_client.ask(user_message)
# MAGIC     
# MAGIC     elif intent == 'policy_question':
# MAGIC         # Knowledge Assistant: RAG sobre documentos
# MAGIC         return assistant_client.ask(user_message)
# MAGIC     
# MAGIC     elif intent == 'hybrid':
# MAGIC         # 1. Obtener datos via Genie
# MAGIC         data_context = genie_client.ask(extract_data_part(user_message))
# MAGIC         # 2. Enriquecer con política via Assistant
# MAGIC         full_answer = assistant_client.ask(
# MAGIC             user_message,
# MAGIC             additional_context=data_context
# MAGIC         )
# MAGIC         return full_answer
# MAGIC ```
# MAGIC
# MAGIC | Tipo de pregunta | Ruta | Ejemplo |
# MAGIC |------------------|------|--------|
# MAGIC | Datos puros | **Genie** | "Cuántos empleados tienen Python > 70" |
# MAGIC | Política/proceso | **Knowledge Assistant** | "Qué criterios tiene la promoción a IC4" |
# MAGIC | Hybrid | **Genie + Assistant** | "El candidato #1 cumple el tiempo mínimo?" |
# MAGIC | Acción | **DBSQL + LLM** | "Genera el plan de desarrollo para EMP-0042" |

# COMMAND ----------

# DBTITLE 1,4-5. Components & Backend Services
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 4. Componentes Reutilizables
# MAGIC
# MAGIC | Componente | Descripción | Usado en |
# MAGIC |------------|-------------|----------|
# MAGIC | `kpi_card` | Tarjeta con número grande, título, delta vs periodo anterior, color | Home, People, Recruiting |
# MAGIC | `confidence_badge` | Pill con color por tier (verde/amarillo/naranja/rojo) + texto | People, Recruiting, Taxonomy |
# MAGIC | `skill_radar` | Radar chart plotly con N dimensiones (7 para match, 5 para profile) | Recruiting, People |
# MAGIC | `score_bar` | Barra horizontal 0-100 con segmentos coloreados por fuente | People (scorecard) |
# MAGIC | `candidate_card` | Card con foto placeholder, nombre, score, tier, CTA button | Recruiting |
# MAGIC | `gap_indicator` | Icono + texto coloreado: 🟢 fortaleza / 🟡 moderado / 🔴 crítico | People, Gaps |
# MAGIC | `chat_panel` | Panel lateral con historial, input, source badges | Todas (sliding panel) |
# MAGIC | `navigation` | Sidebar con iconos, highlighting de página activa, collapse | Todas |
# MAGIC | `data_table` | Tabla con sorting, filtering, export CSV, pagination | Todas |
# MAGIC | `tree_view` | Árbol expandible/colapsable para jerarquía L1/L2/L3 | Taxonomy |
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 5. Servicios Backend
# MAGIC
# MAGIC ### 5.1 `dbsql_client.py`
# MAGIC
# MAGIC ```python
# MAGIC from databricks import sql
# MAGIC
# MAGIC class DBSQLClient:
# MAGIC     """Ejecuta queries parametrizadas contra tablas Gold."""
# MAGIC     
# MAGIC     def __init__(self):
# MAGIC         self.connection = sql.connect(
# MAGIC             server_hostname=os.getenv("DATABRICKS_HOST"),
# MAGIC             http_path=os.getenv("DATABRICKS_SQL_PATH"),
# MAGIC             access_token=os.getenv("DATABRICKS_TOKEN")
# MAGIC         )
# MAGIC     
# MAGIC     def get_employee_profile(self, employee_id: str) -> dict:
# MAGIC         return self.execute("""
# MAGIC             SELECT * FROM skills_demo.skills_empleados.gold_employee_profile
# MAGIC             WHERE employee_id = :employee_id
# MAGIC         """, {"employee_id": employee_id})
# MAGIC     
# MAGIC     def get_shortlist(self, vacancy_id: str) -> list:
# MAGIC         return self.execute("""
# MAGIC             SELECT * FROM skills_demo.skills_empleados.gold_recruiting_shortlist
# MAGIC             WHERE vacancy_id = :vacancy_id
# MAGIC             ORDER BY rank_position
# MAGIC         """, {"vacancy_id": vacancy_id})
# MAGIC     
# MAGIC     def get_skill_detail(self, skill_id: str) -> dict:
# MAGIC         return self.execute("""
# MAGIC             SELECT t.*, 
# MAGIC               COLLECT_LIST(s.synonym_text) AS synonyms,
# MAGIC               t.frequency_in_org
# MAGIC             FROM skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC             LEFT JOIN skills_demo.skills_empleados.skill_synonyms_silver s
# MAGIC               ON t.skill_canonical_id = s.skill_canonical_id
# MAGIC             WHERE t.skill_canonical_id = :skill_id
# MAGIC             GROUP BY ALL
# MAGIC         """, {"skill_id": skill_id})
# MAGIC ```
# MAGIC
# MAGIC ### 5.2 `genie_client.py`
# MAGIC
# MAGIC ```python
# MAGIC import requests
# MAGIC
# MAGIC class GenieClient:
# MAGIC     """Interactua con Genie Space via API para NL-to-SQL."""
# MAGIC     
# MAGIC     def __init__(self, space_id: str):
# MAGIC         self.space_id = space_id
# MAGIC         self.base_url = f"{os.getenv('DATABRICKS_HOST')}/api/2.0/genie/spaces/{space_id}"
# MAGIC     
# MAGIC     def ask(self, question: str) -> dict:
# MAGIC         # 1. Start conversation
# MAGIC         response = requests.post(
# MAGIC             f"{self.base_url}/start-conversation",
# MAGIC             json={"content": question},
# MAGIC             headers=self.headers
# MAGIC         )
# MAGIC         # 2. Poll for result
# MAGIC         # 3. Return structured answer
# MAGIC         return self._poll_result(response.json())
# MAGIC ```
# MAGIC
# MAGIC ### 5.3 `assistant_client.py`
# MAGIC
# MAGIC ```python
# MAGIC class AssistantClient:
# MAGIC     """RAG sobre documentos via Foundation Model + Vector Search."""
# MAGIC     
# MAGIC     def __init__(self):
# MAGIC         self.endpoint = os.getenv("SERVING_ENDPOINT")
# MAGIC     
# MAGIC     def ask(self, question: str, context: str = "") -> dict:
# MAGIC         # Calls the serving endpoint with RAG chain
# MAGIC         response = requests.post(
# MAGIC             f"{os.getenv('DATABRICKS_HOST')}/serving-endpoints/{self.endpoint}/invocations",
# MAGIC             json={"messages": [{"role": "user", "content": question}],
# MAGIC                   "context": context}
# MAGIC         )
# MAGIC         return response.json()  # Includes answer + citations
# MAGIC ```

# COMMAND ----------

# DBTITLE 1,6-10. Source Map, Data Loading, Demo Script & Visuals
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 6. Mapa de Fuentes por Consulta
# MAGIC
# MAGIC | Página | Consulta | Fuente | Razón |
# MAGIC |--------|----------|--------|-------|
# MAGIC | Home | KPIs | **DBSQL** | Queries fijas, cacheable |
# MAGIC | Home | Acciones pendientes | **DBSQL** | Aggregation pre-definida |
# MAGIC | People | Profile data | **DBSQL** | Lectura directa gold_employee_profile |
# MAGIC | People | Narrative summary | **DBSQL** (pre-calculado) | gold_employee_narrative ya tiene el texto |
# MAGIC | People | "Explica este score" | **Knowledge Assistant** | Necesita política de scoring |
# MAGIC | Recruiting | Shortlist | **DBSQL** | gold_recruiting_shortlist |
# MAGIC | Recruiting | "Por qué este match" | **DBSQL** | ai_explanation ya pre-generada |
# MAGIC | Recruiting | "Cumple política X?" | **Knowledge Assistant** | RAG sobre mobility docs |
# MAGIC | Taxonomy | Skill search | **DBSQL** | v_skill_autocomplete |
# MAGIC | Taxonomy | "Qué criterios para añadir skill" | **Knowledge Assistant** | Taxonomy_Governance doc |
# MAGIC | CVs | Raw text + fields | **DBSQL** | cv_parse_raw + cv_extracted_fields |
# MAGIC | Copilot | Datos cuantitativos | **Genie** | NL → SQL flexible |
# MAGIC | Copilot | Políticas/procesos | **Knowledge Assistant** | RAG con citaciones |
# MAGIC | Copilot | Hybrid | **Genie + Assistant** | Orquestación secuencial |
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 7. Datos a Cargar por Página (on mount)
# MAGIC
# MAGIC | Página | Query on load | Cache TTL |
# MAGIC |--------|---------------|-----------|  
# MAGIC | Home | 4 KPIs + confidence distribution + gaps count + pipeline health + actions | 5 min |
# MAGIC | People | (espera selección) lista de employee_ids para autocomplete | 30 min |
# MAGIC | People (post-select) | profile + scorecard + gaps + narrative | 1 min |
# MAGIC | Recruiting | Lista de vacantes abiertas + pipeline summary | 5 min |
# MAGIC | Recruiting (post-select) | shortlist + radar data + explanation | 1 min |
# MAGIC | Taxonomy | Tree structure (L1/L2/L3 counts) + search index | 30 min |
# MAGIC | CVs | Lista de cv_ids por idioma | 30 min |
# MAGIC | Copilot | Ninguno (reactive) | N/A |
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 8. Demo de 5 Minutos: Guión App
# MAGIC
# MAGIC ### Minuto 0-1: Impacto Ejecutivo (HOME)
# MAGIC > *Abrir la app. "En 2 segundos tengo el estado de toda la org: 200 perfiles, 92% normalizados, 23 gaps críticos."*
# MAGIC
# MAGIC ### Minuto 1-2: People Deep-Dive (PEOPLE)
# MAGIC > *Buscar un empleado. "Veo su perfil 360: cada skill con su score desglosado por fuente. El resumen en castellano me dice en una frase lo que necesito saber."*
# MAGIC
# MAGIC ### Minuto 2-3: Recruiting Magic (RECRUITING)
# MAGIC > *Seleccionar vacante ML Engineer. "Tres candidatos con explicación del porqué: skills cubiertas, movilidad, aspiraciones. Un click para contactar."*
# MAGIC
# MAGIC ### Minuto 3-4: Copilot Agentic (CHAT)
# MAGIC > *Preguntar: "¿El candidato #1 cumple el tiempo mínimo para movilidad?"*
# MAGIC > *El copilot combina datos (24 meses en rol) + política (mínimo 18) y responde: "Sí, cumple. Recomiendo contactar."*
# MAGIC > *Mostrar la citación del documento.*
# MAGIC
# MAGIC ### Minuto 4-5: Cierre (TAXONOMY + meta)
# MAGIC > *"Todo está vivo: si añado un CV nuevo, en 15 minutos está procesado, normalizado y matcheado. Si cambia una política, el assistant la aplica inmediatamente."*
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 9. app.yaml (Configuración Databricks App)
# MAGIC
# MAGIC ```yaml
# MAGIC command:
# MAGIC   - "gradio"
# MAGIC   - "app.py"
# MAGIC
# MAGIC env:
# MAGIC   - name: DATABRICKS_HOST
# MAGIC     valueFrom: "workspace-url"
# MAGIC   - name: DATABRICKS_SQL_PATH
# MAGIC     value: "/sql/1.0/warehouses/XXXXXXX"
# MAGIC   - name: GENIE_SPACE_ID
# MAGIC     value: "XXXXXXX"
# MAGIC   - name: SERVING_ENDPOINT
# MAGIC     value: "skills-intelligence-advisor"
# MAGIC   - name: CACHE_TTL_SECONDS
# MAGIC     value: "300"
# MAGIC
# MAGIC resources:
# MAGIC   memory: "2Gi"
# MAGIC   cpu: "1"
# MAGIC ```
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 10. Look & Feel: Directrices Visuales
# MAGIC
# MAGIC | Aspecto | Spec |
# MAGIC |---------|------|
# MAGIC | **Paleta principal** | #1B3A4B (navy), #FFFFFF, #F8F9FA (fondo) |
# MAGIC | **Acentos** | #4CAF50 (verde ok), #FFC107 (warning), #F44336 (critical) |
# MAGIC | **Tipografía** | Inter (títulos), JetBrains Mono (datos/scores) |
# MAGIC | **Spacing** | 16px grid, 24px margins, 8px entre cards |
# MAGIC | **Cards** | Bordes 1px #E0E0E0, border-radius 8px, shadow sutil |
# MAGIC | **Scores** | Número grande (28px bold) + barra de progreso + tier badge |
# MAGIC | **Chat** | Burbujas redondeadas, azul user / gris assistant, timestamps |
# MAGIC | **Dark mode** | Soporte nativo Gradio, toggle en header |
# MAGIC | **Responsive** | Sidebar colapsa en < 1024px, cards stack en < 768px |