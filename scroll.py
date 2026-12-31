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

    def update(self, y, now, speed):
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
        # The neutral band gates motion; measure from the original fist height.
        distance = min(1, abs(delta)/(self.size + self.dead_zone))
        interval = 1 / (10 * distance * speed)
        if self.last_tick is not None and self.direction in (0, direction):
            due = self.last_tick + interval
            if now < due - 1e-6:
                return
            # Preserve fractional frames without accumulating a backlog.
            self.last_tick = due if self.direction and now-due < interval else now
        else:
            self.last_tick = now
        self.direction = direction
        return self.label
