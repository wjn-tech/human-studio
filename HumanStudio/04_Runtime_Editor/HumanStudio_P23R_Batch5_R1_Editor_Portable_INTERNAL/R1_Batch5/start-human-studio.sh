#!/bin/sh
set -eu
cd "$(dirname "$0")"
command -v node >/dev/null || { echo 'Node.js 20 or later is required.'; exit 1; }
node -e 'if(Number(process.versions.node.split(".")[0])<20)process.exit(1)'
exec node launch.mjs --open "$@"
