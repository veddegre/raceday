# Host Race Day behind a Cloudflare Tunnel

Run the app on **your server**. Do not open port 8080. Cloudflare Tunnel gives start, finish, and OBS laptops `https://raceday.YOURDOMAIN` on campus Wi‑Fi.

Webcams still do **not** go through this tunnel. They go laptop → VDO.Ninja → OBS (see below).

---

## On your server

```bash
cd /path/to/raceday
python3 server.py
```

Keep it up with systemd (Linux):

```ini
# /etc/systemd/system/raceday.service
[Unit]
Description=Race Day
After=network.target

[Service]
WorkingDirectory=/path/to/raceday
ExecStart=/usr/bin/python3 /path/to/raceday/server.py
Restart=always
User=YOUR_USER
Environment=PORT=8080
Environment=DATA_DIR=/path/to/raceday

[Install]
WantedBy=multi-user.target
```

Listen on localhost if you want the tunnel to be the only path in. Default `0.0.0.0:8080` is fine as long as the host firewall does **not** publish 8080.

---

## Cloudflare Tunnel

1. Create a tunnel in Zero Trust → Networks → Tunnels (or `cloudflared tunnel create raceday`).
2. Public hostname, for example `raceday.YOURDOMAIN`, HTTP service `http://127.0.0.1:8080`.
3. Install `cloudflared` as a service on the same machine as Race Day.

Example `config.yml`:

```yaml
tunnel: TUNNEL_UUID
credentials-file: /home/YOUR_USER/.cloudflare/TUNNEL_UUID.json

ingress:
  - hostname: raceday.YOURDOMAIN
    service: http://127.0.0.1:8080
  - service: http_status:404
```

SSL in the Cloudflare dashboard: **Full** is enough (origin is HTTP on loopback). The operator cookie is marked Secure when Cloudflare sends `X-Forwarded-Proto: https`.

Do **not** put Cloudflare Access (email login) on this hostname. OBS Browser Sources cannot complete that login, and the overlays would be blank. The operator page already has a password. Overlays stay public on purpose.

---

## Who opens what

Replace the host with yours.

| Computer | URL |
|---|---|
| Scoring | `https://raceday.YOURDOMAIN/` |
| OBS lanes | `https://raceday.YOURDOMAIN/overlay/lanes` |
| OBS heat bug | `https://raceday.YOURDOMAIN/overlay/bug` |
| OBS podium | `https://raceday.YOURDOMAIN/overlay/podium` |
| Results (optional) | `https://raceday.YOURDOMAIN/log` |

OBS sizes and positions stay in [OBS-SETUP.md](OBS-SETUP.md). Only the hostname changes from `127.0.0.1`.

---

## Two webcams (start PC, finish PC, OBS PC)

The tunnel only serves the Race Day **website**. USB cameras on the start and finish laptops never reach OBS through Cloudflare.

On campus Wi‑Fi use [VDO.Ninja](https://vdo.ninja/):

1. Finish laptop: push the finish webcam (looking back up the track), 720p 30fps.
2. Start laptop: push the start webcam (looking down the track).
3. OBS: two Browser sources with the **view** links, 1400×760 at 520,0 and 1400×320 at 520,760.

---

## Race-day check

1. Phone on campus Wi‑Fi opens `https://raceday.YOURDOMAIN/overlay/lanes`.
2. Operator password works (printed on server start, or `operator.password` in the data dir).
3. OBS browser sources use **https** and “Shutdown source when not visible” is off.
4. Lock a test heat; overlays update.
5. `cloudflared` and `raceday` both set to start on boot.
