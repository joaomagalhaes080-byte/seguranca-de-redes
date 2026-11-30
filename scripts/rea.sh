#!/bin/sh
set -eu
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
node_bin="$project_dir/build/tooling/node_modules/node/bin/node"
rea_script="$project_dir/build/tooling/node_modules/rea-agents/scripts/rea.mjs"
if [ ! -x "$node_bin" ] || [ ! -f "$rea_script" ]; then
    echo 'Ferramentas ausentes. Execute: sh scripts/install_tooling.sh' >&2
    exit 1
fi
analysis_paths="$project_dir/build/analysis/paths.json"
if [ -f "$analysis_paths" ]; then
    if [ -z "${GHIDRA_INSTALL_DIR:-}" ]; then
        GHIDRA_INSTALL_DIR=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["GHIDRA_INSTALL_DIR"])' "$analysis_paths")
        export GHIDRA_INSTALL_DIR
    fi
    if [ -z "${JAVA_HOME:-}" ]; then
        JAVA_HOME=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["JAVA_HOME"])' "$analysis_paths")
        export JAVA_HOME
    fi
fi
exec "$node_bin" "$rea_script" "$@"
