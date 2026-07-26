#!/usr/bin/env bash
# Typewriter smoke test for the ESP32 LCD firmware.
#
# Sends a print request with a non-zero `speed` so characters are revealed
# one-by-one on the LCD (the typewriter effect). The device returns
# immediately with a "queued" count; the actual reveal happens over time
# on the display itself.
#
# Usage:
#   ./scripts/typewriter_test.sh [HOST] [TEXT] [SPEED]
#
# Examples:
#   ./scripts/typewriter_test.sh
#   ./scripts/typewriter_test.sh matrix-lcd.local "Hello world" 80
#   ./scripts/typewriter_test.sh 192.168.1.231 "Typing..." 120

set -euo pipefail

HOST="${1:-matrix-lcd.local}"
TEXT="${2:-The quick brown fox jumps over the lazy dog}"
SPEED="${3:-80}"

BASE="http://${HOST}"

echo "==> Target : ${BASE}"
echo "==> Health check"
curl -s -m 5 "${BASE}/health" || { echo "device unreachable"; exit 1; }
echo

echo "==> Sending typewriter print (speed=${SPEED}ms, clear=true)"
echo "    text: ${TEXT}"
RESP=$(curl -s -m 5 -X POST "${BASE}/api/v1/lcd/print" \
  -H "Content-Type: application/json" \
  -d "{\"text\":\"${TEXT}\",\"speed\":${SPEED},\"clear\":true}")
echo "    response: ${RESP}"
echo

echo "==> Polling /api/v1/status while the LCD types (watch the display)..."
for i in $(seq 1 8); do
  STATUS=$(curl -s -m 5 "${BASE}/api/v1/status" || echo '{"status":"unreachable"}')
  echo "    [${i}] ${STATUS}"
  sleep 0.5
done

echo "==> Done. Characters should now be fully revealed on the LCD."
