"""Native sticky Alt+Tab. Never leave a modifier held across camera frames."""
import ctypes as ct
from math import dist

from gestures import palm, pose
from windows import Input, Key, send, foreground, class_name, user


def press(*codes):
    if any(user.GetAsyncKeyState(k) & 0x8000 for k in (16,17,18,91,92)):
        raise RuntimeError("Release modifier keys")
    events = [Input(1, Key(k)) for k in codes]
    ups = [Input(1, Key(k, 0, 2)) for k in reversed(codes)]
    n = len(events)*2
    if send(n, (Input*n)(*events, *ups), ct.sizeof(Input)) != n:
        send(len(ups), (Input*len(ups))(*ups), ct.sizeof(Input))
        raise RuntimeError("Switcher shortcut blocked")


def switch_window():
    hwnd = foreground()
    name = ct.create_unicode_buffer(128)
    if hwnd and class_name(hwnd, name, len(name)) and name.value in (
            "MultitaskingViewFrame", "XamlExplorerHostIslandWindow", "TaskSwitcherWnd"):
        return hwnd


def two_up(p, size):
    return (all(p[i-2,1]-p[i,1] > .32*size for i in (8,12))
            and all(dist(p[i],p[0]) < dist(p[i-2],p[0])+.1*size for i in (16,20)))


class Selector:
    def __init__(self, dry):
        self.dry = dry
        self.active = False
        self.since = self.choice = self.handle = None
        self.hint = ""

    def close(self, accept=False):
        if self.active and not self.dry:
            current = switch_window()
            if current and current == self.handle:
                try:
                    press(13 if accept else 27)
                except RuntimeError:
                    print("Switcher still open. Release modifiers and press Esc.")
        self.active = False
        self.handle = self.choice = self.since = None
        self.hint = ""

    def update(self, hands, t, r):
        if not self.active:
            if (len(hands)!=1 or r.dragging or r.locked or t < r.until
                    or not two_up(hands[0], palm(hands[0])[1])):
                self.since = None
                self.hint = ""
                return False
            r.pending = None
            r.label = "V sign"
            if self.since is None or t-self.seen > .18:
                self.since = t
            self.seen = t
            self.hint = f"Open Alt+Tab: hold V sign {min(100,int((t-self.since)*150))}%"
            if t-self.since >= .67:
                if not self.dry:
                    press(17,18,9)
                self.active = True
                self.start = self.step = t
                self.origin = hands[0][0,0]
                self.since = None
                r.release(t)
            return True

        r.label = "Alt+Tab"
        self.hint = "V left/right   Pinch: select   Fist: cancel"
        if not self.dry:
            current = switch_window()
            if not self.handle and t-self.start < 1:
                self.handle = current
                return True
            if not self.handle or current != self.handle:
                self.close()
                r.release(t)
                return True
        if t-self.seen > .7 or t-self.start > 15:
            self.close()
            r.release(t)
            return True
        if len(hands)!=1:
            self.choice = None
            return True
        self.seen = t
        p = hands[0]
        center, size = palm(p)
        choice = None
        if pose(p) == "pinch":
            choice = "Select"
        elif all(dist(p[i],center) < .83*size for i in (8,12,16,20)):
            choice = "Cancel"
        elif two_up(p,size):
            delta = p[0,0]-self.origin
            if abs(delta) > .75*size and t-self.step > .45:
                if not self.dry:
                    press(39 if delta > 0 else 37)
                self.step = t
        if choice != self.choice:
            self.since, self.choice = t, choice
        if choice:
            self.hint = f"{choice}: keep holding..."
            if t-self.since >= .24:
                self.close(choice == "Select")
                r.release(t)
        return True
