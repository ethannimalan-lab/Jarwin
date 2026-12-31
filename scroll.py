"""Separate pinched vertical flicks from clicks and drags before mouse-down."""
from math import dist


class PinchStroke:
    def __init__(self, center, size, t):
        self.size = size
        self.start = self.last = t
        self.origin = self.previous = center
        self.velocity = None
        self.earlier = None
        self.peak = 0
        self.max_step = 0
        self.moved = False
        self.scrolled = False
        self.rest = None

    def update(self, center, t):
        if self.scrolled and self.rest is not None:
            # Ignore the return stroke. A brief stop arms another flick in
            # the same pinch, but never a click or drag.
            since, anchor = self.rest
            if dist(anchor, center) > .12*self.size:
                self.rest = t, center
            elif t-since >= .15:
                self.__init__(center, self.size, t)
                self.scrolled = True
            return

        dt = t-self.last
        if dt < .024:
            return
        # Velocities refer to interval midpoints. Use actual camera times
        # and a fixed palm scale to avoid manufacturing acceleration on zoom.
        x, y = (center-self.origin)/self.size
        vx, vy = (center-self.previous)/(self.size*dt)
        self.last, self.previous = t, center
        old = self.velocity
        self.velocity = vy, dt
        self.max_step = max(self.max_step, abs(vy*dt))
        self.moved |= bool(max(abs(x), abs(y)) > .22)
        vertical = abs(y) > 1.5*abs(x)
        if old is not None:
            speed, interval = old
            acceleration = (vy-speed)*2/(interval+dt)
            # At high FPS the rise may span two velocity intervals. Keep
            # the minimum speed change large enough to reject tracking jitter.
            rise = abs(vy-speed)
            if self.earlier is not None and dt+interval <= .10:
                rise = max(rise, abs(vy-self.earlier))
            self.earlier = speed
            if (vertical and abs(vy) >= 2.8 and abs(vy) > 1.5*abs(vx)
                    and vy*y > 0 and acceleration*vy > 0
                    and abs(acceleration) >= 16 and rise >= 1.6):
                if not self.peak:
                    self.launch = t
                if abs(vy) > abs(self.peak):
                    self.peak = vy
            if self.peak:
                sign = 1 if self.peak > 0 else -1
                if t-self.launch > .24:
                    self.peak = 0
                # Require travel across multiple samples, not a single jump.
                elif (vertical and sign*y >= .36 and acceleration*sign <= -14
                      and sign*vy <= .58*abs(self.peak)
                      and abs(y) - self.max_step >= .065):
                    self.scrolled = True
                    self.rest = t, center
                    return "scroll down" if sign > 0 else "scroll up"

        if not self.scrolled and not self.peak:
            if (abs(x) >= .22 and not vertical) or (
                    abs(y) >= .24 and abs(vy) < 2.8 and self.max_step < .22):
                return "press"
            if t-self.start >= .5:
                return "press"
