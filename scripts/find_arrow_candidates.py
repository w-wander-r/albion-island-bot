"""
Run with the island map open:

    python scripts/find_arrow_candidates.py

Finds small, distinct features on the map (edges/corners) and saves each
as its own numbered crop, so you can just tell us which NUMBER is the
player arrow instead of hand-cropping a tiny icon precisely.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import cv2
import numpy as np

from albion_bot.game.window import GameWindow

OUT_DIR = Path("arrow_candidates")
OUT_DIR.mkdir(exist_ok=True)

window = GameWindow()
screenshot = window.refresh()
cropped, origin = window.get_window_crop()
cv2.imwrite(str(OUT_DIR / "_full_map_region.png"), cropped)

gray = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)

# Harris corner / good-features detection tends to fire strongly on small
# distinct icons like the arrow, without needing to know its color/shape
# in advance.
corners = cv2.goodFeaturesToTrack(gray, maxCorners=60, qualityLevel=0.05, minDistance=8)

if corners is None:
    print("No candidate features found.")
    sys.exit(0)

annotated = cropped.copy()
saved = 0

for i, c in enumerate(corners):
    x, y = c.ravel().astype(int)
    # skip anything touching the frame border area (the diamond map border
    # itself generates tons of corner responses we don't care about) --
    # rough heuristic: skip points very close to the image edges
    if x < 40 or y < 40 or x > cropped.shape[1] - 40 or y > cropped.shape[0] - 40:
        continue

    half = 12
    y1, y2 = max(0, y - half), min(cropped.shape[0], y + half)
    x1, x2 = max(0, x - half), min(cropped.shape[1], x + half)
    crop = cropped[y1:y2, x1:x2]
    if crop.size == 0:
        continue

    cv2.imwrite(str(OUT_DIR / f"candidate_{saved:02d}_at_{x}_{y}.png"), crop)
    cv2.circle(annotated, (x, y), 4, (0, 0, 255), 1)
    cv2.putText(annotated, str(saved), (x + 6, y - 6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
    saved += 1

cv2.imwrite(str(OUT_DIR / "_annotated_overview.png"), annotated)
print(f"Saved {saved} candidates to {OUT_DIR}/")
print("Please share _annotated_overview.png (shows all numbered candidates)")
print("and tell us which number is the player arrow.")
