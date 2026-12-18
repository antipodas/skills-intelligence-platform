# Desarrollo y lecciones aprendidas · Skills Intelligence Platform

Contexto para quien continúe desarrollando esta demo. Léelo antes de tocar
código o redesplegar.

---

## 1. Qué es esta demo

Demo end-to-end de **People Analytics & Recruiting centrada en skills**, pensada
para un cliente telco (Viewo Telecom). La narrativa: pasar de skills autodeclaradas
en sistemas desconectados a inteligencia accionable y explicable.

Cuatro casos de uso:

1. Taxonomía universal de skills automatizada (multiidioma)
2. Validación y endorsement de skills (confidence score con 7 señales)
3. Perfil enriquecido con IA para equipos de People
4. Matching de vacantes para Recruiting (7 dimensiones, explicable)

**Duración objetivo de la demo:** 12 minutos, en castellano.
Guión ejecutivo en `skills_empleados/Demo Walkthrough Skills Intelligence Platform.py`.

---

## 2. Despliegue actual

**Workspace:** `<profile>` → `<your-workspace-host>` (Azure)

| Recurso | Identificador |
|---|---|
| Catálogo / schema | `skills_demo.skills_empleados` |
| SQL Warehouse | `<SQL_WAREHOUSE_ID>` (Serverless Starter, Small, auto-stop 10 min) |
| Genie Space | `<GENIE_SPACE_ID>` |
| Dashboard Lakeview | `<DASHBOARD_ID>` |
| App | `skills-intelligence` |
| App URL | https://<your-app-url> |
| Service principal de la app | `<APP_SERVICE_PRINCIPAL_CLIENT_ID>` (numérico: `<APP_SERVICE_PRINCIPAL_NUMERIC_ID>`) |
| LLM endpoint | `databricks-meta-llama-3-3-70b-instruct` |

**Volumen de datos:** 500 CVs PDF sintéticos (125 × EN/ES/DE/FR).
**Objetos en el schema:** 35 (23 tablas + 12 vistas). Ninguno vacío.

Conteos de referencia (para detectar regresiones):

```
cv_registry / cv_parse_raw / cv_extraction_raw / cv_extracted_fields   500 cada una
cv_skills_exploded / gold_skill_normalization                          7229
skill_evidence                                                         6509
skill_endorsements                                                     4811
gold_skill_gap                                                         4533
gold_skill_confidence / skill_self_assessments                         4332
gold_internal_mobility_match                                           2799
gold_employee_profile                                                   735
gold_employee_narrative / gold_profile_staleness                        500
skill_certifications                                                    450
skill_taxonomy_silver                                                    79
gold_recruiting_shortlist                                                73
skill_synonyms_silver                                                    64
role_skill_requirements_silver / gold_role_peer_baseline                  62
vacancies_silver                                                         10
```

**KPIs que debe mostrar la app:** 500 empleados · 79 skills · 2470 gaps críticos ·
218 Strong Fits · 50.1 confianza media · 2 Expert Verified.

---

## 3. Arquitectura

```
PDFs (Volume cvs_raw)
   │  ai_parse_document
   ▼
Bronze: cv_registry, cv_parse_raw, cv_extraction_raw
   │  ai_extract → flatten
   ▼
Silver: cv_extracted_fields, cv_skills_exploded, skill_taxonomy_silver,
        skill_synonyms_silver, skill_evidence, skill_endorsements,
        skill_certifications, skill_self_assessments, vacancies_silver,
        role_skill_requirements_silver, employee_preferences
   │  scores, gaps, matching, narrativa IA
   ▼
Gold:   gold_skill_confidence, gold_skill_gap, gold_employee_profile,
        gold_employee_narrative, gold_internal_mobility_match,
        gold_recruiting_shortlist, gold_profile_staleness,
        gold_skill_normalization, gold_role_peer_baseline
   │
   ├── Genie Space      (analytics conversacional)
   ├── Dashboard Lakeview (6 páginas, 23 datasets)
   └── Databricks App   (Gradio, 7 pestañas)
```

### Notebooks (orden de ejecución)

| # | Notebook | Ejecutable | Qué hace |
|---|---|---|---|
| 00 | `00_setup_schema_ddl` | **Sí** | Schema, 5 volúmenes, 13 tablas |
| 01 | `01_generate_synthetic_cvs` | **Sí** | 500 CVs PDF + ground truth |
| 02 | `02_document_processing` | **Sí** | `ai_parse_document` + `ai_extract` |
| 03 | `03_skill_taxonomy_normalization` | **Sí** | Taxonomía + cascade de normalización |
| 04 | `04_skill_validation_endorsement` | **Sí** | Confidence score (7 señales) |
| 05 | `05_enriched_profile_people` | **Sí** | Perfil 360, gaps, narrativa IA |
| 06 | `06_vacancy_matching_recruiting` | **Sí** | Matching 7D + shortlist |
| 08 | `08_dashboard_designs` | No | Diseño de visualizaciones |
| 09 | `09_knowledge_assistant_design` | No | Diseño RAG |
| 10 | `10_databricks_app_blueprint` | No | Blueprint de la app |
| 00M | `00_MASTER_BLUEPRINT_skills_intelligence` | No | Índice maestro (16 secciones) |

