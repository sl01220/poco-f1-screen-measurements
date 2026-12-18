# POCO F1 (beryllium) screen measurements

These are the pixel-accurate measurements of the Xiaomi POCO F1 display: the **real notch outline** and the **rounded corners**, in physical screen pixels.

All the notch data in device trees (LineageOS, pmOS, etc.) is only a bounding box: `M -270,0 L -270,86 L 270,86 L 270,0 Z`, a 540 x 86 px rectangle. Xiaomi never shipped the real curved shape. This repo has the real one.

![notch at 4x, with Android's bounding box in blue](preview/notch_4x.png)

## Panel
- 1080 x 2246 px, density 420 (scale 2.625), LCD.

## Notch
| | Value |
|---|---|
| Depth (flat bottom) | **86 px**. Rows 0–85 are under the notch; row 86 is the first visible row. |
| Side width | **~545 px** (x ≈ 267 … 812) |
| Top shoulders | concave, radius **~22.6 px**; the notch is ~590 px wide where it meets the top edge |
| Bottom corners | convex, radius **~59 px** |
| Centre | x ≈ **539.3** (about 0.7 px left of the panel centre) |
| Accuracy | about ±0.5 px (bottom corners tuned by eye to 1 px) |

Files:
- [`data/notch_polygon.json`](data/notch_polygon.json): the notch edge as an open polyline in screen px. This is the authoritative data.
- [`data/cutout_path.txt`](data/cutout_path.txt): the same as an Android `config_mainBuiltInDisplayCutout` path (px, x relative to the centre).
- [`data/notch_fit.json`](data/notch_fit.json): a simple parametric approximation.

### Use it as the Android cutout
In the device overlay (`overlay/frameworks/base/core/res/res/values/config.xml`):

```xml
<string translatable="false" name="config_mainBuiltInDisplayCutout">(contents of data/cutout_path.txt)</string>
<string translatable="false" name="config_mainBuiltInDisplayCutoutRectApproximation">M -270,0 L -270,86 L 270,86 L 270,0 Z</string>
```

## Screen corners
| Corner | Measured | Android overlay |
|---|---|---|
| Top-left / top-right | radius **~105–106 px** (camera + overlay tests) | 104 |
| Bottom-left / bottom-right | radius **~105 px** (1 px line checked by eye) | 0 |

All four corners are rounded with the same ~105 px radius. Android's overlay treats the bottom ones as square.

## How it was measured
1. A small calibration app ([`tool/notchcal`](tool/notchcal)) draws test patterns full screen, *including the cutout area*. It also shoots the **front camera** while the phone faces a mirror, all driven over `adb`:
   ```sh
   adb shell am broadcast -a com.optic.notchcal.CMD --es mode grid|solid|rows|cols|outline|line \
       [--ei step N] [--es color '#rrggbb'] [--es path 'x,y x,y ...'] [--ei shoot 1 --es name tag] [--ei iso N --el exp NS]
   ```
   Photos land in `/sdcard/Android/data/com.optic.notchcal/files/`.
2. Stripe patterns (20 px columns, 10 px rows) map photo pixels to screen pixels with a cubic fit (residual ~0.2–0.4 px).
3. The first contour of the dark notch is biased by the camera's gamma. So the shape was corrected by drawing the candidate notch filled black, offset by −2…+10 px, and measuring how far each version sticks out past the real notch.
4. Final check: a 1 px line drawn along the outline on a black screen, swept inward in 0.5 px steps until each part disappears, plus an eye check on the phone.

Analysis scripts are in [`analysis/`](analysis) (numpy, scipy, matplotlib, Pillow). They expect the calibration photos in the working directory. The photos themselves aren't included.

## License
MIT. See [LICENSE](LICENSE).
