#!/bin/bash
# setup.sh <project dir>: copy engine + tools into a new project and link Playwright.
set -e
KIT="$(cd "$(dirname "$0")/.." && pwd)"; P="$1"; mkdir -p "$P/web" "$P/work"
cp "$KIT"/web/*.js "$KIT"/web/*.html "$P/web/"
cp "$KIT"/tools/*.py "$KIT"/tools/*.mjs "$KIT"/tools/*.sh "$P/"
cd "$P"; [ -f package.json ] || npm init -y >/dev/null
mkdir -p node_modules; G=$(npm root -g)
[ -e node_modules/playwright ] || ln -s "$G/playwright" node_modules/playwright
[ -e node_modules/playwright-core ] || ln -s "$G/playwright-core" node_modules/playwright-core 2>/dev/null || true
[ -f web/three.module.js ] || { npm i three@0.160.0 && cp node_modules/three/build/three.module.js web/; }
python3 -c "import numpy, PIL, scipy" 2>/dev/null || pip install -q numpy pillow scipy
echo "project ready at $P — edit web/story.js (and world in web/main.js, outfits in web/cast.js)"
