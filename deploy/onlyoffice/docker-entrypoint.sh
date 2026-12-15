#!/bin/bash
# Drop Traditional-named WenQuanYi / Arphic faces, then start Document Server.
# Host fonts are bind-mounted (no image rebuild):
#   deploy/onlyoffice/fonts-bin
#     → /var/www/onlyoffice/Data/custom-fonts/weknora   (official allfontsgen input)
#     → /usr/share/fonts/truetype/weknora-zh            (use-system)
# GENERATE_FONTS=true (compose) regenerates AllFonts.js on each start.
set -euo pipefail

CORE=/var/www/onlyoffice/documentserver/core-fonts
rm -rf "${CORE}/wqy-zenhei" "${CORE}/arphic-ukai"

CUSTOM=/var/www/onlyoffice/Data/custom-fonts/weknora
if [[ -d "$CUSTOM" ]]; then
  n=$(find "$CUSTOM" \( -name '*.ttf' -o -name '*.otf' -o -name '*.ttc' \) 2>/dev/null | wc -l | tr -d ' ')
  echo "[weknora-oo] custom fonts mounted: $n file(s) under $CUSTOM"
else
  echo "[weknora-oo] WARN: $CUSTOM missing — put fonts in deploy/onlyoffice/fonts-bin on the host"
fi

export GENERATE_FONTS="${GENERATE_FONTS:-true}"
exec /app/ds/run-document-server.sh "$@"
