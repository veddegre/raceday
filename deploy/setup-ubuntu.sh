#!/bin/bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo bash deploy/setup-ubuntu.sh"
  exit 1
fi

REPO_URL="${REPO_URL:-https://github.com/veddegre/raceday.git}"
APP_DIR=/opt/raceday
SCRIPT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

git_in_app() {
  git -c "safe.directory=$APP_DIR" -C "$APP_DIR" "$@"
}

if ! id -u raceday >/dev/null 2>&1; then
  useradd --system --home-dir "$APP_DIR" --shell /usr/sbin/nologin --user-group raceday
fi

apt-get update
apt-get install -y python3 git rsync

mkdir -p "$APP_DIR"

if [[ "$SCRIPT_ROOT" != "$APP_DIR" ]]; then
  rsync -a --delete \
    --exclude raceday-state.json \
    --exclude operator.password \
    --exclude __pycache__ \
    "$SCRIPT_ROOT/" "$APP_DIR/"
elif [[ -d "$APP_DIR/.git" ]]; then
  git_in_app pull --ff-only
elif [[ ! -e "$APP_DIR/server.py" ]]; then
  git clone "$REPO_URL" "$APP_DIR"
fi

chown -R raceday:raceday "$APP_DIR"

PASSWORD_FILE="$APP_DIR/operator.password"

write_password() {
  local pw="${1:-}"
  if [[ -z "$pw" ]]; then
    pw="$(python3 -c 'import secrets; a="ABCDEFGHJKLMNPQRSTUVWXYZ23456789"; print("".join(secrets.choice(a) for _ in range(8)))')"
    echo "Generated operator password: $pw"
  fi
  umask 077
  printf '%s\n' "$pw" > "$PASSWORD_FILE"
  chown raceday:raceday "$PASSWORD_FILE"
  chmod 600 "$PASSWORD_FILE"
}

prompt_new_password() {
  local pw=""
  if [[ -t 0 ]]; then
    echo -n "Operator password (leave blank to generate): "
    read -r -s pw || true
    echo
  fi
  write_password "$pw"
}

if [[ -s "$PASSWORD_FILE" ]]; then
  replace=""
  if [[ -t 0 ]]; then
    echo -n "Operator password already set. Replace it? [y/N] "
    read -r replace || true
  fi
  if [[ "$replace" =~ ^[Yy] ]]; then
    prompt_new_password
  else
    echo "Keeping existing $PASSWORD_FILE"
  fi
else
  prompt_new_password
fi

install -m 644 "$APP_DIR/deploy/raceday.service" /etc/systemd/system/raceday.service
systemctl daemon-reload
systemctl enable raceday
systemctl restart raceday
systemctl status raceday --no-pager
