#!/usr/bin/env bash
# Builds dist/: ttyd's own page (vendor/, ttyd 1.7.7) with src/head.html and
# src/helide.js added, the xterm.js theme for ttyd -t, and the assets.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf dist && mkdir -p dist/assets
# Where Monaspice Nerd Font's OTF files are installed (Arch's path by default).
fonts="${MONASPICE_DIR:-/usr/share/fonts/OTF}"
for w in Regular Bold; do
  out="assets/monaspice-$(echo "$w" | tr A-Z a-z).woff2"
  [ -f "$out" ] || python3 -c "from fontTools.ttLib import TTFont; f = TTFont('$fonts/MonaspiceNeNerdFontMono-$w.otf'); f.flavor = 'woff2'; f.save('$out')"
done
python3 - "$(date +%m%d-%H%M)" <<'PY'
import json, sys
page = open('vendor/ttyd-1.7.7-index.html').read()
head = open('src/head.html').read()
js = open('src/helide.js').read().replace('__BUILD__', sys.argv[1])
page = page.replace('<title>ttyd - Terminal</title>', '<title>helide</title>', 1)
assert page.count('</head>') == 1 and page.count('</body>') == 1
page = page.replace('</head>', head + '</head>', 1)
page = page.replace('</body>', '<script>' + js + '</script></body>', 1)
open('dist/index.html', 'w').write(page)
theme = json.load(open('src/themes.json'))['paper']['term']
open('dist/theme.json', 'w').write(json.dumps(theme))
PY
cp assets/* dist/assets/
ls -la dist
