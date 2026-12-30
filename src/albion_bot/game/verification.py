"""
Verifies whether a saved IslandProfile actually matches the island the
character is currently standing on.

We can't know in advance that a profile's coordinates are correct for
THIS island -- layouts vary, player-built docks vary, etc. So instead of
trusting a profile blindly, we apply its waypoints (walking toward the
yard), then click where plot_1 SHOULD be, and check whether a real plot
popup appears. If it does, the profile is confirmed correct for this
island. If not, we assume it doesn't match and the caller should try the
next profile (or give up and skip this island for now).

Caveat: an empty plot (no seed planted) shows no popup at all -- so this
verification could theoretically produce a false negative if plot_1
specifically happens to be empty at the moment we check. Acceptable for
now (all 9 zones being simultaneously empty is an edge case, and plot_1
being empty alone doesn't necessarily mean anything, but it's a known
limitation to revisit if false negatives show up in practice).
"""
import time

from albion_bot.vision.detector import PopupDetector
from .profile import IslandProfile


def apply_waypoints(window, profile: IslandProfile):
    for wp in profile.waypoints:
        window.click_relative(wp.rel_x, wp.rel_y)
        time.sleep(wp.wait_seconds)


def verify_profile(window, profile: IslandProfile, popup_detector: PopupDetector = None) -> bool:
    popup_detector = popup_detector or PopupDetector()

    if "plot_1" not in profile.points:
        return False

    apply_waypoints(window, profile)

    plot_1 = profile.points["plot_1"]
    window.click_relative(plot_1.rel_x, plot_1.rel_y)
    time.sleep(1.0)  # brief settle for the popup animation

    screenshot = window.refresh()
    matched = popup_detector.is_popup_open(screenshot)

    if matched:
        window.press_key("escape")
        time.sleep(0.3)

    return matched


def find_matching_profile(window, profiles: list[IslandProfile],
                           popup_detector: PopupDetector = None) -> IslandProfile | None:
    popup_detector = popup_detector or PopupDetector()
    for profile in profiles:
        if verify_profile(window, profile, popup_detector):
            return profile
    return None
