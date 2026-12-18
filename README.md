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
.github/skills/                            Reference skill documents for Databricks features
```

Notebooks marked "design" are documentation and are not meant to be run.

## Deploy

There is no Databricks Asset Bundle yet. Deployment is a sequence of Databricks CLI commands, documented step by step (in Spanish) in [docs/redespliegue.md](docs/redespliegue.md).

You need a Databricks workspace with Unity Catalog, a serverless SQL warehouse, the Databricks CLI authenticated with a profile, and permission to create a catalog, a Genie space and an app.

Replace every placeholder before running anything:

| Placeholder | Meaning |
|---|---|
| `<profile>` | Your Databricks CLI profile |
| `<your-workspace-host>` | Your workspace URL |
| `<SQL_WAREHOUSE_ID>` | The SQL warehouse the notebooks and the app use |
| `<GENIE_SPACE_ID>` | The Genie space created in step 4 of the guide |
| `<DASHBOARD_ID>` | The dashboard created in step 5 of the guide |
| `<APP_SERVICE_PRINCIPAL_CLIENT_ID>` | The application ID of the app's service principal (needed for the grants) |

The order is: create the catalog, upload the notebooks, run the data pipeline (notebooks 00 to 06 as jobs), create the Genie space and the dashboard, then deploy the app and grant its service principal read access to the schema, the warehouse and the Genie space.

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

- The notebooks 03 to 06 call an LLM for the harder normalization cases and can take well over an hour on 500 CVs. That is expected.
- `queries.py` builds SQL with string formatting. The helpers `_lit()` and `_like()` escape the values, so use them for any new filter.
- The demo narrative and the design notes are written in Spanish. The code comments and notebook markdown are mostly in Spanish too.

## Data and names

Company names are fictional and every dataset is synthetic. The CVs are generated with Faker, the employers come from a list of invented companies, and the only real names in the project are public product, certification and university names used as skill or education labels.

Author: Pedro Algaba.
