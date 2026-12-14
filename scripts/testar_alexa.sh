#!/usr/bin/env bash
# Testa o endpoint /alexa com os JSONs de exemplo.
# Uso:  ./scripts/testar_alexa.sh [endereço]     (padrão: http://localhost:8000)
URL="${1:-http://localhost:8000}"
DIR="$(cd "$(dirname "$0")/../backend/tests/samples" && pwd)"
for f in launch query help fallback query_sem_slot stop session_ended; do
  echo "=== $f"
  curl -s -m 10 -X POST "$URL/alexa" -H "Content-Type: application/json" --data @"$DIR/$f.json"
  echo
done
