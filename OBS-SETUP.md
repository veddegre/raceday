# Race Day OBS setup

Hand this to the person running the stream. Canvas is **1920×1080**. Two webcams: finish (looking back up the track) and start (looking down the track).

Use the public HTTPS hostname from [HOSTING.md](HOSTING.md). Replace `raceday.YOURDOMAIN` below with yours.

Graphics stay in the **left column**. Do not put Browser Sources on top of the cameras.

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
| 3 | Lanes | Browser | `https://raceday.YOURDOMAIN/overlay/lanes` | 520×1080 | 0, 0 |

```
0                         520                              1920
+-------------------------+----------------------------------+  0
| Heat · LIVE             |                                  |
|                         |         FINISH CAM               |
| Lanes 1–6               |         1400 × 760               |
| names + colors          |                                  |
|                         |                                  |
| Moving on / standings   +----------------------------------+  760
|                         |         START CAM                |
|                         |         1400 × 320               |
+-------------------------+----------------------------------+  1080
```

**Lanes browser source:**

- Width / height: **520×1080**
- FPS: 30
- Custom CSS: leave blank
- Shutdown source when not visible: **off**
- Refresh browser when scene becomes active: **off**

**Webcam transform:** right-click → Transform → Edit transform. Set position and size to the table. Crop so you fill the pane (no black bars). Finish cam should be cars coming at you; start cam should be the gate.

Do **not** add `/overlay` or `/overlay/bug` on this scene. Those pages sit on top of the picture.

---

## Scene: Podium

| Order | Source name | Type | URL | Size | Position |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Podium | Browser | `https://raceday.YOURDOMAIN/overlay/podium` | 1920×1080 | 0, 0 |

No cameras. Scoring operator reveals cars one at a time from the Race Day admin page.

When championship starts the reveal, switch OBS to **Podium**. When they go back to racing (or “Show race overlay”), switch OBS back to **Race**.

---

## Operator vs stream

- **Scoring / admin:** `https://raceday.YOURDOMAIN/` — password, not shown on the TV.
- **Finish line phone:** `https://raceday.YOURDOMAIN/score` — places and lock only.
- **Results log (optional):** `https://raceday.YOURDOMAIN/log`
- Overlays update by themselves. If a browser source is stuck, right-click it → Refresh.

---

## Race-day check

1. Left column shows the heat title, six lanes, and who is moving on. Nothing covers the cameras.
2. Finish cam is the large upper-right picture; start cam is the strip under it.
3. Names on the left do not cover either camera.
4. Switching to Podium fills the screen; switching back to Race restores both cameras.
5. USB: if a camera drops, plug finish cam into a port on the computer itself (not a cheap hub).
