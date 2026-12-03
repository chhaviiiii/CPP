#!/bin/zsh
# CourseInsights for Mac: double-click to start. Needs Docker Desktop.
cd "$(dirname "$0")" || exit 1
URL="http://127.0.0.1:8765"

echo "Starting CourseInsights…"
if ! command -v docker >/dev/null 2>&1 && [ -x /Applications/Docker.app/Contents/Resources/bin/docker ]; then
  export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
fi
if ! command -v docker >/dev/null 2>&1; then
  echo "Docker Desktop is not installed. Get it from https://www.docker.com/products/docker-desktop/"
  read -r "?Press Return to close."; exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "Opening Docker Desktop…"
  open -a Docker
  for _ in {1..60}; do docker info >/dev/null 2>&1 && break; sleep 2; done
fi
if ! docker info >/dev/null 2>&1; then
  echo "Docker Desktop did not start. Open it from Applications, wait for 'Engine running', then try again."
  read -r "?Press Return to close."; exit 1
fi

echo "Building and starting (the first time takes a few minutes)…"
docker compose up -d --build || { read -r "?Something went wrong. Press Return to close."; exit 1; }
for _ in {1..60}; do curl -fs "$URL/health" >/dev/null 2>&1 && break; sleep 2; done
open "$URL"
echo "CourseInsights is running at $URL"
echo "Stop it any time from Docker Desktop (Containers → courseinsights → Stop)."
