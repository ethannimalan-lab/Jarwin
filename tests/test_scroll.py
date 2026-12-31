import ctypes as ct
from dataclasses import replace
import unittest
from unittest.mock import patch

from config import load
from pointer import Pointer
from tests.test_gestures import hand
from windows import Mouse, Input


class PinchScroll(unittest.TestCase):
    def setUp(self):
        self.begin()

    def begin(self, fps=30, size=52, scrolling=True):
        self.pointer = Pointer(scrolling=scrolling)
        self.size = size
        self.fps = fps
        self.t = 0
        self.events = []
        for _ in range(8):
            self.step(0, closed=False)
        self.aim = self.pointer.pos.copy()
        self.step(0)

    def step(self, y, x=0, closed=True):
        p = hand(-90, size=self.size, shape="open")
        if closed:
            p[4] = p[8]
        p += [x*self.size, y*self.size]
        action = self.pointer.update([p], self.t, (640,480))
        self.t += 1/self.fps
        if action and action != "move":
            self.events.append(action)
        return action

    def flick(self, direction=1, start=0, closed=True):
        # Smooth step: positive then negative acceleration, zero end speed.
        frames = round(.20*self.fps)
        for i in range(1, frames+3):
            u = min(1, i/frames)
            self.step(start + direction*u*u*(3-2*u), closed=closed)

    def test_accelerate_then_brake(self):
        for fps in (18,30,60):
            for size in (32,60,90):
                for direction, expected in ((-1, "scroll up"), (1, "scroll down")):
                    with self.subTest(fps=fps, size=size, direction=direction):
                        self.begin(fps,size)
                        self.flick(direction)
                        self.step(direction, closed=False)
                        self.assertEqual(self.events, [expected])
                        self.assertTrue((self.aim == self.pointer.pos).all())
                        self.assertFalse(self.pointer.held)

    def test_braking_is_required(self):
        for y in (.03,.13,.34,.62,.94):
            self.step(y)
        self.assertEqual(self.events, [])
        self.assertEqual(self.step(1.02), "scroll down")

    def test_constant_velocity_is_not_a_flick(self):
        for i in range(1,8):
            self.step(.14*i)
        self.step(.98)
        self.step(.98, closed=False)
        self.assertNotIn("scroll down", self.events)

    def test_steady_speed_with_camera_jitter(self):
        for fps in (18, 30, 60):
            self.begin(fps)
            for i in range(1, int(.4*fps)+1):
                self.step(2.5*i/fps + (-1)**i*.012)
            self.assertFalse(any(a.startswith("scroll") for a in self.events))

    def test_uneven_frames_measure_time_not_pixels_per_frame(self):
        for t in (.03, .08, .108, .16, .21, .26):
            u = min(1, t/.20)
            self.t = 8/30 + t
            self.step(u*u*(3-2*u))
        self.assertEqual(self.events, ["scroll down"])

    def test_release_during_motion_never_clicks(self):
        for y in (.03, .13, .34, .62):
            self.step(y)
        self.step(.94, closed=False)
        self.assertEqual(self.events, [])

    def test_open_hand_never_scrolls(self):
        self.step(0,closed=False)
        self.events.clear()
        self.flick(closed=False)
        self.assertEqual(self.events, [])

    def test_return_then_repeat_in_one_pinch(self):
        self.flick()
        self.flick(-1,1)
        self.assertEqual(self.events, ["scroll down"])
        for _ in range(8):
            self.step(0)
        self.flick(-1)
        self.step(-1,closed=False)
        self.assertEqual(self.events, ["scroll down","scroll up"])

    def test_tracking_loss_cancels_pending_pinch(self):
        for y in (.05,.22,.53):
            self.step(y)
        self.assertIsNone(self.pointer.update([],self.t,(640,480)))
        self.step(.56)
        self.step(.56,closed=False)
        self.assertEqual(self.events, [])

    def test_single_jump_and_jitter(self):
        for y in (0,.01,0,.78,.01,0,.01):
            self.step(y)
        self.step(0,closed=False)
        self.assertEqual(self.events, [])

    def test_drag_committed_before_flick(self):
        for _ in range(17):
            self.step(0)
        self.flick()
        self.step(1,closed=False)
        self.assertEqual(self.events, ["press","release"])

    def test_smooth_vertical_drag(self):
        for i in range(1,12):
            self.step(.05*i)
        self.step(.55,closed=False)
        self.assertEqual(self.events, ["press","release"])

    def test_scrolling_disabled(self):
        self.begin(scrolling=False)
        self.flick()
        self.step(1,closed=False)
        self.assertEqual(self.events, ["press","release"])

    def test_settings(self):
        for invalid in (True, -11, 1.2, 11):
            with self.assertRaises(ValueError):
                replace(load(), scroll_notches=invalid)


class WheelOutput(unittest.TestCase):
    @patch("windows.send")
    def test_dry_run(self, send):
        self.assertEqual(Mouse(True,-3).execute("scroll up", (.5,.5)), "Test scroll down")
        send.assert_not_called()

    def test_native_wheel_and_guards(self):
        mouse = Mouse(False)
        mouse.last = (0,0)
        events = []

        def capture(count, event, size):
            self.assertEqual(event._obj.kind, 0)
            self.assertEqual(size, ct.sizeof(Input))
            events.append((ct.c_int32.from_buffer(event._obj, Input.key.offset+8).value,
                           ct.c_uint32.from_buffer(event._obj, Input.key.offset+12).value))
            return 1

        with (patch("windows.send", capture), patch("windows.user") as user,
              patch("windows.cursor_pos", return_value=True),
              patch("windows.window_at", return_value=5),
              patch("windows.pid_of", return_value=1),
              patch("windows.foreground", return_value=5),
              patch("windows.target", return_value=5) as target):
            user.GetAsyncKeyState.return_value = 0
            mouse.execute("scroll up", (.5,.5))
            mouse.execute("scroll down", (.5,.5))
            mouse.scroll_notches = -1
            mouse.execute("scroll up", (.5,.5))
            target.return_value = None
            mouse.execute("scroll up", (.5,.5))
            target.return_value = 5
            user.GetAsyncKeyState.return_value = 0x8000
            mouse.execute("scroll up", (.5,.5))
            user.SetCursorPos.assert_not_called()
            self.assertEqual(events, [(360,0x800),(-360,0x800),(-120,0x800)])
