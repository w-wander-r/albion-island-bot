"""
Interactive profile calibration tool.

Run with Albion open, windowed, at 1280x720, freshly teleported to the
island you want to calibrate (character at spawn, unmoved):

    python scripts/calibrate.py <profile_name>

Two phases:

  PHASE 1 -- Waypoints (optional): click points to walk the character from
  spawn toward wherever the yard becomes visible. IMPORTANT: each click is
  actually EXECUTED in-game (not just recorded) and the view is
  re-captured live before the next click, so you're always calibrating
  against what the camera genuinely looks like after real movement --
  matching exactly what happens during replay. Skip entirely ('s') if the
  yard is already visible right at spawn.

  PHASE 2 -- Interaction points: click plot_1 through plot_9 (the yard
  zones, in whatever order you want the bot to visit them), then bank.
  These are recorded only (not executed), since we don't want to actually
  trigger popups/bank windows mid-calibration.

Controls throughout:
    u        undo last point (phase 2 only -- phase 1 clicks are live and
             can't be undone once executed; use 's' to restart if needed)
    n        next phase (waypoints -> zones) / finish (during zones)
    s        skip remaining waypoints / restart phase 1
    q / ESC  abort without saving
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import cv2

from albion_bot.game.window import GameWindow
from albion_bot.game.profile import Waypoint, Point, save_profile

WINDOW_NAME = "Calibration - see console for controls"
ZONE_LABELS = [f"plot_{i}" for i in range(1, 10)] + ["bank"]

clicks: list[tuple[int, int]] = []
pending_click: list[tuple[int, int]] = []  # phase 2 only, buffered for the render loop


def on_mouse_zones(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        clicks.append((x, y))
        label = ZONE_LABELS[len(clicks) - 1] if len(clicks) <= len(ZONE_LABELS) else "extra"
        print(f"[zones] point {len(clicks)} [{label}]: ({x}, {y})")


def on_mouse_waypoint(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        pending_click.clear()
        pending_click.append((x, y))


def run_waypoint_phase(window: GameWindow) -> list[Waypoint]:
    print("\n=== PHASE 1: waypoints (LIVE) ===")
    print("Click a point on clearly empty ground to walk there. The click is")
    print("executed immediately and the view refreshes after a 2s settle delay.")
    print("Avoid clicking on the portal banner, chests, or any interactive object --")
    print("only plain ground/path, since this actually triggers movement.")
    print("Press 's' to skip/finish waypoints, 'q' to abort.\n")

    waypoints: list[Waypoint] = []
    screenshot = window.refresh()
    origin = window.origin

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(WINDOW_NAME, on_mouse_waypoint)

    while True:
        frame = screenshot.copy()
        cv2.putText(frame, f"PHASE 1: waypoint {len(waypoints)+1} (s=finish, q=abort)",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.imshow(WINDOW_NAME, frame)

        key = cv2.waitKey(20) & 0xFF

        if pending_click:
            x, y = pending_click.pop()
            rel_x, rel_y = x - origin.x, y - origin.y
            print(f"Executing click at ({x},{y}) [rel ({rel_x},{rel_y})]...")
            window.click_absolute(x, y)
            time.sleep(2.0)
            waypoints.append(Waypoint(rel_x=int(rel_x), rel_y=int(rel_y), wait_seconds=2.0))
            print(f"Waypoint {len(waypoints)} recorded. Re-capturing view...")
            screenshot = window.refresh()
            origin = window.origin

        if key == ord('s'):
            break
        elif key == ord('q') or key == 27:
            print("Aborted.")
            cv2.destroyAllWindows()
            sys.exit(0)

    cv2.destroyAllWindows()
    return waypoints


def run_zone_phase(window: GameWindow) -> dict[str, Point]:
    print("\n=== PHASE 2: zones ===")
    print("Click plot_1 through plot_9, then bank. These are recorded only")
    print("(not executed), so it's safe to click precisely without triggering")
    print("popups mid-calibration.")
    print("Press 'n' when done to save, 'u' to undo, 'q' to abort.\n")

    clicks.clear()
    screenshot = window.refresh()
    origin = window.origin

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(WINDOW_NAME, on_mouse_zones)

    while True:
        frame = screenshot.copy()
        for i, (x, y) in enumerate(clicks):
            label = ZONE_LABELS[i] if i < len(ZONE_LABELS) else str(i + 1)
            cv2.circle(frame, (x, y), 5, (0, 0, 255), -1)
            cv2.putText(frame, label, (x + 8, y - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)

        next_label = ZONE_LABELS[len(clicks)] if len(clicks) < len(ZONE_LABELS) else "(extra)"
        cv2.putText(frame, f"PHASE 2: next={next_label} (n=finish, u=undo, q=abort)",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.imshow(WINDOW_NAME, frame)

        key = cv2.waitKey(20) & 0xFF
        if key == ord('u') and clicks:
            clicks.pop()
        elif key == ord('n'):
            break
        elif key == ord('q') or key == 27:
            print("Aborted.")
            cv2.destroyAllWindows()
            sys.exit(0)

    cv2.destroyAllWindows()

    points = {}
    for i, (x, y) in enumerate(clicks):
        label = ZONE_LABELS[i] if i < len(ZONE_LABELS) else f"extra_{i}"
        points[label] = Point(rel_x=int(x - origin.x), rel_y=int(y - origin.y))
    return points


def main():
    if len(sys.argv) < 2:
        print("Usage: python calibrate.py <profile_name>")
        return
    profile_name = sys.argv[1]

    print("Locating game window (fresh detection, no stale cache)...")
    window = GameWindow()
    window.require_fresh_origin()
    print(f"Window origin: ({window.origin.x}, {window.origin.y}), score {window.origin.score:.4f}")

    do_waypoints = input("Record waypoints? (y/n, 'n' if yard already visible at spawn): ").strip().lower()
    time.sleep(1)  # give user a moment to switch to Albion window before first click
    waypoints = run_waypoint_phase(window) if do_waypoints == 'y' else []

    points = run_zone_phase(window)

    path = save_profile(profile_name, waypoints, points)
    print(f"\nSaved profile with {len(waypoints)} waypoints and {len(points)} points to {path}")


if __name__ == "__main__":
    main()