#!/usr/bin/env python3
"""Check that the deployed Skills Intelligence app serves data.

Usage:
    python3 scripts/check_app.py --profile <profile> [--app skills-intelligence-platform]

It calls the Gradio endpoint behind the overview tab (`load_home`) through the
app URL, using your CLI profile for authentication, and prints the KPI values.
Expected with the default 80 CVs: 80 employees and 79 skills (see README step 2).
If the KPIs are empty, the app service principal is missing its grants: re-run
scripts/deploy_app.sh.
"""
import argparse
import json
import re
import urllib.request

from databricks.sdk import WorkspaceClient


def call_endpoint(base, headers, name, payload):
    req = urllib.request.Request(
        f"{base}/call/{name}",
        data=json.dumps({"data": payload}).encode(),
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    event_id = json.load(urllib.request.urlopen(req, timeout=300))["event_id"]
    raw = urllib.request.urlopen(
        urllib.request.Request(f"{base}/call/{name}/{event_id}", headers=headers), timeout=300
    ).read().decode()
    data_lines = [line[len("data: "):] for line in raw.splitlines() if line.startswith("data: ")]
    return json.loads(data_lines[-1])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", help="Databricks CLI profile")
    parser.add_argument("--app", default="skills-intelligence-platform")
    args = parser.parse_args()

    w = WorkspaceClient(profile=args.profile) if args.profile else WorkspaceClient()
    base = w.apps.get(args.app).url.rstrip("/")
    headers = dict(w.config.authenticate())

    data = call_endpoint(base, headers, "load_home", [])
    kpis = [k.strip() for k in re.findall(r"font-size:2\.2rem[^>]*>([^<]*)<", str(data[0]))]
    print("KPIs (overview):", kpis if kpis else "none found (check the grants, see the README)")
    if not kpis or all(k in ("", "-", "Sin datos") for k in kpis):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
