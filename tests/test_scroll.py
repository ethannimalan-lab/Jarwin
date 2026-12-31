import ctypes as ct
from dataclasses import replace
import unittest
from unittest.mock import patch

from config import load
from pointer import Pointer
from tests.test_gestures import hand
from windows import Mouse, Input


class HandScroll(unittest.TestCase):
    def stroke(self, fps=30, size=52, direction=1, duration=.16, dx=0,
               shape="open", scrolling=True):
        r = Pointer(scrolling=scrolling)
        p = hand(-90, size=size, shape=shape)
        r.update([p], 0, (640,480))
        aim = r.pos.copy()
        actions = []
        for i in range(1, round(duration*fps)+1):
            offset = i / round(duration*fps) * size
            q = p + [offset*dx, offset*direction]
            action = r.update([q], i/fps, (640,480))
            if action and action != "move":
                actions.append(action)
        return actions, aim, r

    def test_direction_one_event_and_fixed_aim(self):
        for fps in (18,30,60):
            for size in (32,60,90):
                for direction, expected in ((-1, "scroll up"), (1, "scroll down")):
                    with self.subTest(fps=fps, size=size, direction=direction):
                        actions, aim, r = self.stroke(fps, size, direction)
                        self.assertEqual(actions, [expected])
                        self.assertTrue((aim == r.pos).all())

    def test_no_scroll(self):
        for kwargs in (dict(duration=.8), dict(direction=0, dx=1),
                       dict(dx=1), dict(shape="point"), dict(scrolling=False)):
            actions, _, _ = self.stroke(**kwargs)
            self.assertEqual(actions, [])

    def test_return_then_repeat(self):
        actions, _, r = self.stroke()
        self.assertEqual(actions, ["scroll down"])
        p = hand(-90,shape="open")
        for i in range(6,20):
            q = p + [0,max(0,10-i)*10]
            self.assertNotIn(r.update([q],i/30,(640,480)), ("scroll up","scroll down"))
        repeat = [r.update([p+[0,10*i]],(20+i)/30,(640,480)) for i in range(6)]
        self.assertEqual(repeat.count("scroll down"),1)

    def test_lost_hand_resets_stroke(self):
        r = Pointer()
        p = hand(-90, shape="open")
        for i, hands in enumerate(([p], [p+[0,16]], [], [p+[0,32]], [p+[0,48]])):
            self.assertNotIn(r.update(hands, i/30, (640,480)), ("scroll up","scroll down"))

    def test_single_tracking_jump(self):
        r = Pointer()
        p = hand(-90, shape="open")
        for i, y in enumerate([0,1,0,42,1,0,1]):
            action = r.update([p+[0,y]], i/30, (640,480))
            self.assertNotIn(action, ("scroll up","scroll down"))

    def test_drag_wins_over_flick(self):
        r = Pointer()
        p = hand(-90,shape="open")
        for i in range(5):
            r.update([p],i/30,(640,480))
        p[4] = p[8]
        self.assertEqual(r.update([p],5/30,(640,480)), "press")
        for i in range(1,6):
            self.assertEqual(r.update([p+[0,i*15]],(5+i)/30,(640,480)), "move")
        self.assertTrue(r.held)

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
