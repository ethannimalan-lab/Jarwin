import ctypes as ct
from dataclasses import replace
import unittest
from unittest.mock import patch

from config import load
from pointer import Pointer
from tests.test_gestures import hand
from windows import Mouse, Input


class FistTests(unittest.TestCase):
    def setUp(self):
        self.start()

    def start(self, size=52, fps=30, scrolling=True):
        self.pointer = Pointer(scrolling=scrolling)
        self.dt = 1/fps
        self.size = size
        self.t = 0
        self.events = []
        for _ in range(6):
            self.step("point")
        self.aim = self.pointer.pos.copy()

    def step(self, shape="fist", y=0, x=0):
        hands = [] if not shape else [
            hand(-90, size=self.size, shape=shape) + [x*self.size,y*self.size]]
        action = self.pointer.update(hands, self.t, (640,480))
        self.t += self.dt
        if action and action != "move":
            self.events.append(action)
        return action

    def close(self):
        for _ in range(round(.25/self.dt)):
            self.step()
        self.assertTrue(self.pointer.fist.active)
        self.assertEqual(self.events, [])

    def test_height_direction_pause_and_open(self):
        for size in (32,52,85):
            self.start(size=size)
            self.close()
            self.assertEqual(self.step(y=-.45), "scroll up")
            self.assertEqual(self.step(y=.45), "scroll down")
            for _ in range(25):
                self.assertIsNone(self.step(y=.08))
            self.assertTrue((self.pointer.pos == self.aim).all())
            self.assertIsNone(self.step("open", y=.5))
            self.assertIsNone(self.pointer.fist)
            for _ in range(6):
                action = self.step("open", y=.5)
            self.assertEqual(action, "move")
            self.assertEqual(self.events, ["scroll up", "scroll down"])

    def test_rate_increases_with_offset_and_is_bounded(self):
        for fps in (18,30,60):
            counts = []
            for y in (.3, .6, 1.25):
                self.start(fps=fps)
                self.close()
                for i in range(1, 5):
                    self.step(y=y*i/4)
                self.events.clear()
                for i in range(fps):
                    self.step(y=y)
                counts.append(self.events.count("scroll down"))
            self.assertLess(counts[0], counts[1])
            self.assertLess(counts[1], counts[2])
            self.assertLessEqual(counts[2],15)

    def test_rate_proportional_to_starting_height_offset(self):
        from scroll import FistScroll
        for sign in (-1, 1):
            counts = []
            for offset in (0, 30.5, 61, 122, 160):
                fist = FistScroll(240, 100, 0)
                counts.append(sum(bool(fist.update(240+sign*offset, 1+i/30, 1.5))
                                  for i in range(120)))
            self.assertEqual(counts, [0, 15, 30, 60, 60])

    def test_default_speed(self):
        from scroll import FistScroll
        counts = []
        for speed in (1, Pointer().scroll_speed):
            fist = FistScroll(0, 50, 0)
            counts.append(sum(bool(fist.update(65, 1+i/30, speed)) for i in range(30)))
        self.assertEqual(counts, [10, 15])

    def test_tracking_jump_cancels_scroll(self):
        self.close()
        self.assertIsNone(self.step(y=1.25))
        self.assertIsNone(self.pointer.fist)

    def test_reclosing_sets_new_neutral(self):
        self.close()
        self.step("open")
        for i in range(15):
            self.step(y=.7)
        self.assertEqual(self.events, [])
        self.assertEqual(self.step(y=.35), "scroll up")

    def test_early_release_does_not_click_or_scroll(self):
        self.step()
        self.step(y=-.55)
        self.step("open")
        self.assertEqual(self.events, [])

    def test_lost_tracking_disarms(self):
        self.close()
        self.step(y=.4)
        self.step(None)
        self.assertIsNone(self.pointer.fist)
        for _ in range(15):
            self.step(y=-.4)
        self.assertEqual(self.events, ["scroll down"])

    def test_horizontal_and_jitter(self):
        self.close()
        for i in range(25):
            self.step(y=(-1)**i * .1, x=i*.06)
        self.assertEqual(self.events, [])

    def test_pinch_drag_does_not_scroll(self):
        for i in range(15):
            self.step("pinch", y=i*.06)
        self.step("open", y=.9)
        self.assertEqual(self.events, ["press", "release"])

    def test_open_palm_never_scrolls(self):
        for i in range(20):
            self.step("open", y=i*.12)
        self.assertEqual(self.events, [])

    def test_disabled(self):
        self.start(scrolling=False)
        for i in range(20):
            self.step(y=i*.09)
        self.assertIsNone(self.pointer.fist)
        self.assertFalse(any(e.startswith("scroll") for e in self.events))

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
        mouse = Mouse(False, 3)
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
