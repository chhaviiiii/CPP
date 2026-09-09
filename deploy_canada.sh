#!/bin/zsh
# Fix and deploy CourseInsights on Fly.io app "cpp" in Toronto (yyz).
set -euo pipefail
export FLYCTL_INSTALL="${FLYCTL_INSTALL:-$HOME/.fly}"
export PATH="$FLYCTL_INSTALL/bin:$PATH"

cd "$(dirname "$0")"

echo "Set APP_PASSWORD to the same shared password you use today."
print -n "APP_PASSWORD: "
read -s APP_PASSWORD
echo
if [[ -z "$APP_PASSWORD" ]]; then
  echo "APP_PASSWORD cannot be empty."
  exit 1
fi

SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
fly secrets set APP_PASSWORD="$APP_PASSWORD" SECRET_KEY="$SECRET_KEY" --app cpp

echo "Allocating a public IPv4 (needed for cpp.fly.dev)..."
fly ips allocate v4 --shared --app cpp || true

echo "Keeping a single Toronto machine..."
fly scale count 1 --app cpp --yes || true

echo "Rebuilding from the Dockerfile and deploying to yyz (do not reuse the old image)..."
fly deploy --app cpp --ha=false --depot=false

echo
fly ips list --app cpp
fly status --app cpp
echo
echo "Open https://cpp.fly.dev/  Region must be yyz."
echo "If it still fails: fly logs --app cpp"
