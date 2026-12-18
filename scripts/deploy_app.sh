#!/usr/bin/env bash
# Deploy the Skills Intelligence Databricks App.
#
#   scripts/deploy_app.sh <profile> <SQL_WAREHOUSE_ID> <GENIE_SPACE_ID> [app_name]
#
# The repository keeps placeholders. This script renders a temporary COPY of the
# app (the repo is never modified), syncs it to your user folder, creates the app
# if needed, deploys it, and grants the app's service principal read access to the
# catalog, the schema and the warehouse. Re-running it is safe.
set -euo pipefail

PROFILE="${1:?usage: scripts/deploy_app.sh <profile> <SQL_WAREHOUSE_ID> <GENIE_SPACE_ID> [app_name]}"
WH="${2:?missing SQL warehouse id}"
GENIE="${3:?missing Genie space id}"
APP="${4:-skills-intelligence-platform}"
CATALOG="skills_demo"
SCHEMA="skills_demo.skills_empleados"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/skills_empleados/skills-intelligence-app"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cp -R "$SRC/." "$TMP/"
perl -pi -e "s/<SQL_WAREHOUSE_ID>/$WH/g; s/<GENIE_SPACE_ID>/$GENIE/g" "$TMP/app.yaml"

ME=$(databricks current-user me --profile "$PROFILE" -o json | python3 -c "import json,sys; print(json.load(sys.stdin)['userName'])")
APP_DIR="/Users/$ME/apps/$APP"

if ! databricks apps get "$APP" --profile "$PROFILE" -o json >/dev/null 2>&1; then
  echo "> creating app $APP"
  databricks apps create "$APP" --profile "$PROFILE" \
    --description "Skills Intelligence Copilot - People Analytics and Recruiting (synthetic data)" -o json >/dev/null
fi

echo "> syncing app source to /Workspace$APP_DIR"
databricks sync "$TMP" "/Workspace$APP_DIR" --profile "$PROFILE" --full >/dev/null

echo "> deploying"
databricks apps deploy "$APP" --profile "$PROFILE" --source-code-path "/Workspace$APP_DIR" -o json >/dev/null

# The service principal is created with the app. UC grants need its applicationId, not the numeric id.
read -r SP_NUM SP_APP_ID < <(databricks apps get "$APP" --profile "$PROFILE" -o json | python3 -c "
import json, subprocess, sys
app = json.load(sys.stdin)
num = app['service_principal_id']
out = subprocess.check_output(['databricks', 'service-principals', 'get', str(num), '--profile', '$PROFILE', '-o', 'json'])
print(num, json.loads(out)['applicationId'])")
echo "> service principal $SP_NUM ($SP_APP_ID)"

run_sql() {
  local state
  state=$(databricks api post /api/2.0/sql/statements --profile "$PROFILE" \
    --json "{\"warehouse_id\": \"$WH\", \"statement\": \"$1\", \"wait_timeout\": \"50s\"}" \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['status']['state'], d['status'].get('error',{}).get('message',''))")
  echo "  $state :: $1"
}
run_sql "GRANT USE CATALOG ON CATALOG $CATALOG TO \`$SP_APP_ID\`"
run_sql "GRANT USE SCHEMA ON SCHEMA $SCHEMA TO \`$SP_APP_ID\`"
run_sql "GRANT SELECT ON SCHEMA $SCHEMA TO \`$SP_APP_ID\`"

echo "> restarting so the app picks up the grants"
databricks apps stop "$APP" --profile "$PROFILE" >/dev/null 2>&1 || true
databricks apps start "$APP" --profile "$PROFILE" >/dev/null
databricks apps get "$APP" --profile "$PROFILE" -o json | python3 -c "
import json, sys
d = json.load(sys.stdin)
print('compute:', d['compute_status']['state'], '| app:', d.get('app_status', {}).get('state'), '| url:', d['url'])"