Los notebooks 08-10 y el master son **documentación de diseño**, no código a ejecutar.

### App (Gradio)

`skills_empleados/skills-intelligence-app/`: arquitectura en capas:

```
config.py     → env vars + tema Viewo Telecom (colores, tipografía)
database.py   → run_sql() con caché TTL y WorkspaceClient singleton
queries.py    → catálogo centralizado de SQL (+ helpers de escapado)
services.py   → lógica por pestaña, devuelve HTML/figuras/DataFrames
charts.py     → figuras Plotly con tema claro
components.py → CSS y componentes HTML (kpi_card, tier_badge)
app_builder.py→ construye la UI Gradio y conecta handlers
app.py        → entrypoint
```

Pestañas: Command Center · Taxonomía · People 360 · Recruiting ·
Gap Intelligence · AI Copilot (Genie) · Demo Story.

---

## 4. Lecciones aprendidas

Errores reales encontrados durante el despliegue. **Léelos antes de redesplegar.**

### 4.1 `CREATE CATALOG` falla con Default Storage

En metastores con Default Storage habilitado (como este) y sin storage root,
`CREATE CATALOG IF NOT EXISTS skills_demo` **falla incluso si el catálogo ya existe**:
UC evalúa la ubicación de almacenamiento *antes* del `IF NOT EXISTS`.

```
[INVALID_STATE] Metastore storage root URL does not exist.
```

**Solución:** crear el catálogo fuera del notebook con `storage_root` explícito
(ver comando en `docs/redespliegue.md`). El notebook `00_setup_schema_ddl` ya **no** lleva
`CREATE CATALOG` por este motivo: no lo vuelvas a añadir.

### 4.2 El service principal de la app nace sin permisos ⚠️ el más costoso

Si creas la app **antes** de subir el `app.yaml`, el campo `resources` queda
vacío y el service principal no tiene acceso a nada. Síntoma: la app arranca,
devuelve HTTP 200, pero **todos los KPIs salen vacíos y los gráficos "Sin datos"**,
sin ningún error visible.

Ocurre porque `database.py` capturaba toda excepción y devolvía un DataFrame
vacío: un fallo de permisos era indistinguible de "no hay datos".

**Solución:** conceder explícitamente los grants (ver `docs/redespliegue.md`).
Ya se mejoró el logging en `database.py` para que estos fallos aparezcan en
`/logz` con el SQL y el error completos.

**Trampa dentro de la trampa:** los `GRANT` de Unity Catalog exigen el
**`applicationId`** del service principal (`3e328aec-...`), no su ID numérico.
Con el numérico falla así:

```
[PRINCIPAL_DOES_NOT_EXIST] Could not find principal with name <APP_SERVICE_PRINCIPAL_NUMERIC_ID>.
```

Obtén el applicationId con:
`databricks service-principals get <id_numerico> -p <profile>`

### 4.3 `databricks apps deploy` exige el prefijo `/Workspace`

`--source-code-path /Users/...` falla con "Source code path must be a valid
workspace path". Debe ser `/Workspace/Users/...`.

Además, **`databricks workspace import-dir` no sirve** para el código de la app:
usa `databricks sync <local> <remoto>`, que sube los ficheros con el tipo
correcto.

### 4.4 La API de Genie: `serialized_space` es un string, y las tablas van ordenadas

Crear un Genie Space por API tiene tres trampas encadenadas:

1. `serialized_space` debe ser un **string JSON**, no un objeto anidado. Si lo
   mandas como objeto: `Expected Scalar value for String field`.
2. El JSON **no puede tener caracteres no-ASCII**. Con acentos falla con un error
   engañoso: `Expected 'START_OBJECT' not 'VALUE_STRING'`. Usa
   `json.dumps(..., ensure_ascii=True)`.
3. Las tablas deben ir **ordenadas alfabéticamente** por `identifier`:
   `Invalid export proto: data_sources.tables must be sorted by identifier`.
4. `config.sample_questions` **no** es aceptado por esta versión de la API :
   añade las preguntas de ejemplo desde la UI.

El CLI `databricks api post` re-parsea el JSON anidado y da errores
contradictorios; usa el SDK de Python (`w.api_client.do`).

### 4.5 El dashboard no lleva warehouse embebido

El `.lvdash.json` **no** contiene IDs de warehouse: se vincula al publicar.
No hace falta reescribirlo al migrar de workspace: solo pasar `warehouse_id`
al crear y al publicar.

### 4.6 Los notebooks 03-06 son lentos, no están colgados

El notebook 03 (normalización de skills con IA sobre 500 CVs) tarda **decenas de
minutos**. El pipeline completo 03→06 puede pasar de una hora. No lo canceles
por parecer atascado; comprueba el estado de las tareas del run.

