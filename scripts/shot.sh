#!/bin/sh
# shot.sh URL OUT.png WIDTH HEIGHT [SCALE] [dark]  - headless Chromium screenshot for review
HS=$(ls "$HOME"/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell | tail -1)
extra=""; [ "${6:-}" = dark ] && extra="--blink-settings=preferredColorScheme=0"
exec "$HS" --no-sandbox --hide-scrollbars --window-size="$3,$4" --force-device-scale-factor="${5:-1}" $extra --screenshot="$2" "$1" >/dev/null 2>&1
