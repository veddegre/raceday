# Race Day OBS — hand this to the stream person

Share this page: **https://rd.vdrs.fyi/obs**  
Visual preview: **https://rd.vdrs.fyi/preview**  
Canvas: **1920×1080**, 30 fps.

Make **two scenes**. They are different layouts:

- **Race** — names in a left column, two cameras on the right. This is the whole event except the final reveal.
- **Podium** — one full-screen graphic, no cameras. Switch here only for the championship reveal.

Do not put the podium overlay on the Race scene, and do not put cameras on the Podium scene.

---

## Browser Sources

| Scene | What | URL | Size | Position |
|---|---|---|---|---|
| **Race** | Lanes | https://rd.vdrs.fyi/overlay/lanes | **520×1080** | **0, 0** |
| **Podium** | Podium | https://rd.vdrs.fyi/overlay/podium | **1920×1080** | **0, 0** |

Use **https**. If a source is blank, it is almost always `http` or “Shutdown source when not visible” left on.

---

## Physical cameras

```
START                                          FINISH
[webcam]  ===== 24 ft, 6 lanes =====  [webcam]
 faces DOWN the track                 looks BACK up the track
 (cars go away)                       (cars come toward you)
```

- **Finish cam (main picture):** High enough to see all six lanes and a few feet before the gate.
- **Start cam (lower strip):** High and centered on the start gate.
- Turn **off autofocus and auto-exposure**. Start at **720p 30fps**.

If the webcams are on other laptops (campus Wi‑Fi), use [VDO.Ninja](https://vdo.ninja/) push links on those machines and **view** links as Browser Sources in OBS at the sizes below.

---

## OBS canvas

Settings → Video: Base **1920×1080**, Output **1920×1080**, FPS **30**.

Create the two scenes below. Race is cameras + a 520px name column. Podium is a full 1920×1080 takeover.

---

## Scene: Race

Add sources **bottom to top** (first = back):

| Order | Source | Type | URL / device | Size | Position |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Finish cam | Video capture (or VDO.Ninja view) | Finish webcam | 1400×760 | 520, 0 |
| 2 | Start cam | Video capture (or VDO.Ninja view) | Start webcam | 1400×320 | 520, 760 |
| 3 | Lanes | Browser | https://rd.vdrs.fyi/overlay/lanes | 520×1080 | 0, 0 |

```
0                         520                              1920
+-------------------------+----------------------------------+  0
| Heat · LIVE             |                                  |
| Lanes 1–6               |         FINISH CAM               |
| names + colors          |         1400 × 760               |
|                         |                                  |
| Moving on / standings   +----------------------------------+  760
|                         |         START CAM  1400 × 320    |
+-------------------------+----------------------------------+  1080
```

**Lanes browser:** width/height 520×1080, FPS 30, no custom CSS, **Shutdown source when not visible: off**, **Refresh when scene active: off**.

**Webcams:** Transform → Edit transform → size and position from the table. Crop to fill (no black bars).

Do **not** add `https://rd.vdrs.fyi/overlay` or `/overlay/bug`. Those sit on the picture.

---

## Scene: Podium

Full screen. **No cameras.** One Browser Source only:

https://rd.vdrs.fyi/overlay/podium — **1920×1080** at **0, 0**

```
0                                                              1920
+----------------------------------------------------------------+  0
|                                                                |
|                         PODIUM                                 |
|                     1920 × 1080                                |
|              (no cameras on this scene)                        |
|                                                                |
+----------------------------------------------------------------+  1080
```

This page is blank until championship is over, then names reveal one at a time.

When scoring starts the reveal, switch OBS to **Podium**. When they go back to racing, switch OBS back to **Race**.

On the Race scene, if names freeze: right-click Lanes → Refresh.

---

## Before the first heat

1. Left column shows a heat title and six lanes. Nothing covers the cameras.
2. Finish cam is large upper-right; start cam is the strip under it.
3. Switch to Podium (full screen), then back to Race (both cameras return).
4. If a USB camera drops, plug the finish cam into the computer itself, not a cheap hub.
