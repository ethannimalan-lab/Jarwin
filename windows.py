"""Win32 bindings and foreground-window policy for Windows 11."""
import ctypes as ct
from ctypes import wintypes as w
import os
from threading import Thread, Event

user = ct.WinDLL("user32", use_last_error=True)


def bind(name, result, *args):
    fn = getattr(user, name)
    fn.restype, fn.argtypes = result, args
    return fn


class Monitor(ct.Structure):
    _fields_ = [("size", w.DWORD), ("screen", w.RECT), ("work", w.RECT),
                ("flags", w.DWORD)]


class Key(ct.Structure):
    _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD),
                ("time", w.DWORD), ("extra", ct.c_size_t)]


class Input(ct.Structure):
    # INPUT's union is as large as MOUSEINPUT.
    _fields_ = [("kind", w.DWORD), ("key", Key), ("padding", ct.c_byte * 8)]


foreground = bind("GetForegroundWindow", w.HWND)
pid_of = bind("GetWindowThreadProcessId", w.DWORD, w.HWND, ct.POINTER(w.DWORD))
class_name = bind("GetClassNameW", ct.c_int, w.HWND, w.LPWSTR, ct.c_int)
monitor_of = bind("MonitorFromWindow", w.HANDLE, w.HWND, w.DWORD)
monitor_info = bind("GetMonitorInfoW", w.BOOL, w.HANDLE, ct.POINTER(Monitor))
get_rect = bind("GetWindowRect", w.BOOL, w.HWND, ct.POINTER(w.RECT))
maximized = bind("IsZoomed", w.BOOL, w.HWND)
show = bind("ShowWindow", w.BOOL, w.HWND, ct.c_int)
position = bind("SetWindowPos", w.BOOL, w.HWND, w.HWND, ct.c_int, ct.c_int,
                ct.c_int, ct.c_int, w.UINT)
send = bind("SendInput", w.UINT, w.UINT, ct.POINTER(Input), ct.c_int)
dpi_aware = bind("SetProcessDpiAwarenessContext", w.BOOL, w.HANDLE)
register = bind("RegisterHotKey", w.BOOL, w.HWND, ct.c_int, w.UINT, w.UINT)
unregister = bind("UnregisterHotKey", w.BOOL, w.HWND, ct.c_int)
post = bind("PostThreadMessageW", w.BOOL, w.DWORD, w.UINT, w.WPARAM, w.LPARAM)


def checked(ok):
    if not ok:
        raise ct.WinError(ct.get_last_error())


def target(desktop=False):
    hwnd = foreground()
    pid = w.DWORD()
    if not hwnd or not pid_of(hwnd, ct.byref(pid)) or pid.value == os.getpid():
        return None
    name = ct.create_unicode_buffer(256)
    if not class_name(hwnd, name, len(name)):
        return None
    if not desktop and name.value in ("Progman", "WorkerW", "Shell_TrayWnd",
                                       "Shell_SecondaryTrayWnd", "MultitaskingViewFrame"):
        return None
    return hwnd


def shortcut(key):
    if any(user.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92)):
        raise RuntimeError("Release modifier keys")
    keys = (Input * 4)(Input(1, Key(91)), Input(1, Key(key)),
                       Input(1, Key(key, 0, 2)), Input(1, Key(91, 0, 2)))
    count = send(4, keys, ct.sizeof(Input))
    if count != 4:
        if count:
            releases = (Input * 2)(keys[2], keys[3])
            send(2, releases, ct.sizeof(Input))
        raise RuntimeError("Windows blocked shortcut")


def work_area(hwnd):
    info = Monitor(ct.sizeof(Monitor))
    checked(monitor_info(monitor_of(hwnd, 2), ct.byref(info)))
    r = info.work
    return r.left, r.top, r.right, r.bottom


def corner(area, action):
    l, t, r, b = area
    x, y = (l+r)//2, (t+b)//2
    l, r = (l, x) if "left" in action else (x, r)
    t, b = (t, y) if "up" in action else (y, b)
    return l, t, r-l, b-t


class Windows:
    def __init__(self, gain, dry=False):
        self.gain, self.dry = gain, dry
        self.drag = None
        self.last = "-"

    def execute(self, action, hwnd, point=None):
        if action == "release":
            self.drag = None
            return
        if self.dry:
            self.last = f"Test {action}"
            return True
        if not hwnd or hwnd != target(action == "clap"):
            self.drag = None
            return
        if action == "move":
            if self.drag is None or self.drag[0] != hwnd:
                return
            _, origin, x, y, width, height, area = self.drag
            l, t, r, b = area
            dx, dy = (point - origin) * self.gain
            left = max(l-width+80, min(r-80, round(x+dx*(r-l))))
            top = max(t, min(b-42, round(y+dy*(b-t))))
            checked(position(hwnd, None, left, top, 0, 0, 0x15))  # no resize, Z order or focus change
        elif action in ("clap", "left", "right"):
            shortcut({"clap": 68, "left": 37, "right": 39}[action])
        elif action in ("up", "down"):
            show(hwnd, 3 if action == "up" else 6)
        else:
            area = work_area(hwnd)
            if maximized(hwnd):
                show(hwnd, 9)
            if action == "grab":
                rect = w.RECT()
                checked(get_rect(hwnd, ct.byref(rect)))
                self.drag = (hwnd, point, rect.left, rect.top,
                             rect.right-rect.left, rect.bottom-rect.top, area)
            elif action in ("up-left", "up-right", "down-left", "down-right"):
                checked(position(hwnd, None, *corner(area, action), 0x14))
            else:
                raise ValueError(action)
        self.last = action
        return True


