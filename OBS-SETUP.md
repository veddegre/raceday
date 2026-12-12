# Race Day OBS — hand this to the stream person

Site: **https://rd.vdrs.fyi**  
Preview all overlays in a browser: **https://rd.vdrs.fyi/preview**  
Canvas: **1920×1080**, 30 fps. Graphics stay in the **left column**. Do not put Browser Sources on top of the cameras.

---

## Your two URLs (Browser Sources)

| What | URL | Size | Position |
|---|---|---|---|
| Lanes (names + heat) | https://rd.vdrs.fyi/overlay/lanes | **520×1080** | **0, 0** |
| Podium (championship only) | https://rd.vdrs.fyi/overlay/podium | **1920×1080** | **0, 0** |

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

Two scenes: **Race** and **Podium**.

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

One Browser Source: https://rd.vdrs.fyi/overlay/podium at **1920×1080**, position **0, 0**. No cameras.

When scoring starts the championship reveal, switch OBS to **Podium**. When they go back to racing, switch back to **Race**.

---

## Not your job (but don’t put them on the TV)

- Operator desk: https://rd.vdrs.fyi/
- Finish-line phone: https://rd.vdrs.fyi/score
- Results log: https://rd.vdrs.fyi/log

Overlays update by themselves. If names freeze: right-click the Lanes source → Refresh.

---

## Before the first heat

1. Left column shows a heat title and six lanes. Nothing covers the cameras.
2. Finish cam is large upper-right; start cam is the strip under it.
3. Switch to Podium (full screen), then back to Race (both cameras return).
4. If a USB camera drops, plug the finish cam into the computer itself, not a cheap hub.
