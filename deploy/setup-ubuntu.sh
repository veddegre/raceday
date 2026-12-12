#!/bin/bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo bash deploy/setup-ubuntu.sh"
  exit 1
fi

REPO_URL="${REPO_URL:-https://github.com/veddegre/raceday.git}"
APP_DIR=/opt/raceday

if ! id -u raceday >/dev/null 2>&1; then
  useradd --system --home-dir "$APP_DIR" --shell /usr/sbin/nologin --user-group raceday
fi

apt-get update
apt-get install -y python3 git

if [[ ! -d "$APP_DIR/.git" ]]; then
  git clone "$REPO_URL" "$APP_DIR"
else
  git -C "$APP_DIR" pull --ff-only
fi

chown -R raceday:raceday "$APP_DIR"

install -m 644 "$APP_DIR/deploy/raceday.service" /etc/systemd/system/raceday.service
systemctl daemon-reload
systemctl enable --now raceday
systemctl status raceday --no-pager
echo
echo "Operator password:"
journalctl -u raceday -n 40 --no-pager | grep -E "Password" || true
