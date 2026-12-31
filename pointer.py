"""Index fingertip tracking in mirrored image coordinates."""
from math import dist
from collections import deque
import numpy as np
from gestures import palm
from scroll import PinchStroke


class Pointer:
    def __init__(self, light_taps=True, scrolling=True):
        self.light_taps = light_taps
        self.scrolling = scrolling
        self.stroke = None
        self.label = "idle"
        self.pos = self.previous = self.last = None
        self.pending = self.aim = None
        self.ready = self.held = False
        self.right_ready = False
        self.tap_time = None
        self.history = deque(maxlen=32)
        self.lock = None
        self.settle = 0

    def reset(self):
        release = self.held
        self.__init__(self.light_taps, self.scrolling)
        return "release" if release else None

    def finish(self, t):
        self.stroke = None
        self.held = self.ready = self.right_ready = False
        self.aim = self.pending = self.lock = self.tap_time = None
        self.settle = t + .07
        self.history.clear()

    def light_click(self, t, gap, middle, center, size):
        """A shallow pinch must close and rebound before it sends any input."""
        if not self.light_taps or not self.ready or self.lock is None:
            self.tap_time = None
            return False
        if self.tap_time is not None:
            if (t-self.tap_time > .19 or dist(center, self.tap_center) > .20*size
                    or (middle < gap and middle < .24)):
                self.tap_time = None
            elif gap >= max(.43, self.minimum+.11):
                return True
            else:
                self.minimum = min(gap, self.minimum)
        # Require a brisk closure of at least 42% of the opening. The
        # absolute cap also keeps a very wide initial spread from triggering it.
        dt = t-self.lock_time
        drop = self.open_gap-gap
        if (self.tap_time is None and 0 < dt <= .18 and drop >= max(.17, 1.65*dt)
                and gap <= min(.39, .58*self.open_gap) and middle > max(.26, gap)):
            self.tap_time, self.minimum, self.tap_center = t, gap, center
        return False

    def closing_motion(self, t, gap, center, size):
        """Walk back along the closing motion to the last pre-pinch cursor."""
        onset = None
        fast = False
        newer_gap = gap
        for sample in reversed(self.history):
            when, old_gap, palm_pos, aim = sample
            dt = t - when
            if dt <= 0 or dist(center, palm_pos) > .18*size:
                break
            drop = old_gap - gap
            speed = drop / dt  # palm lengths per second
            if dt <= .16 and drop >= .26 and speed >= 2.4:
                fast = True
            # Stop at the most recent plateau, not an older pointing target.
            if old_gap < newer_gap - .03 or (
                    onset is not None and old_gap <= newer_gap + .008):
                break
            if drop >= .10 and speed >= .65:
                onset = sample
            newer_gap = old_gap
        return onset, fast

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

        if self.stroke is not None:
            # The pinch is recognized but Windows has not received a button
            # event. Only a confirmed drag may switch to the held path below.
            action = self.stroke.update(center, t)
            if gap > .42:
                if self.stroke.scrolled:
                    self.label = "scroll end"
                elif self.stroke.moved or dist(center, self.origin) > .22*size:
                    self.label = "cancelled"
                    action = None
                else:
                    self.label = "clicked"
                    action = "tap"
                self.finish(t)
            elif action == "press":
                self.stroke = None
                self.held = True
                self.label = "held"
            elif self.stroke.scrolled:
                self.label = action or "scroll mode"
            elif self.stroke.peak:
                self.label = "brake to scroll"
            return action

        if self.held:
            if gap > .42:
                self.label = "dropped" if self.label == "dragging" else "clicked"
                self.finish(t)
                return "release"
            # Finger flexion should never drag a pressed button.
            if self.label == "held" and dist(center,self.origin) < .22*size:
                return
            self.label = "dragging"
            point = np.clip(self.lock + (center-self.origin)/(np.asarray(dimensions)*.68), 0, 1)
        else:
            if t < self.settle:
                return
            self.label = "aim"
            if gap > .43:
                if self.aim is None:
                    self.aim = t
                if t-self.aim >= .06:
                    self.ready = True
                    if middle > .43:
                        self.right_ready = True
            else:
                self.aim = None
            # Measure closure in palm lengths over a short time window.
            # Keep the cursor position from before the fingertip curled.
            while self.history and t-self.history[0][0] > .30:
                self.history.popleft()
            onset, rapid = self.closing_motion(t, gap, center, size)
            if self.ready and self.lock is None and self.pos is not None:
                if onset is not None:
                    self.lock_time, self.open_gap, _, aim = onset
                    self.lock = aim.copy()
                if self.lock is None and gap < .32:
                    self.lock = self.pos.copy()
                    self.lock_time, self.open_gap = t, gap
            if self.light_click(t, gap, middle, center, size):
                self.pos = self.lock.copy()
                self.finish(t)
                self.label = "light tap"
                return "tap"
            if self.lock is not None and gap > .32 and (
                    gap >= self.open_gap-.04 or t-self.lock_time > .35):
                self.lock = None
                self.tap_time = None
            fast = (self.light_taps and self.lock is not None and rapid
                    and gap < .31 and middle > gap+.08)
            action = None
            close = .29 if self.light_taps else .24
            if self.ready and (fast or (gap < close and gap < middle)):
                action = "press"
            elif self.right_ready and middle < .22 and gap > .32:
                action = "right click"
            if action != self.pending:
                self.pending, self.start = action, t
            press_hold = .05 if self.light_taps else .12
            if action and (fast or t-self.start >= (press_hold if action == "press" else .15)):
                self.ready = self.right_ready = False
                self.tap_time = None
                self.pending = None
                self.held = action == "press"
                self.origin = center.copy()
                self.label = "held" if self.held else action
                if self.held:
                    self.pos = self.lock.copy()
                    if self.scrolling:
                        self.held = False
                        self.stroke = PinchStroke(center, size, t)
                        self.label = "pinched"
                        return
                else:
                    self.finish(t)
                return action
            if self.lock is not None:
                self.label = "tap: reopen" if self.tap_time is not None else "aim locked"
                self.history.append((t,gap,center,self.lock.copy()))
                if dist(self.pos,self.lock) > 0:
                    self.pos = self.lock.copy()
                    return "move"
                return
        if self.pos is None:
            self.pos = point
        else:
            delta = dist(point,self.pos)
            if delta > .0015:
                self.pos += min(.85,.32+6*delta)*(point-self.pos)
        if not self.held:
            self.history.append((t,gap,center,self.pos.copy()))
        return "move"
