"""
Run with the island map open:

    python scripts/debug_player_marker.py

Reports the best match score/location/rotation found, and saves an
annotated screenshot showing where it landed.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import cv2

from albion_bot.game.window import GameWindow
from albion_bot.vision import player_marker
from albion_bot.vision.player_marker import PlayerMarkerDetector

print("Imported player_marker from:", player_marker.__file__)
print("COMPASS_ROSE_EXCLUDE_ZONE:", player_marker.COMPASS_ROSE_EXCLUDE_ZONE)
print("COLOR_FILTER_LOWER:", player_marker.COLOR_FILTER_LOWER)
print("COLOR_FILTER_UPPER:", player_marker.COLOR_FILTER_UPPER)

window = GameWindow()
window.refresh()
screenshot = window.screenshot
origin = window.origin
print(f"Origin: ({origin.x}, {origin.y})")

detector = PlayerMarkerDetector()
result = detector.find(screenshot, origin)

if result is None:
    print("Player marker NOT found")
else:
    x, y, score = result
    print(f"Player marker at (absolute): ({x}, {y}), score={score:.4f} (lower=better)")
    out = screenshot.copy()
    cv2.circle(out, (x, y), 8, (0, 0, 255), 2)
    cv2.imwrite("debug_player_marker_result.png", out)
    print("Saved debug_player_marker_result.png")
