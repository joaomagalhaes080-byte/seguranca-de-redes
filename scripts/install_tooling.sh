#!/bin/sh
set -eu
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p "$project_dir/build/tooling"
cp "$project_dir/tooling/package.json" "$project_dir/tooling/package-lock.json" "$project_dir/build/tooling/"
npm ci --prefix "$project_dir/build/tooling" --cache "$project_dir/build/npm-cache" --no-audit --no-fund
sh "$project_dir/scripts/rea.sh" --version
