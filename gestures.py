"""Pure, time-driven recognition on mirrored image coordinates in pixels."""
from collections import deque
from math import atan2, degrees, dist

import numpy as np


DIRECTIONS = ("right", "down-right", "down", "down-left",
              "left", "up-left", "up", "up-right")


def palm(p):
    center = p[[0, 5, 9, 13, 17]].mean(axis=0)
    size = max(dist(p[0], p[9]), dist(p[5], p[17]), 1)
    return center, size


def pose(p, dragging=False):
    center, size = palm(p)
    gap = dist(p[4], p[8]) / size
    if gap < (0.48 if dragging else 0.26):
        if dragging or dist(p[8], center) > 0.68 * size:
            return "pinch"
        return "neutral"
    # A straight index projects well past its PIP. Other fingers must curl.
    if (dist(p[8], p[5]) < 0.8 * size or
            dist(p[8], p[0]) < dist(p[6], p[0]) + 0.34 * size or
            any(dist(p[i], p[0]) > dist(p[i-2], p[0]) + 0.12*size
                for i in (12, 16, 20))):
        return "neutral"
    x, y = p[8] - p[5]
    sector = degrees(atan2(y, x)) / 45
    if abs(sector-round(sector)) > 0.44:
        return "ambiguous"
    return DIRECTIONS[round(sector) % 8]


class Recognizer:
    def __init__(self, cfg):
        self.c = cfg
        self.history = deque()
        self.label = "idle"
        self.pending = None
        self.confirmed = 0
        self.locked = False
        self.neutral_since = None
        self.until = 0
        self.last_seen = None
        self.anchor = None
        self.dragging = False
        self.point = None
        self.previous = None

    def release(self, now):
        self.locked = True
        self.until = now + self.c.cooldown
        self.neutral_since = self.pending = None
        self.history.clear()
        self.dragging = False
        return "release"

    def neutral(self, now):
        if self.neutral_since is None:
            self.neutral_since = now
        if now - self.neutral_since >= self.c.release:
            self.locked = False

    def clap(self, hands, now):
        (a, sa), (b, sb) = sorted(map(palm, hands), key=lambda pair: pair[0][0])
        size = (sa+sb)/2
        gap = dist(a, b)/size
        self.label = "two hands"
        if gap > 2.35:
            self.neutral(now)
        else:
            self.neutral_since = None
        while self.history and now-self.history[0][0] > self.c.clap_window:
            self.history.popleft()
        if self.locked or now < self.until:
            return
        if gap <= 1.32:
            for then, left, right, scale in self.history:
                elapsed = now-then
                if (elapsed >= 0.06 and 0.65 < size/scale < 1.55 and
                        (a[0]-left[0]) > 0.52*scale and
                        (right[0]-b[0]) > 0.52*scale and
                        (right[0]-left[0]-b[0]+a[0]) > 3.5*elapsed*scale):
                    self.label = "clap"
                    self.release(now)
                    return "clap"
        if (b[0]-a[0]) > 2.35*size:
            self.history.append((now, a, b, size))

    def update(self, hands, now, hwnd, dimensions):
        """Return at most one command. dimensions is (width, height)."""
        if self.pending and (hwnd != self.anchor or now-self.confirmed > min(.15, self.c.lost)):
            self.pending = None
        if self.last_seen is not None and now-self.last_seen > self.c.lost:
            self.history.clear()
            self.pending = self.neutral_since = None
            if self.dragging:
                self.label = "lost"
                return self.release(now)
        if self.dragging and (self.anchor != hwnd or len(hands) > 1):
            self.label = "cancel"
            return self.release(now)
        if not hands:
            self.label = "lost" if self.dragging else "idle"
            self.neutral_since = None
            return
        self.last_seen = now
        if len(hands) == 2:
            self.pending = None
            return self.clap(hands, now)
        self.history.clear()
        p = hands[0]
        self.label = pose(p, self.dragging)
        center, size = palm(p)
        pinch = (p[4]+p[8]) / (2*np.asarray(dimensions))
        jumped = self.previous is not None and dist(center, self.previous) > size
        self.previous = center
        if self.dragging:
            if self.label != "pinch" or jumped:
                return self.release(now)
            self.point = 0.45*self.point + 0.55*pinch
            return "move"
        if self.label == "neutral":
            self.neutral(now)
            return
        self.neutral_since = None
        if self.label == "ambiguous":
            return
        if self.locked or now < self.until or not hwnd:
            self.pending = None
            return
        self.confirmed = now
        if self.pending != self.label or self.anchor != hwnd or jumped:
            self.pending, self.since, self.anchor = self.label, now, hwnd
            return
        grabbing = self.label == "pinch"
        if now-self.since < (self.c.pinch_hold if grabbing else self.c.point_hold):
            return
        self.release(now)
        if grabbing:
            self.dragging = True
            self.point = pinch
            return "grab"
        return self.label
