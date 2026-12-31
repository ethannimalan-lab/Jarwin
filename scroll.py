"""Recognize one vertical wheel gesture per open-hand stroke."""
from collections import deque
from math import dist


class Flick:
    def __init__(self):
        self.samples = deque(maxlen=24)
        self.moving = False
        self.fired = None
        self.still = None

    def update(self, p, center, size, now):
        """Return a wheel action once. While moving, keep the cursor parked."""
        if self.fired is not None:
            # Absorb the return stroke, even if the fingers curl on the way back.
            if self.still is None or dist(center, self.still[1]) > .12*size:
                self.still = now, center
            if now-self.fired >= .32 and (now-self.still[0] >= .13 or
                                          now-self.fired >= .90):
                self.__init__()
            return

        # Require an open hand, not just a vertically moving index finger.
        if (min(dist(p[4], p[i]) for i in (8, 12)) < .45*size or
                any(dist(p[i], p[0])-dist(p[i-2], p[0]) < .18*size
                    for i in (8, 12, 16, 20))):
            self.__init__()
            return

        while self.samples and now-self.samples[0][0] > .20:
            self.samples.popleft()
        self.samples.append((now, center, p[0, 1], size))
        self.moving = False
        for index, (then, start, wrist_y, scale) in enumerate(self.samples):
            dt = now-then
            if dt <= 0 or not .75 < size/scale < 1.33:
                continue
            dx, dy = center-start
            travel = abs(dy)/scale
            wrist = p[0, 1]-wrist_y
            if (abs(dy) < 1.6*abs(dx) or wrist*dy <= 0
                    or abs(wrist) < .6*abs(dy)):
                continue
            if travel >= max(.09, 2.1*dt):
                self.moving = True
            if travel < max(.60, 3.5*dt) or dt < .045:
                continue
            # A single tracking jump can cover the distance instantly.
            # Require an intermediate sample along this stroke.
            if any(.08 < (self.samples[i][1][1]-start[1])/dy < .92
                   for i in range(index+1, len(self.samples)-1)):
                self.fired = now
                self.samples.clear()
                return "scroll up" if dy < 0 else "scroll down"
