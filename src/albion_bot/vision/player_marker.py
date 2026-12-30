"""
Detects the player position arrow on the island map (opened with 'N').

v2: switched from pure color segmentation to masked, rotation-aware
template matching. Color alone proved unreliable -- the arrow's warm
hue/saturation isn't actually distinct enough from the map's own tan/gold
frame border and terrain, especially once lighting shifts the arrow's
apparent color (tested: hue drifted from ~39 in a bright scene to ~11 in
a dim snow-biome scene). Worse, since the arrow is small and shares the
same color family as those larger shapes, it doesn't even survive contour
extraction as a separate blob -- it merges into whichever bigger shape
it's touching, so no amount of size filtering after the fact could fix it.

This version matches the arrow's actual SHAPE instead, using a mask (built
from the template's own saturation) so background/noise pixels around the
small hand-cropped sample don't pollute the match, and tries several
pre-rotated copies of the template since the arrow rotates continuously to
show facing direction (we don't care which way it's facing, just where it
is, so we take the best-scoring rotation and ignore the angle).
"""
from pathlib import Path

import cv2
import numpy as np

_ASSETS_DIR = Path(__file__).resolve().parents[3] / "assets" / "templates" / "ui"

SATURATION_MASK_THRESHOLD = 100
ROTATION_STEP_DEGREES = 15
# TM_SQDIFF_NORMED: 0 = perfect match, 1 = worst.
MATCH_THRESHOLD = 0.35

# Loose HSV band for the arrow's blue color family, used as a first-pass
# filter before shape matching. Without this, grayscale-only shape
# matching can false-positive on similarly-patterned but differently
# colored features -- confirmed happening against the map's gold/orange
# compass-rose decoration, which apparently has a similar enough grayscale
# brightness pattern to score well on shape alone.
COLOR_FILTER_LOWER = np.array([0, 90, 60])
COLOR_FILTER_UPPER = np.array([179, 255, 255])
COLOR_CANDIDATE_MIN_AREA = 4
COLOR_CANDIDATE_MAX_AREA = 200  # reject huge contiguous regions (lake, farmland) as single candidates
COLOR_CANDIDATE_PADDING = 14  # enough margin for the ~20x24 template to fit around a small blob
MAX_DRIFT_FROM_CANDIDATE = 10  # px -- reject matches straying far from their seed candidate

# The compass-rose decoration at the bottom-center of the map has near-
# identical color (hue/saturation) to the player arrow, confirmed via
# direct sampling -- color alone cannot tell them apart. But unlike the
# arrow, it never moves, so we just exclude its known fixed region
# (window-crop-relative coordinates, i.e. relative to window origin)
# entirely rather than trying to discriminate by appearance.
COMPASS_ROSE_EXCLUDE_ZONE = (320, 180, 460, 330)  # x1, y1, x2, y2 -- generous margin

# Search restricted to this box around the window origin, in screenshot
# pixels. This should match the real game window content size (~800x450
# at our standardized 1280x720 windowed resolution / ~1.6x display scale)
# -- NOT a generous margin, since anything beyond the real window edge is
# empty desktop that can produce false matches.
SEARCH_REGION_W = 800
SEARCH_REGION_H = 450


def _rotate(image: np.ndarray, angle: float) -> np.ndarray:
    h, w = image.shape[:2]
    center = (w / 2, h / 2)
    rot_mat = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(image, rot_mat, (w, h), flags=cv2.INTER_LINEAR)