### 4.7 El filtro de departamento compara con `"Todos"` exacto

En `queries.py`, `vacancy_shortlist()` y `gaps_by_department()` exceptúan el
literal `"Todos"`. Si pasas `"Todas"` u otra variante, genera
`WHERE department='Todas'` y devuelve 0 filas silenciosamente. Los dropdowns
usan `"Todos"`; mantén la coherencia si añadas filtros nuevos.

### 4.8 Verificar la app: no te fíes del HTML

El HTML inicial es solo el shell de Gradio; los datos se cargan por API. Para
comprobar de verdad si la app devuelve datos, invoca sus endpoints:

```python
POST /call/<api_name>  {"data": [...]}   → {"event_id": ...}
GET  /call/<api_name>/<event_id>          → stream SSE con los resultados
```

`api_name` disponibles en `GET /config` → `dependencies[].api_name`
(`load_home`, `load_taxonomy`, `load_gaps`, `load_recruiting`,
`load_employee_profile`, `search_taxonomy`, `copilot_fn`, ...).

Autentica con `WorkspaceClient(profile=...).config.authenticate()`.

---

## 5. Decisiones de diseño y limpieza aplicada

### Ficheros eliminados (no formaban parte de la demo)

- `pipelines/*.designer.ipynb` (3): pipelines de Lakeflow Designer
- `07_lakeflow_designer_pipeline.py`: diseño de esos pipelines
- `11_multiagent_system_design.py`: diseño multiagente (incluía `agent_memory`)
- `12_lakebase_memory_design.py`: memoria en Lakebase (7 tablas `memory_*`)

Al borrarlos se limpiaron todas las referencias huérfanas y se **renumeró el
índice del master blueprint de 19 → 16 secciones**. Si vuelves a añadir
secciones, mantén la numeración contigua entre el índice, los `DBTITLE` y los
encabezados `##`.

### Tablas eliminadas

`employee_profile_silver` y `employee_skills_silver` estaban en el DDL pero
**ningún notebook las poblaba nunca** (0 filas). El pipeline usa
`cv_extracted_fields` y `cv_skills_exploded` en su lugar. Se borraron del
schema y del DDL. Si necesitas un perfil consolidado, usa
`gold_employee_profile`.

### Seguridad de las queries

`queries.py` construye SQL con f-strings. Se añadieron helpers `_lit()` y
`_like()` que escapan comillas, backslashes y comodines LIKE. **Úsalos siempre
que interpoles un string** en una query nueva.

Sobre la cláusula `ESCAPE` en los LIKE: **no la añadas**. Spark ya trata `\`
como carácter de escape por defecto dentro de un literal, así que el backslash
que emite `_like()` basta. Verificado contra el warehouse:

```sql
SELECT 'aXb'            LIKE '%a\_b%'   -- false  (el _ NO es comodin)
SELECT 'a_b'            LIKE '%a\_b%'   -- true
SELECT '100% cobertura' LIKE '%100\%%'  -- true
SELECT '1000 cosas'     LIKE '%100\%%'  -- false  (el % NO es comodin)
```

Si escribes `ESCAPE '\'` en el f-string se emite un doble backslash y Spark
falla con `PARSE_SYNTAX_ERROR`.

### Concurrencia y caché

`database.py` protege el caché TTL y el singleton de `WorkspaceClient` con
`threading.Lock` (Gradio sirve peticiones en varios hilos). El caché purga las
entradas caducadas al escribir: la búsqueda de taxonomía genera una clave por
término y sin purga el dict crecería sin límite.

**`StatementState` es un `Enum`, no un `str`.** Compara siempre con sus miembros
(`StatementState.FAILED`), nunca con literales: `resp.status.state in ("FAILED",)`
es siempre `False` y convierte el manejo de errores en código muerto: eso hacía
que los fallos de permisos no se registraran, que es justo el caso de §4.2.

---

## 6. Trabajo pendiente / ideas

- **Poblar `skill_evidence` desde documentos HR reales**: los volúmenes
  `hr_documents` y `role_profiles` están creados pero vacíos. Son la base del
  Knowledge Assistant (diseñado en el notebook 09, sin implementar).
- **Knowledge Assistant (RAG)**: solo existe el diseño. Requiere subir
  documentos de políticas de RRHH a `hr_documents` e indexarlos.
- **Sample questions del Genie Space**: añadirlas desde la UI (la API las
  rechaza). Sugeridas: gaps mayores, candidatos a movilidad, empleados por
  departamento, perfiles desactualizados.
- **`confidence_media` es 50.1 y solo 2 Expert Verified**: los pesos del
  confidence score en el notebook 04 dan una distribución conservadora. Si la
  demo necesita números más lucidos, ajusta los pesos ahí.
- **Warehouse con auto-stop de 10 min**: la primera carga tras inactividad
  tarda por el arranque en frío. Enciéndelo antes de una demo en vivo.
