# Skills Intelligence Platform

A people analytics demo on Databricks. It takes multilingual CVs in PDF, extracts the skills with AI, normalizes them into one taxonomy, scores how much each skill can be trusted, and uses the result for gap analysis and explainable job matching.

Most companies know their people's skills only as self-declared text: CVs in PDF, HR systems, spreadsheets. This project shows one way to turn that into something you can query, challenge and act on. Every score comes with the evidence behind it, so a recruiter or a People team can see why a match was suggested, not just the number.

Everything here is synthetic. The CVs are generated, the people do not exist, and the company names are fictional.

## What it does

1. **Ingests CVs.** Synthetic PDF CVs (500 in total: 125 each in English, Spanish, German and French) are stored in a Unity Catalog volume.
2. **Parses and extracts.** `ai_parse_document` reads the PDFs, then `ai_extract` pulls typed fields (roles, experience, education, certifications, skills) out of the parsed content.
3. **Builds a skill taxonomy.** Skill names from different languages and phrasings are mapped to canonical skills with a category hierarchy. Synonyms are handled by rules first, and by `ai_query` (an LLM) for the harder cases.
4. **Scores confidence.** Each (employee, skill) pair gets a composite confidence score built from several evidence signals (self-assessment, endorsements, certifications, evidence in experience). The score is explainable, so a low value can be traced to the signal that caused it.
5. **Profiles people against roles.** Each employee profile shows gaps against the requirements of their role and peer baseline, plus an AI-written narrative.
6. **Matches roles to internal candidates.** Open positions are scored against internal candidates on weighted dimensions (exact skills, adjacent skills, potential), with a shortlist and the reasons for each match.

The results are consumed in three places: a **Genie space** for natural-language questions, an **AI/BI dashboard** for an executive view, and a **Databricks App** with a Gradio interface.

## Architecture

| Piece | Used for | Why it is here |
|---|---|---|
| Unity Catalog volumes and tables | Raw CVs, bronze, silver and gold tables | Access control on people data is the first requirement, so everything lives under UC permissions. |
| `ai_parse_document` | PDF to structured text | Handles CV layouts that vary a lot, without a custom OCR pipeline. |
| `ai_extract` | Text to typed fields | Schema-driven extraction, so the output is a table and not free text. |
| `ai_query` with Foundation Model endpoints (Llama 3.3 70B) | LLM classification of hard skill cases and profile narratives | Used only where rules are not enough. |
| Delta medallion (bronze, silver, gold) | Each transformation step | Each notebook is idempotent (`CREATE OR REPLACE`), so a step can be rerun. |
| Genie space | Natural-language questions over the gold tables | Gives business users access without building an API. |
| Lakeview AI/BI dashboard | Executive overview | Standard dashboard, shared with the same warehouse. |
| Databricks App (Gradio) | Interactive tabs: taxonomy, profiles, gaps, recruiting, copilot | Reads gold tables through a SQL warehouse using the app's service principal. |

## Layout

```
skills_empleados/
├── 00_setup_schema_ddl.py                 Schema, volumes and DDL
├── 01_generate_synthetic_cvs.py           Generates the synthetic PDF CVs and ground truth
├── 02_document_processing.py              ai_parse_document + ai_extract
├── 03_skill_taxonomy_normalization.py     Taxonomy and normalization
├── 04_skill_validation_endorsement.py     Confidence score
├── 05_enriched_profile_people.py          Profiles, gaps and narratives
├── 06_vacancy_matching_recruiting.py      Matching and shortlist
├── 08_dashboard_designs.py                Design notes (not executed)
├── 09_knowledge_assistant_design.py       Design notes for an HR document assistant (not executed)
├── 10_databricks_app_blueprint.py         Design notes for the app (not executed)
├── 00_MASTER_BLUEPRINT_skills_intelligence.py   Index of the design
├── Demo Walkthrough Skills Intelligence Platform.py   Spanish demo script (about 12 minutes)
├── Skills Intelligence · Demo Completa.lvdash.json    AI/BI dashboard definition
└── skills-intelligence-app/               Databricks App (Gradio)
docs/                                      Spanish deployment notes and lessons learned
databricks.yml                             Bundle: pipeline job and AI/BI dashboard
scripts/create_genie_space.py              Creates the Genie space
scripts/deploy_app.sh                      Deploys the app and grants its service principal access
scripts/check_app.py                       Checks that the deployed app serves data
```

