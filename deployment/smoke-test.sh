#!/usr/bin/env sh
set -eu
curl -fsS "${API_URL:-http://localhost:8000}/health"
