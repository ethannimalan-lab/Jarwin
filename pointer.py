"""Finger mouse recognition. Coordinates are mirrored by the camera pipeline."""
from math import dist
import numpy as np
from gestures import palm


class Pointer:
    def __init__(self):
        self.label = "idle"
        self.pos = None
        self.pending = None
        self.aim = None
        self.previous = None
        self.last = None
        self.ready = False
        self.until = 0

    def update(self, hands, t, dimensions):
        if len(hands) != 1:
            self.__init__()
            return
        p = hands[0]
        center, size = palm(p)
        if (self.last is None or t-self.last > .18 or
                dist(center, self.previous) > size):
            self.__init__()
        self.last, self.previous = t, center
        index, middle = (dist(p[4], p[i])/size for i in (8,12))
        if min(index, middle) > .47 and dist(p[8], p[5]) > .75*size:
            self.pending = None
            if self.aim is None:
                self.aim = t
            self.ready = t-self.aim >= .18 and t >= self.until
            self.label = "aim" if self.ready else "steady"
            point = np.clip((p[8]/dimensions - .16)/.68, 0, 1)
            if self.pos is None:
                self.pos = point
            else:
                delta = dist(point, self.pos)
                if delta > .002:
                    self.pos += min(.8, .22+5*delta)*(point-self.pos)
            return "move"
        self.aim = None
        self.label = "paused"
        if not self.ready:
            return
        if min(index, middle) < .24 and abs(index-middle) > .09:
            action = "left click" if index < middle else "right click"
            self.label = action
            if action != self.pending:
                self.pending, self.start = action, t
            elif t-self.start >= .13:
                self.ready = False
                self.until = t+.35
                self.pending = None
                return action
        else:
            self.pending = None
            if min(index, middle) > .47:
                self.ready = False
