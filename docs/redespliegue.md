# Skills Intelligence Platform: Demo

> **Nota (inglés en el README):** el camino verificado y mantenido está en la sección *Deploy* de [README.md](../README.md) (bundle, scripts y 80 CVs por defecto). Este documento conserva los pasos originales del despliegue de 500 CVs; los números de la sección 6.3 (500 empleados, 79 skills) corresponden a ese despliegue.

Demo end-to-end de **People Analytics & Recruiting centrada en skills** sobre
Databricks: ingesta de CVs multiidioma en PDF, extracción con IA, taxonomía
canónica, confidence score, gap analysis y matching de vacantes explicable.

Superficies de consumo: **Genie Space**, **Dashboard AI/BI (Lakeview)** y una
**Databricks App** en Gradio.

> Para contexto de desarrollo, decisiones de diseño y lecciones aprendidas del
> despliegue, lee **[desarrollo-y-lecciones.md](desarrollo-y-lecciones.md)** antes de tocar el código.

---

## Despliegue actual

| Recurso | Valor |
|---|---|
| Workspace | `<profile>` (`<your-workspace-host>`) |
| Catálogo / schema | `skills_demo.skills_empleados` |
| SQL Warehouse | `<SQL_WAREHOUSE_ID>` |
| Genie Space | `<GENIE_SPACE_ID>` |
| Dashboard | `<DASHBOARD_ID>` |
| App | [skills-intelligence](https://<your-app-url>) |

**Datos:** 500 CVs sintéticos (125 × EN/ES/DE/FR) · 35 objetos en el schema
(23 tablas + 12 vistas).

---

## Estructura del repo

```
skills_empleados/
├── 00_setup_schema_ddl.py                 Schema, volúmenes y DDL
├── 01_generate_synthetic_cvs.py           Genera 500 CVs PDF
├── 02_document_processing.py              ai_parse_document + ai_extract
├── 03_skill_taxonomy_normalization.py     Taxonomía + normalización
├── 04_skill_validation_endorsement.py     Confidence score (7 señales)
├── 05_enriched_profile_people.py          Perfil 360 + gaps + narrativa IA
├── 06_vacancy_matching_recruiting.py      Matching 7D + shortlist
├── 08_dashboard_designs.py                (diseño) Visualizaciones
├── 09_knowledge_assistant_design.py       (diseño) RAG para docs HR
├── 10_databricks_app_blueprint.py         (diseño) Blueprint de la app
├── 00_MASTER_BLUEPRINT_...py              (diseño) Índice maestro
├── Demo Walkthrough ....py                Guión de demo (12 min)
├── Skills Intelligence · Demo Completa.lvdash.json   Dashboard
└── skills-intelligence-app/               Databricks App (Gradio)
```

Los notebooks marcados `(diseño)` son documentación, no se ejecutan.

---

## Redespliegue desde cero

Copia y pega los bloques **en orden**. Requiere el
[Databricks CLI](https://docs.databricks.com/dev-tools/cli/) autenticado.

### 0. Variables

Ajusta estos valores y pégalos en tu shell. Todo lo demás los reutiliza.

```bash
export PROFILE="<profile>"          # perfil de ~/.databrickscfg
export WAREHOUSE_ID="<SQL_WAREHOUSE_ID>"         # SQL warehouse a usar
export WS_USER="you@example.com"   # tu usuario del workspace
export APP_NAME="skills-intelligence"
export NB_DIR="/Users/${WS_USER}/skills_empleados"
export APP_DIR="/Users/${WS_USER}/apps/${APP_NAME}"

# Verifica la conexión y lista warehouses disponibles
databricks current-user me -p "$PROFILE"
databricks warehouses list -p "$PROFILE"
```

### 1. Crear el catálogo `skills_demo`

> El notebook de setup **no** crea el catálogo: en metastores con Default Storage
> `CREATE CATALOG` falla aunque el catálogo ya exista (ver desarrollo-y-lecciones.md §4.1).

Primero averigua el `storage_root` de un catálogo existente del workspace:

```bash
databricks catalogs list -p "$PROFILE"
databricks catalogs get <catalogo_existente> -p "$PROFILE" | grep storage_root
```

Crea `skills_demo` con una ruta bajo ese mismo contenedor (sufijo `/skills_demo`):

```bash
export STORAGE_ROOT="abfss://<container>@<storage-account>.dfs.core.windows.net/<workspace-path>/skills_demo"

databricks catalogs create -p "$PROFILE" --json "{
  \"name\": \"skills_demo\",
  \"comment\": \"Demos catalog - Skills Intelligence\",
  \"storage_root\": \"${STORAGE_ROOT}\"
}"
```

Si el metastore **sí** tiene storage root, basta con:

```bash
databricks catalogs create -p "$PROFILE" --json '{"name":"skills_demo"}'
```

### 2. Arrancar el warehouse y subir los notebooks

```bash
databricks warehouses start "$WAREHOUSE_ID" -p "$PROFILE"

databricks workspace mkdirs "$NB_DIR" -p "$PROFILE"
databricks workspace import-dir skills_empleados "$NB_DIR" -p "$PROFILE" --overwrite
```

### 3. Ejecutar el pipeline de datos

Los notebooks 00→02 y luego 03→06 encadenados. El bloque 03-06 puede tardar
**más de una hora** (IA sobre 500 CVs): no lo canceles.

```bash
# 00 Schema, volúmenes y DDL
databricks jobs submit -p "$PROFILE" --json "{
  \"run_name\": \"skills_00_ddl\",
  \"tasks\": [{\"task_key\":\"ddl\",\"notebook_task\":{\"notebook_path\":\"${NB_DIR}/00_setup_schema_ddl\"}}]
}"

# 01 Generar 500 CVs PDF (~2 min)
databricks jobs submit -p "$PROFILE" --json "{
  \"run_name\": \"skills_01_cvs\",
  \"tasks\": [{\"task_key\":\"cvs\",\"notebook_task\":{\"notebook_path\":\"${NB_DIR}/01_generate_synthetic_cvs\"}}]
}"

# 02 Parsing + extracción con IA (~30 min)
databricks jobs submit -p "$PROFILE" --json "{
  \"run_name\": \"skills_02_processing\",
  \"tasks\": [{\"task_key\":\"proc\",\"notebook_task\":{\"notebook_path\":\"${NB_DIR}/02_document_processing\"}}]
}"

# 03-06 Silver + Gold, encadenados (puede superar 1 h)
databricks jobs submit -p "$PROFILE" --json "{
  \"run_name\": \"skills_silver_gold\",
  \"tasks\": [
    {\"task_key\":\"t03\",\"notebook_task\":{\"notebook_path\":\"${NB_DIR}/03_skill_taxonomy_normalization\"}},
    {\"task_key\":\"t04\",\"depends_on\":[{\"task_key\":\"t03\"}],\"notebook_task\":{\"notebook_path\":\"${NB_DIR}/04_skill_validation_endorsement\"}},
    {\"task_key\":\"t05\",\"depends_on\":[{\"task_key\":\"t04\"}],\"notebook_task\":{\"notebook_path\":\"${NB_DIR}/05_enriched_profile_people\"}},
    {\"task_key\":\"t06\",\"depends_on\":[{\"task_key\":\"t05\"}],\"notebook_task\":{\"notebook_path\":\"${NB_DIR}/06_vacancy_matching_recruiting\"}}
  ]
}"
```

Sigue el estado de un run (sustituye `<RUN_ID>` por el `run_id` devuelto):

```bash
databricks jobs get-run <RUN_ID> -p "$PROFILE" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['status']['state'])"
```

Comprueba que los datos están:

```bash
databricks api post /api/2.0/sql/statements -p "$PROFILE" --json "{
  \"warehouse_id\": \"${WAREHOUSE_ID}\",
  \"statement\": \"SELECT COUNT(DISTINCT employee_id) empleados, (SELECT COUNT(*) FROM skills_demo.skills_empleados.skill_taxonomy_silver) skills FROM skills_demo.skills_empleados.gold_skill_confidence\",
  \"wait_timeout\": \"50s\"
}"
```

Esperado: **500 empleados** y **79 skills**.

### 4. Crear el Genie Space

Las tablas deben ir **ordenadas alfabéticamente** y el JSON **sin acentos**
(ver desarrollo-y-lecciones.md §4.4). Este script lo gestiona:

```bash
python3 - <<'PY'
import json, os
from databricks.sdk import WorkspaceClient
w = WorkspaceClient(profile=os.environ["PROFILE"])
tables = sorted([
  "skills_demo.skills_empleados.gold_employee_profile",
  "skills_demo.skills_empleados.gold_skill_confidence",
  "skills_demo.skills_empleados.gold_skill_gap",
  "skills_demo.skills_empleados.gold_internal_mobility_match",
  "skills_demo.skills_empleados.gold_skill_normalization",
  "skills_demo.skills_empleados.gold_profile_staleness",
])
ss = {"version": 2, "data_sources": {"tables": [{"identifier": t} for t in tables]}}
r = w.api_client.do("POST", "/api/2.0/genie/spaces", body={
    "title": "Skills Intelligence - Viewo Telecom",
    "description": "Analytics conversacional sobre skills, gaps y movilidad interna.",
    "warehouse_id": os.environ["WAREHOUSE_ID"],
    "serialized_space": json.dumps(ss, ensure_ascii=True),
})
print("GENIE_SPACE_ID:", r["space_id"])
PY
```

Guarda el ID devuelto:

```bash
export GENIE_SPACE_ID="<el_id_devuelto>"
```

Añade las preguntas de ejemplo **desde la UI** del Genie Space (la API las rechaza):

- ¿Cuáles son las skills con mayor gap en la organización?
- ¿Qué empleados son mejores candidatos para movilidad interna?
- ¿Cuántos empleados hay por departamento?
- ¿Qué perfiles tienen los datos más desactualizados?

### 5. Desplegar el dashboard

```bash
python3 - <<'PY'
import json, os
from databricks.sdk import WorkspaceClient
w = WorkspaceClient(profile=os.environ["PROFILE"])
path = "skills_empleados/Skills Intelligence · Demo Completa.lvdash.json"
d = json.load(open(path, encoding="utf-8"))
r = w.api_client.do("POST", "/api/2.0/lakeview/dashboards", body={
    "display_name": "Skills Intelligence - Demo Completa",
    "warehouse_id": os.environ["WAREHOUSE_ID"],
    "parent_path": os.environ["NB_DIR"],
    "serialized_dashboard": json.dumps(d),
})
did = r["dashboard_id"]
print("DASHBOARD_ID:", did)
w.api_client.do("POST", f"/api/2.0/lakeview/dashboards/{did}/published",
                body={"warehouse_id": os.environ["WAREHOUSE_ID"], "embed_credentials": True})
print("publicado")
PY
```

### 6. Desplegar la App

**6.1: Apuntar la configuración a este workspace.** Edita
`skills_empleados/skills-intelligence-app/app.yaml` y `src/config.py`
sustituyendo el warehouse y el Genie space, o hazlo con `sed`:

```bash
cd skills_empleados/skills-intelligence-app
sed -i '' "s/<SQL_WAREHOUSE_ID>/${WAREHOUSE_ID}/g; s/<GENIE_SPACE_ID>/${GENIE_SPACE_ID}/g" app.yaml src/config.py
cd ../..
```

**6.2: Crear la app y subir el código.** Usa `databricks sync` (no
`import-dir`), y el `--source-code-path` **debe** llevar el prefijo `/Workspace`:

```bash
databricks apps create "$APP_NAME" -p "$PROFILE" \
  --description "Skills Intelligence Copilot - People Analytics & Recruiting"

databricks sync skills_empleados/skills-intelligence-app "$APP_DIR" -p "$PROFILE" --full

databricks apps deploy "$APP_NAME" -p "$PROFILE" \
  --source-code-path "/Workspace${APP_DIR}"
```

**6.3: Conceder permisos al service principal.** ⚠️ **Imprescindible.** Sin
esto la app arranca pero muestra todos los KPIs vacíos y "Sin datos", sin error
visible (ver desarrollo-y-lecciones.md §4.2).

Los `GRANT` de Unity Catalog exigen el **`applicationId`**, no el ID numérico:

```bash
# Obtener el applicationId del service principal de la app
export SP_NUM=$(databricks apps get "$APP_NAME" -p "$PROFILE" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['service_principal_id'])")
export SP_APP_ID=$(databricks service-principals get "$SP_NUM" -p "$PROFILE" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['applicationId'])")
echo "service principal: $SP_APP_ID"

# Grants de lectura sobre catálogo y schema
for G in "USE CATALOG ON CATALOG skills_demo" \
         "USE SCHEMA ON SCHEMA skills_demo.skills_empleados" \
         "SELECT ON SCHEMA skills_demo.skills_empleados"; do
  databricks api post /api/2.0/sql/statements -p "$PROFILE" --json "{
    \"warehouse_id\": \"${WAREHOUSE_ID}\",
    \"statement\": \"GRANT ${G} TO \`${SP_APP_ID}\`\",
    \"wait_timeout\": \"30s\"
  }" | python3 -c "import json,sys; print('$G ->', json.load(sys.stdin)['status']['state'])"
done

# Permisos sobre el warehouse y el Genie Space
databricks api patch "/api/2.0/permissions/warehouses/${WAREHOUSE_ID}" -p "$PROFILE" --json "{
  \"access_control_list\": [{\"service_principal_name\": \"${SP_APP_ID}\", \"permission_level\": \"CAN_USE\"}]
}"
databricks api patch "/api/2.0/permissions/genie/${GENIE_SPACE_ID}" -p "$PROFILE" --json "{
  \"access_control_list\": [{\"service_principal_name\": \"${SP_APP_ID}\", \"permission_level\": \"CAN_RUN\"}]
}"
```

**6.4: Reiniciar la app** para que recoja los grants y vacíe su caché:

```bash
databricks apps stop  "$APP_NAME" -p "$PROFILE"
databricks apps start "$APP_NAME" -p "$PROFILE"
databricks apps get   "$APP_NAME" -p "$PROFILE" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['compute_status']['state'], d['url'])"
```

### 7. Verificar que la app sirve datos

El HTML inicial es solo el shell de Gradio: hay que invocar sus endpoints
(ver desarrollo-y-lecciones.md §4.8).

```bash
python3 - <<'PY'
import json, os, re, urllib.request
from databricks.sdk import WorkspaceClient
w = WorkspaceClient(profile=os.environ["PROFILE"])
app = w.api_client.do("GET", f"/api/2.0/apps/{os.environ['APP_NAME']}")
base = app["url"]
h = dict(w.config.authenticate()); h["Content-Type"] = "application/json"

req = urllib.request.Request(base + "/call/load_home",
                             data=json.dumps({"data": []}).encode(), headers=h, method="POST")
eid = json.loads(urllib.request.urlopen(req, timeout=300).read())["event_id"]
raw = urllib.request.urlopen(urllib.request.Request(
    f"{base}/call/load_home/{eid}", headers=h), timeout=300).read().decode()
data = json.loads(re.search(r"data: (\[.*)", raw).group(1))
kpis = re.findall(r"font-size:2\.2rem[^>]*>([^<]*)<", str(data[0]))
print("KPIs:", [k.strip() for k in kpis])
PY
```

Esperado: `['500', '79', '2470', '218', '50.1', '2']`.
Si salen vacíos o con el marcador de vacío, revisa los grants del paso 6.3 y los logs en
`<app_url>/logz`.

---

## Ejecutar la app en local

```bash
cd skills_empleados/skills-intelligence-app
pip install -r requirements.txt
export DATABRICKS_CONFIG_PROFILE="$PROFILE"
export DATABRICKS_WAREHOUSE_ID="$WAREHOUSE_ID"
export GENIE_SPACE_ID="$GENIE_SPACE_ID"
python app.py     # http://localhost:8000
```

---

## Notas operativas

- El warehouse tiene **auto-stop a los 10 min**: la primera carga tras
  inactividad tarda por el arranque en frío. Enciéndelo antes de una demo.
- La app cachea resultados **180 s** (`CACHE_TTL` en `src/config.py`). Tras
  recargar datos, reinicia la app o espera el TTL.
- El pipeline es **idempotente**: los notebooks usan `CREATE OR REPLACE` /
  `CREATE TABLE IF NOT EXISTS`. Se puede reejecutar sin limpiar antes.