class PlayerMarkerDetector:
    def __init__(self):
        template = cv2.imread(str(_ASSETS_DIR / "player_arrow.png"))
        if template is None:
            raise FileNotFoundError(f"Missing template: {_ASSETS_DIR / 'player_arrow.png'}")

        self._template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(template, cv2.COLOR_BGR2HSV)
        self._mask = (hsv[:, :, 1] > SATURATION_MASK_THRESHOLD).astype(np.uint8) * 255

        # Pre-compute rotated (template, mask) pairs once at init, not per call
        self._rotations = []
        for angle in range(0, 360, ROTATION_STEP_DEGREES):
            self._rotations.append((
                _rotate(self._template_gray, angle),
                _rotate(self._mask, angle),
            ))

    def find(self, screenshot, origin=None):
        """Returns (x, y, score) for the best match in absolute screenshot
        coordinates, or None if not found. Lower score = better match
        (TM_SQDIFF_NORMED convention).

        Two-stage: (1) color-filter to find blue-ish candidate blobs,
        rejecting differently-colored features like the gold compass rose
        outright; (2) run shape/rotation matching only in a small window
        around each candidate, to pin down the precise center and confirm
        it's actually arrow-shaped (not just some other blue pixel, e.g.
        deep water)."""
        search_img = screenshot
        offset_x, offset_y = 0, 0

        if origin is not None:
            x1 = max(origin.x, 0)
            y1 = max(origin.y, 0)
            x2 = min(origin.x + SEARCH_REGION_W, screenshot.shape[1])
            y2 = min(origin.y + SEARCH_REGION_H, screenshot.shape[0])
            search_img = screenshot[y1:y2, x1:x2]
            offset_x, offset_y = x1, y1

        hsv = cv2.cvtColor(search_img, cv2.COLOR_BGR2HSV)
        color_mask = cv2.inRange(hsv, COLOR_FILTER_LOWER, COLOR_FILTER_UPPER)

        ex1, ey1, ex2, ey2 = COMPASS_ROSE_EXCLUDE_ZONE
        ex1, ey1 = max(0, ex1), max(0, ey1)
        ex2 = min(color_mask.shape[1], ex2)
        ey2 = min(color_mask.shape[0], ey2)
        color_mask[ey1:ey2, ex1:ex2] = 0

        contours, _ = cv2.findContours(color_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        candidates = [
            c for c in contours
            if COLOR_CANDIDATE_MIN_AREA <= cv2.contourArea(c) <= COLOR_CANDIDATE_MAX_AREA
        ]
        if not candidates:
            return None

        search_gray = cv2.cvtColor(search_img, cv2.COLOR_BGR2GRAY)
        pad = COLOR_CANDIDATE_PADDING

        # Collect ALL candidate matches (not just the single best), so we
        # can reject any that land in the exclusion zone and fall back to
        # the next-best -- a match's padded search window can still reach
        # into the excluded zone even if its seed contour didn't, so we
        # must check the FINAL position, not just where contours were found.
        all_matches = []

        for contour in candidates:
            bx, by, bw, bh = cv2.boundingRect(contour)
            candidate_cx, candidate_cy = bx + bw / 2, by + bh / 2

            wx1 = max(0, bx - pad)
            wy1 = max(0, by - pad)
            wx2 = min(search_gray.shape[1], bx + bw + pad)
            wy2 = min(search_gray.shape[0], by + bh + pad)
            window = search_gray[wy1:wy2, wx1:wx2]

            for tmpl, mask in self._rotations:
                th, tw = tmpl.shape
                if window.shape[0] < th or window.shape[1] < tw:
                    continue
                result = cv2.matchTemplate(window, tmpl, cv2.TM_SQDIFF_NORMED, mask=mask)
                min_val, _, min_loc, _ = cv2.minMaxLoc(result)
                cx = wx1 + min_loc[0] + tw // 2
                cy = wy1 + min_loc[1] + th // 2

                drift = ((cx - candidate_cx) ** 2 + (cy - candidate_cy) ** 2) ** 0.5
                if drift > MAX_DRIFT_FROM_CANDIDATE:
                    continue  # matched too far from its own seed candidate -- likely wandered

                all_matches.append((min_val, cx, cy))

        if not all_matches:
            return None

        all_matches.sort(key=lambda m: m[0])

        ex1, ey1, ex2, ey2 = COMPASS_ROSE_EXCLUDE_ZONE
        for score, cx, cy in all_matches:
            if ex1 <= cx <= ex2 and ey1 <= cy <= ey2:
                continue  # this match's center lands in the excluded zone, skip it
            if score > MATCH_THRESHOLD:
                return None  # remaining matches are all worse than threshold
            return cx + offset_x, cy + offset_y, score

        return None
