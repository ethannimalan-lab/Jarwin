"""Index fingertip tracking in mirrored image coordinates."""
from math import dist
import numpy as np
from gestures import palm


class Pointer:
    def __init__(self):
        self.label = "idle"
        self.pos = self.previous = self.last = None
        self.pending = self.aim = None
        self.ready = self.held = False

    def reset(self):
        release = self.held
        self.__init__()
        return "release" if release else None

    def update(self, hands, t, dimensions):
        if len(hands) != 1:
            return self.reset()
        p = hands[0]
        center, size = palm(p)
        if self.last is not None and (t-self.last > .18 or dist(center,self.previous) > size):
            return self.reset()
        self.last, self.previous = t, center
        gap = dist(p[4],p[8])/size
        middle = dist(p[4],p[12])/size
        point = np.clip((p[8]/dimensions - .16)/.68, 0, 1)

        if self.held:
            if gap > .42:
                return self.reset()
            # Ignore small tremors during taps, then follow the fingertip continuously.
            if self.label == "held" and dist(point,self.origin) < .012:
                return
            self.label = "dragging"
        else:
            self.label = "aim"
            if min(gap,middle) > .43:
                if self.aim is None:
                    self.aim = t
                self.ready = t-self.aim >= .10
            else:
                self.aim = None
            action = None
            if self.ready and gap < .24:
                action = "press"
            elif self.ready and middle < .22 and gap > .32:
                action = "right click"
            if action != self.pending:
                self.pending, self.start = action, t
            if action and t-self.start >= (.05 if action == "press" else .15):
                self.ready = False
                self.pending = None
                self.held = action == "press"
                self.origin = point
                self.label = "held" if self.held else action
                self.pos = point
                return action
        if self.pos is None:
            self.pos = point
        else:
            delta = dist(point,self.pos)
            if delta > .0015:
                self.pos += min(.85,.32+6*delta)*(point-self.pos)
        return "move"
