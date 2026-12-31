"""Vertical position control while a closed fist owns the pointer."""
from math import dist


class FistScroll:
    def __init__(self, y, size, now):
        self.home = y
        self.size = size
        self.dead_zone = .22 * size
        self.since = now
        self.active = False
        self.y = y
        self.direction = 0
        self.last_tick = None
        self.label = "closing fist"

    @staticmethod
    def closed(p, center, size, active=False):
        # A thumb can rest on either side of a fist. Require the index
        # and the other fingers to fold back toward the palm.
        radius = (.85 if active else .73) * size
        folded = [dist(p[i], center) < radius and
                  dist(p[i], p[0]) < dist(p[i-2], p[0]) + .12*size
                  for i in (8, 12, 16, 20)]
        return folded[0] and sum(folded) >= 3 and all(
            dist(p[i], center) < size for i in (8, 12, 16, 20))

    def update(self, y, now):
        self.y = y
        if now-self.since < .12:
            return
        self.active = True
        delta = y-self.home
        if abs(delta) <= self.dead_zone:
            self.direction = 0
            self.label = "scroll paused"
            return
        direction = 1 if delta > 0 else -1
        self.label = "scroll down" if direction > 0 else "scroll up"
        # Camera rows increase downward. Emit one wheel event at a time,
        # independent of frame rate, with no queued events after release.
        distance = min(1, (abs(delta)-self.dead_zone)/self.size)
        rate = 2 + 8*distance
        if (self.last_tick is not None and self.direction in (0, direction)
                and now-self.last_tick < 1/rate - 1e-6):
            return
        self.last_tick = now
        self.direction = direction
        return self.label
