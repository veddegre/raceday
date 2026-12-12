# Race Day

Scoring and OBS overlays for a six-lane Hot Wheels race. Heats of six, top three cars move on, championship is six races with every car in every lane. Operator page, placement log, and TV overlays.

**Do not commit** `operator.password` or `raceday-state.json`. They are gitignored.

---

## Run locally

```bash
python3 server.py
```

Live (HTTPS):

- Operator: https://rd.vdrs.fyi/
- Finish line: https://rd.vdrs.fyi/score
- Lanes overlay: https://rd.vdrs.fyi/overlay/lanes
- Podium: https://rd.vdrs.fyi/overlay/podium
- Overlay preview: https://rd.vdrs.fyi/preview
- OBS setup: https://rd.vdrs.fyi/obs
- Results log: https://rd.vdrs.fyi/log

Local `python3 server.py` is http://127.0.0.1:8080/ (same paths).

On first run it asks for an operator password. Leave it blank to generate one. Either way it is stored in `operator.password`. systemd has no terminal, so a service start without that file generates a password (see the journal).

Load a 96-car field (logic only, does not wipe a live event):

```bash
python3 load_test.py
python3 test_logic.py
```

Against a running server (this **resets** race state):

```bash
python3 load_test.py --http https://rd.vdrs.fyi --reset
```

---

## Ubuntu VM (keep it running)

Create a system user `raceday` (no login shell) and run the app as that user.

```bash
sudo bash deploy/setup-ubuntu.sh
```

That will:

1. Create `raceday` if it does not exist  
   (`useradd --system --user-group --home-dir /opt/raceday --shell /usr/sbin/nologin`)
2. Clone or update `/opt/raceday`
3. `chown -R raceday:raceday /opt/raceday`
4. Ask for an operator password (blank = random). If one is already set, ask whether to replace it. Restart the service so a new password takes effect.
5. Install `deploy/raceday.service` and `systemctl enable --now raceday`

By hand:

```bash
sudo apt update
sudo apt install -y python3 git
sudo useradd --system --user-group --home-dir /opt/raceday --shell /usr/sbin/nologin raceday
sudo git clone https://github.com/veddegre/raceday.git /opt/raceday
sudo chown -R raceday:raceday /opt/raceday
sudo cp /opt/raceday/deploy/raceday.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now raceday
sudo systemctl status raceday
```

Password:

```bash
sudo journalctl -u raceday -n 40 --no-pager
```

After an update:

```bash
cd /opt/raceday && sudo -u raceday git pull && sudo systemctl restart raceday
```

Do not publish port 8080. Put a Cloudflare Tunnel in front (`http://127.0.0.1:8080`). See [HOSTING.md](HOSTING.md).

---

## OBS

Canvas **1920×1080**, two webcams (finish looking back up the track, start looking down). Source sizes and positions: [OBS-SETUP.md](OBS-SETUP.md).

On campus Wi‑Fi, OBS browser sources use **https://rd.vdrs.fyi**. Cameras on the start/finish laptops go through VDO.Ninja, not the tunnel.
