#!/bin/zsh
# Deploy the reviewed CourseInsights revision to Fly.io Toronto.
set -euo pipefail
export FLYCTL_INSTALL="${FLYCTL_INSTALL:-$HOME/.fly}"
export PATH="$FLYCTL_INSTALL/bin:$PATH"

cd "$(dirname "$0")/.."

command -v fly >/dev/null || {
  echo "flyctl is required. Install it from https://fly.io/docs/flyctl/install/"
  exit 1
}

echo "Running security and privacy regression tests..."
PYTHONPATH=courseinsights python3 -m unittest discover -s tests -q

echo "Deploying a fresh Dockerfile build to Fly.io app cpp in Toronto..."
fly deploy . --config deploy/fly.toml --app cpp --ha=false --depot=false

echo
fly ips list --app cpp
fly status --app cpp
echo
echo "Verifying public health endpoint..."
curl --fail --show-error --silent --max-time 30 https://cpp.fly.dev/health
echo
echo "Deployment complete. Confirm the Machine region is yyz."