Notebooks marked "design" are documentation and are not meant to be run.

## Deploy

Everything runs on serverless compute. The steps below were run end to end on an Azure Databricks workspace (shared with other demos) with 80 synthetic CVs. Replace the placeholders with your own values. Nothing in the repository needs to be edited.

### Prerequisites

- A Databricks workspace with Unity Catalog and serverless compute, in a region where the AI Functions (`ai_parse_document`, `ai_extract`, `ai_query`, `ai_similarity`) are available.
- Access to the Foundation Model endpoint `databricks-meta-llama-3-3-70b-instruct` (used by `ai_query` and by the app).
- Databricks CLI (tested with 1.20.0) and a configured profile: `databricks auth login --host <your-workspace-url> --profile <profile>`.
- Python 3 with `databricks-sdk` (`pip install databricks-sdk`), needed by `scripts/create_genie_space.py`.
- Permission to create a catalog, a job, a dashboard, a Genie space and an app.
- A serverless SQL warehouse id: `databricks warehouses list --profile <profile>`.

The notebooks write to the catalog `skills_demo` (schema `skills_empleados`). Create it once:

```bash
databricks catalogs create skills_demo --profile <profile>
```

If your metastore does not have a default storage location, the command needs a `storage_root` (see `docs/redespliegue.md`).

Set two shell variables for the steps below:

```bash
export PROFILE="<profile>"
export WAREHOUSE_ID="<SQL_WAREHOUSE_ID>"
```

### 1. Deploy the bundle

The bundle creates the pipeline job (`skills-intelligence-pipeline`) and the AI/BI dashboard (draft).

```bash
databricks bundle deploy --var warehouse_id=$WAREHOUSE_ID --profile $PROFILE
```

### 2. Run the data pipeline

```bash
databricks bundle run skills_pipeline --var warehouse_id=$WAREHOUSE_ID --profile $PROFILE
```

The run has seven tasks in sequence: DDL, CV generation, AI parsing and extraction, taxonomy, confidence, profiles and matching. It takes about **14 minutes** on serverless compute with 80 CVs (measured: DDL 1.5 min, CV generation 0.8 min, AI parsing and extraction 5.1 min, taxonomy 2.4 min, confidence 1.3 min, profiles 1.5 min, matching 1.1 min, plus start-up).

The CV count is a notebook widget (`cvs_per_language`, default 20, so 80 CVs). For the full 500 CVs used in the original project, set `cvs_per_language` to 125 in `databricks.yml` before deploying. Run time and LLM cost grow roughly linearly with the number of CVs.

Check the data:

```bash
databricks api post /api/2.0/sql/statements --profile $PROFILE --json "{
  \"warehouse_id\": \"$WAREHOUSE_ID\",
  \"statement\": \"SELECT (SELECT COUNT(DISTINCT employee_id) FROM skills_demo.skills_empleados.gold_skill_confidence) AS employees, (SELECT COUNT(*) FROM skills_demo.skills_empleados.skill_taxonomy_silver) AS skills\",
  \"wait_timeout\": \"50s\"
}"
```

Expected with the default 80 CVs: **80 employees** and **79 skills**. The schema holds 35 objects (23 tables and 12 views, including the gold tables).

### 3. Create the Genie space

```bash
python3 scripts/create_genie_space.py --profile $PROFILE --warehouse-id $WAREHOUSE_ID
export GENIE_SPACE_ID="<id printed by the script>"
```

The API does not accept sample questions, so add them in the Genie UI if you want them. Suggested questions:

- Which skills have the largest gap across the organization?
- Which employees are the best candidates for internal mobility?
- How many employees are there per department?
- Which profiles have the most outdated data?

### 4. Publish the dashboard

The bundle created the dashboard as a draft. Publish it (the dashboard id is printed by `databricks bundle summary --var warehouse_id=$WAREHOUSE_ID --profile $PROFILE`):