class Shortcuts:
    """A dedicated message queue keeps OpenCV's event loop from consuming hotkeys."""
    def __init__(self, scroll_notches=0, scroll_speed=1.5, mouse_mode=False):
        self.mouse_mode = mouse_mode
        self.scroll_speed = scroll_speed
        self.scroll_notches = scroll_notches
        self.ready = Event()
        self.quit = Event()
        self.state = (False, 0)
        self.error = None
        self.thread = Thread(target=self.listen, daemon=True)

    def listen(self):
        ids = []
        try:
            bindings = [(i, key, ord(key)) for i, key in enumerate("GXQ", 1)]
            bindings.append((7, "M", ord("M")))
            if self.scroll_notches:
                bindings.extend([(4, "I", ord("I")), (5, "=", 0xBB), (6, "-", 0xBD)])
            for i, key, vk in bindings:
                if not register(None, i, 0x4003, vk):  # Ctrl+Alt, no repeat
                    self.error = f"Ctrl+Alt+{key} unavailable"
                    return
                ids.append(i)
            self.ready.set()
            msg = w.MSG()
            while user.GetMessageW(ct.byref(msg), None, 0, 0) > 0:
                if msg.message == 0x312:
                    if msg.wParam in (5, 6):
                        delta = .25 if msg.wParam == 5 else -.25
                        self.scroll_speed = max(.25, min(4, self.scroll_speed + delta))
                        continue
                    if msg.wParam == 4:
                        self.scroll_notches *= -1
                        continue
                    enabled, version = self.state
                    if msg.wParam == 7:
                        self.mouse_mode = not self.mouse_mode
                        self.state = (enabled, version+1)
                        continue
                    self.state = (msg.wParam == 1 and not enabled, version+1)
                    if msg.wParam == 3:
                        return
        finally:
            for i in ids:
                unregister(None, i)
            self.quit.set()
            self.ready.set()

    def __enter__(self):
        self.thread.start()
        self.ready.wait()
        if self.error:
            raise RuntimeError(self.error)
        return self

    def __exit__(self, *args):
        if self.thread.is_alive():
            post(self.thread.native_id, 0x12, 0, 0)
            self.thread.join(timeout=1)

def window_title(hwnd):
    if not hwnd:
        return "None selected"
    title = ct.create_unicode_buffer(256)
    get_title(hwnd, title, len(title))
    return title.value.strip() or "Untitled window"


get_title = bind("GetWindowTextW", ct.c_int, w.HWND, w.LPWSTR, ct.c_int)


window_at = bind("WindowFromPoint", w.HWND, w.POINT)
cursor_pos = bind("GetCursorPos", w.BOOL, ct.POINTER(w.POINT))


class Mouse:
    def __init__(self, dry, scroll_notches=-1):
        self.dry = dry
        self.scroll_notches = scroll_notches
        self.held = False
        self.last = None
        self.width = user.GetSystemMetrics(0)
        self.height = user.GetSystemMetrics(1)

    def button(self, flags, data=0):
        if not self.dry:
            event = Input()
            # MOUSEINPUT stores signed wheel delta in mouseData, then dwFlags.
            ct.c_int32.from_buffer(event, Input.key.offset+8).value = data
            w.DWORD.from_buffer(event, Input.key.offset+12).value = flags
            checked(send(1, ct.byref(event), ct.sizeof(Input)) == 1)

    def close(self):
        if self.held:
            self.button(4)
            self.held = False

    def execute(self, action, pos):
        if action == "release":
            self.close()
            return "Released"
        wheel = action in ("scroll up", "scroll down")
        if wheel:
            if self.held or not self.scroll_notches:
                return
            steps = self.scroll_notches * (1 if action == "scroll up" else -1)
            action = "scroll up" if steps > 0 else "scroll down"
        if action in ("press", "tap"):
            self.execute("move", pos)
        x, y = round(pos[0]*(self.width-1)), round(pos[1]*(self.height-1))
        if action == "move":
            if not self.dry:
                checked(user.SetCursorPos(x, y))
            self.last = (x,y)
            return
        if self.dry:
            self.held = action == "press"
            return "Test " + action
        point = w.POINT()
        checked(cursor_pos(ct.byref(point)))
        hwnd = window_at(point)
        pid = w.DWORD()
        if (self.last != (point.x,point.y) or not hwnd or not pid_of(hwnd,ct.byref(pid))
                or pid.value == os.getpid() or not foreground()):
            return "Skipped: aim outside preview"
        if any(user.GetAsyncKeyState(k) & 0x8000 for k in (1,2,16,17,18,91,92)):
            return "Skipped: release keys and buttons"
        if wheel:
            if not target():
                return "Skipped: focus the page"
            self.button(0x0800, 120*steps)  # MOUSEEVENTF_WHEEL
            return action
        if action in ("press", "tap"):
            self.button(2)
            self.held = True
            if action == "tap":
                self.close()
                return "Light click"
            return "Left down"
        self.button(8)
        self.button(16)
        return "Right click"
