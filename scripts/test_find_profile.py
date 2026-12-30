"""
Run with Albion freshly teleported to an island (character at spawn):

    python scripts/test_find_profile.py

Tries every saved profile in config/profiles/ in turn, applying each
one's waypoints and checking plot_1 for a real popup. Reports which
profile (if any) matched.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from albion_bot.game.window import GameWindow
from albion_bot.game.profile import list_profiles
from albion_bot.game.verification import find_matching_profile
from albion_bot.vision.detector import PopupDetector


def main():
    profiles = list_profiles()
    if not profiles:
        print("No profiles found in config/profiles/. Run calibrate.py first.")
        return

    print(f"Found {len(profiles)} profile(s): {[p.name for p in profiles]}")

    window = GameWindow()
    print("Confirming game window is visible (fresh detection, no stale cache)...")
    window.require_fresh_origin()
    print(f"Window origin confirmed: ({window.origin.x}, {window.origin.y}), score {window.origin.score:.4f}")
    detector = PopupDetector()

    matched = find_matching_profile(window, profiles, detector)

    if matched:
        print(f"MATCHED profile: {matched.name}")
        print(f"  {len(matched.waypoints)} waypoints, {len(matched.zone_points)} zones")
    else:
        print("No profile matched this island.")


if __name__ == "__main__":
    main()
