#!/bin/sh
set -eu
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
node_bin="$project_dir/build/tooling/node_modules/node/bin/node"
cline_script="$project_dir/build/tooling/node_modules/cline/bin/cline"
if [ ! -x "$node_bin" ] || [ ! -f "$cline_script" ]; then
    echo 'Ferramentas ausentes. Execute: sh scripts/install_tooling.sh' >&2
    exit 1
fi
CLINE_DIR="$project_dir/build/cline-profile"
CLINE_MCP_SETTINGS_PATH="$CLINE_DIR/data/settings/cline_mcp_settings.json"
export CLINE_DIR CLINE_MCP_SETTINGS_PATH
exec "$node_bin" "$cline_script" --config "$CLINE_DIR" --data-dir "$CLINE_DIR/data" --auto-approve false "$@"
