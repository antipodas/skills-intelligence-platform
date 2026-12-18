#!/usr/bin/env python3
"""Create the Genie space over the Skills Intelligence gold tables.

Usage:
    python3 scripts/create_genie_space.py --profile <profile> --warehouse-id <SQL_WAREHOUSE_ID>

Prints the new space id. Run it once after the pipeline has finished; the
tables must exist. Sample questions are added from the UI (the API rejects them).
"""
import argparse
import json

from databricks.sdk import WorkspaceClient

SCHEMA = "skills_demo.skills_empleados"
GOLD_TABLES = [
    "gold_employee_profile",
    "gold_skill_confidence",
    "gold_skill_gap",
    "gold_internal_mobility_match",
    "gold_skill_normalization",
    "gold_profile_staleness",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", help="Databricks CLI profile (default: DEFAULT or env auth)")
    parser.add_argument("--warehouse-id", required=True, help="Serverless SQL warehouse id")
    parser.add_argument("--title", default="Skills Intelligence - Demo")
    args = parser.parse_args()

    # Tables must be sorted alphabetically and the serialized space must be ASCII (see docs/desarrollo-y-lecciones.md).
    tables = sorted(f"{SCHEMA}.{t}" for t in GOLD_TABLES)
    serialized = {"version": 2, "data_sources": {"tables": [{"identifier": t} for t in tables]}}

    w = WorkspaceClient(profile=args.profile) if args.profile else WorkspaceClient()
    resp = w.api_client.do(
        "POST",
        "/api/2.0/genie/spaces",
        body={
            "title": args.title,
            "description": "Conversational analytics on skills, gaps and internal mobility (synthetic data).",
            "warehouse_id": args.warehouse_id,
            "serialized_space": json.dumps(serialized, ensure_ascii=True),
        },
    )
    print(f"GENIE_SPACE_ID: {resp['space_id']}")


if __name__ == "__main__":
    main()
