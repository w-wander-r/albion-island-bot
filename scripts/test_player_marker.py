"""
Run with the island map open ('N' key):

    python scripts/test_player_marker.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import cv2

from albion_bot.game.window import GameWindow
from albion_bot.vision.player_marker import PlayerMarkerDetector


def main():
    window = GameWindow()
    screenshot = window.refresh()
    origin = window.origin

    detector = PlayerMarkerDetector()
    result = detector.find(screenshot, origin)

    if result is None:
        print("Player marker NOT found")
        return

    x, y, score = result
    print(f"Player marker at (absolute): ({x}, {y}), score={score:.4f} (lower=better)")

    out = screenshot.copy()
    cv2.circle(out, (x, y), 8, (0, 0, 255), 2)
    cv2.imwrite("player_marker_result.png", out)
    print("Saved player_marker_result.png")


if __name__ == "__main__":
    main()
