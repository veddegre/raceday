# Race Day OBS setup

Hand this to the person running the stream. Canvas is **1920×1080**. Two webcams: finish (looking back up the track) and start (looking down the track).

If the app is on the public internet (campus Wi‑Fi), use the HTTPS URLs in [HOSTING.md](HOSTING.md) instead of `127.0.0.1`.

If you are still on one laptop:

```bash
python3 server.py
```

Then use `127.0.0.1` below.

---

## Physical cameras

```
START                                          FINISH
[webcam]  ===== 24 ft, 6 lanes =====  [webcam]
 faces DOWN the track                 looks BACK up the track
 (cars go away)                       (cars come toward you)
```

- **Finish webcam (main picture):** High enough to see all six lanes and a few feet before the gate. This is who is winning.
- **Start webcam (lower strip):** High and centered on the gate so all six cars are in frame at launch.
- Leave runoff behind the finish so the finish cam is not staring into the catch box.
- In OBS (or the camera utility): turn **off autofocus and auto-exposure**. Start both at **720p 30fps**. If USB is stable, you can try 1080 on the finish cam only.

---

## OBS canvas

Settings → Video:

- Base (canvas) resolution: **1920×1080**
- Output resolution: **1920×1080**
- FPS: **30**

Create two scenes: **Race** and **Podium**.

---

## Scene: Race

Add sources **bottom to top** (first = back):

| Order | Source name | Type | URL / device | Size (W×H) | Position (X, Y) |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Finish cam | Video capture device | Finish webcam | 1400×760 | 520, 0 |
| 2 | Start cam | Video capture device | Start webcam | 1400×320 | 520, 760 |
| 3 | Lanes | Browser | `http://127.0.0.1:8080/overlay/lanes` | 520×1080 | 0, 0 |
| 4 | Heat bug | Browser | `http://127.0.0.1:8080/overlay/bug` | 500×170 | 540, 40 |

```
0                         520                              1920
+-------------------------+----------------------------------+  0
|                         |                                  |
|                         |         FINISH CAM               |
|      LANES              |         1400 × 760               |
|      520 × 1080         |     Heat bug 500×170 at 540,40   |
|                         |                                  |
|                         +----------------------------------+  760
|                         |         START CAM                |
|                         |         1400 × 320               |
+-------------------------+----------------------------------+  1080
```

**Browser source settings (both overlays):**

- Width / height: as in the table (do not use 1920×1080 for these two)
- FPS: 30
- Custom CSS: leave blank
- Shutdown source when not visible: **off**
- Refresh browser when scene becomes active: **off**

**Webcam transform:** right-click → Transform → Edit transform. Set position and size to the table. Crop so you fill the pane (no black bars). Finish cam should be cars coming at you; start cam should be the gate.

Do **not** add `http://127.0.0.1:8080/overlay` on this scene. That combined overlay fights the two-camera layout.

---

## Scene: Podium

| Order | Source name | Type | URL | Size | Position |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Podium | Browser | `http://127.0.0.1:8080/overlay/podium` | 1920×1080 | 0, 0 |

No cameras. Scoring operator reveals cars one at a time from the Race Day admin page.

When championship starts the reveal, switch OBS to **Podium**. When they go back to racing (or “Show race overlay”), switch OBS back to **Race**.

---

## Operator vs stream

- **Scoring / admin:** `http://127.0.0.1:8080/` (password on that laptop). This is not shown on the TV.
- **Results log (optional):** `http://127.0.0.1:8080/log`
- Overlays update by themselves. If a browser source is stuck, right-click it → Refresh.

---

## Race-day check

1. `python3 server.py` is running and the operator page loads.
2. Lanes overlay shows six empty or named lanes.
3. Heat bug shows the current heat title.
4. Finish cam is the large upper-right picture; start cam is the strip under it.
5. Names on the left do not cover either camera.
6. Switching to Podium fills the screen; switching back to Race restores both cameras.
7. USB: if a camera drops, plug finish cam into a port on the computer itself (not a cheap hub).
