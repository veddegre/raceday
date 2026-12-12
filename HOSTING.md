# Host Race Day behind a Cloudflare Tunnel

Run the app on **your server**. Do not open port 8080. Cloudflare Tunnel gives start, finish, and OBS laptops **https://rd.vdrs.fyi** on campus Wi‑Fi.

Webcams still do **not** go through this tunnel. They go laptop → VDO.Ninja → OBS (see below).

---

## On your Ubuntu VM

Create a system user `raceday` (no login shell) and run the app as that user.

From a clone of this repo:

```bash
sudo bash deploy/setup-ubuntu.sh
```

That will:

1. `useradd --system --user-group --home-dir /opt/raceday --shell /usr/sbin/nologin raceday`
2. Clone or update `/opt/raceday`
3. `chown -R raceday:raceday /opt/raceday`
4. Install `deploy/raceday.service` and `systemctl enable --now raceday`

Or do it by hand:

```bash
sudo useradd --system --user-group --home-dir /opt/raceday --shell /usr/sbin/nologin raceday
sudo git clone https://github.com/veddegre/raceday.git /opt/raceday
sudo chown -R raceday:raceday /opt/raceday
sudo cp /opt/raceday/deploy/raceday.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now raceday
```

Do not open port 8080 on the firewall. The Cloudflare Tunnel should be the only way in. Default bind is `0.0.0.0:8080`; that is fine if 8080 is not published.

---

## Cloudflare Tunnel

1. Create a tunnel in Zero Trust → Networks → Tunnels (or `cloudflared tunnel create raceday`).
2. Public hostname `rd.vdrs.fyi`, HTTP service `http://127.0.0.1:8080`.
3. Install `cloudflared` as a service on the same machine as Race Day.

Example `config.yml`:

```yaml
tunnel: TUNNEL_UUID
credentials-file: /home/YOUR_USER/.cloudflare/TUNNEL_UUID.json

ingress:
  - hostname: rd.vdrs.fyi
    service: http://127.0.0.1:8080
  - service: http_status:404
```

SSL in the Cloudflare dashboard: **Full** is enough (origin is HTTP on loopback). The operator cookie is marked Secure when Cloudflare sends `X-Forwarded-Proto: https`.

Do **not** put Cloudflare Access (email login) on this hostname. OBS Browser Sources cannot complete that login, and the overlays would be blank. The operator page already has a password. Overlays stay public on purpose.

---

## Who opens what

Everything public is **https://rd.vdrs.fyi**.

| Computer | URL |
|---|---|
| Scoring desk | `https://rd.vdrs.fyi/` |
| Finish line phone | `https://rd.vdrs.fyi/score` |
| OBS lanes | `https://rd.vdrs.fyi/overlay/lanes` |
| OBS podium | `https://rd.vdrs.fyi/overlay/podium` |
| Overlay preview | `https://rd.vdrs.fyi/preview` |
| OBS setup sheet | `https://rd.vdrs.fyi/obs` |
| Results (optional) | `https://rd.vdrs.fyi/log` |

OBS sizes and positions stay in [OBS-SETUP.md](OBS-SETUP.md).

---

## Two webcams (start PC, finish PC, OBS PC)

The tunnel only serves the Race Day **website**. USB cameras on the start and finish laptops never reach OBS through Cloudflare.

On campus Wi‑Fi use [VDO.Ninja](https://vdo.ninja/):

1. Finish laptop: push the finish webcam (looking back up the track), 720p 30fps.
2. Start laptop: push the start webcam (looking down the track).
3. OBS: two Browser sources with the **view** links, 1400×760 at 520,0 and 1400×320 at 520,760.

---

## Race-day check

1. Phone on campus Wi‑Fi opens `https://rd.vdrs.fyi/overlay/lanes`.
2. Operator password works (printed on server start, or `operator.password` in the data dir).
3. OBS browser sources use **https** and “Shutdown source when not visible” is off.
4. Phone at the finish opens `/score`, taps places, and locks a test heat; overlays update.
5. `cloudflared` and `raceday` both set to start on boot.