```bash
databricks lakeview publish <DASHBOARD_ID> --warehouse-id $WAREHOUSE_ID --profile $PROFILE
```

### 5. Deploy the app

```bash
scripts/deploy_app.sh $PROFILE $WAREHOUSE_ID $GENIE_SPACE_ID
```

The script copies the app to a temporary folder, fills the warehouse and Genie space ids into `app.yaml` in that copy (the repository keeps the placeholders), creates the app `skills-intelligence-platform` if needed, uploads the source to your user folder, deploys it, grants the app's service principal `USE CATALOG`, `USE SCHEMA` and `SELECT` on the schema, and restarts the app so it picks up the grants. Re-running the script is safe.

Without the grants the app starts but every KPI shows "no data", because the errors are caught and shown as empty results. The script applies them for you; if you deploy by hand, grant them yourself (use the service principal's `applicationId`, not its numeric id).

The script prints the app URL at the end.

### 6. Verify the app

```bash
python3 scripts/check_app.py --profile $PROFILE
```

The script calls the overview endpoint through the app URL, with your profile's credentials, and prints the KPIs. Measured on the default 80-CV run:

```
KPIs (overview): ['80', '79', '366', '38', '50.3', '1']
```

The values are employees, skills, and then the other overview KPIs. If they come back empty, the app's service principal is missing its grants: re-run `scripts/deploy_app.sh`, then check the app logs (`databricks apps logs skills-intelligence-platform --profile $PROFILE`).

---

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `CREATE CATALOG` or `bundle deploy` fails with "catalog not found" | Create `skills_demo` first (Prerequisites). |
| Pipeline task 02 fails on `ai_parse_document` or `ai_extract` | The AI Functions are not available in your region or on your workspace. Run the pipeline on a region where they are. |
| `Genie` creation returns an error about sample questions | The API rejects sample questions. Add them in the Genie UI. |
| App shows "crashed at startup" with `HfFolder` or `unhashable type: 'dict'` | Gradio 4.x needs the pinned Starlette, FastAPI and huggingface_hub versions in `requirements.txt`. Use the repository version. |
| App starts but every KPI is empty | The app service principal has no grants. Run `scripts/deploy_app.sh` again and check the logs (`databricks apps logs skills-intelligence-platform --profile <profile>`). |
| App is slow on the first load | The SQL warehouse auto-stops after 10 minutes. The first query waits for it to start. The app caches results for 180 seconds (`CACHE_TTL` in `src/config.py`). |

## Run the app locally

```bash
cd skills_empleados/skills-intelligence-app
pip install -r requirements.txt
export DATABRICKS_CONFIG_PROFILE="<profile>"
export DATABRICKS_WAREHOUSE_ID="<SQL_WAREHOUSE_ID>"
export GENIE_SPACE_ID="<GENIE_SPACE_ID>"
python app.py     # http://localhost:8000
```

The app caches query results for 180 seconds (`CACHE_TTL` in `src/config.py`). The SQL warehouse auto-stops after 10 minutes, so the first query after idle time is slower.

## Notes

- The notebooks 03 to 06 call an LLM for the harder normalization cases. With 80 CVs the whole pipeline takes about 14 minutes; with 500 CVs it takes much longer.
- Cost: the data is small, so the cost is serverless job time for about 15 minutes plus AI Functions and Foundation Model tokens for 80 CVs. The app and the warehouse auto-stop when idle. To stop everything, run `databricks bundle destroy` and delete the app and the Genie space.
- `queries.py` builds SQL with string formatting. The helpers `_lit()` and `_like()` escape the values, so use them for any new filter.
- The demo narrative and the design notes are written in Spanish. The code comments and notebook markdown are mostly in Spanish too.

## Data and names

Company names are fictional and every dataset is synthetic. The CVs are generated with Faker, the employers come from a list of invented companies, and the only real names in the project are public product, certification and university names used as skill or education labels.

Author: Pedro Algaba.

## License

Apache License 2.0. See [LICENSE](LICENSE). Copyright 2026 Pedro Algaba.
