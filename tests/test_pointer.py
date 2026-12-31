import unittest
from unittest.mock import patch, call
from pointer import Pointer
from tests.test_gestures import hand
from windows import Mouse


class PointerTests(unittest.TestCase):
    def sequence(self, gaps, fps=30, size=52, relaxed=False, **settings):
        """Synthetic thumb motion with the other fingers stationary."""
        pointer = Pointer(**settings)
        events = []
        for i, gap in enumerate(gaps):
            p = hand(shape="open", size=size)
            p[4] = p[8] - [gap*size, 0]
            if relaxed:
                p[12] = p[8] + [-.6*size, .31*size]
            action = pointer.update([p], i/fps, (640,480))
            if action and action != "move":
                events.append(action)
        return events

    def test_light_tap_on_reopen(self):
        for fps in (18, 30, 60):
            for size in (30, 52, 95):
                with self.subTest(fps=fps, size=size):
                    self.assertEqual(self.sequence([.72]*6 + [.57,.34,.58,.72],
                                                   fps, size), ["tap"])

    def test_relaxed_middle_finger_does_not_block_index(self):
        for fps in (18, 30, 60):
            self.assertEqual(self.sequence([.62]*6 + [.47,.2,.2,.2,.62],
                                           fps, relaxed=True), ["tap"])

    def test_tap_disabled_and_repeated(self):
        tap = [.72]*8 + [.57,.34,.58,.72]
        self.assertEqual(self.sequence(tap, light_taps=False), [])
        self.assertEqual(self.sequence(tap*2), ["tap", "tap"])

    def test_strict_click_needs_sustained_contact(self):
        self.assertEqual(self.sequence([.7]*6 + [.12,.7], light_taps=False), [])
        self.assertEqual(self.sequence([.7]*6 + [.12]*6 + [.7], light_taps=False),
                         ["tap"])

    def test_light_tap_uses_aim_before_downward_motion(self):
        r = Pointer()
        for i, gap in enumerate([.72]*6 + [.57, .34, .58]):
            p = hand(shape="open")
            p[8,1] += max(0, i-5)*8
            p[4] = p[8] - [gap*52, 0]
            action = r.update([p], i/30, (640,480))
            if i == 5:
                aim = r.pos.copy()
        self.assertEqual(action, "tap")
        self.assertTrue((r.pos == aim).all())
        self.assertFalse(r.held)

    def test_tracking_loss_during_partial_click(self):
        r = Pointer()
        for i, gap in enumerate([.72]*6 + [.57,.34]):
            p = hand(shape="open")
            p[4] = p[8] - [gap*52,0]
            r.update([p], i/30, (640,480))
        self.assertIsNotNone(r.tap_time)
        self.assertIsNone(r.update([],8/30,(640,480)))
        self.assertEqual(r.update([hand()],9/30,(640,480)), "move")
        self.assertIsNone(r.tap_time)

    def test_tap_dispatch(self):
        mouse = Mouse(False)
        mouse.width, mouse.height = 1001, 801
        def read_cursor(point):
            point._obj.x, point._obj.y = (250,400)
            return True
        with (patch("windows.user") as user, patch("windows.cursor_pos", read_cursor),
              patch("windows.window_at", return_value=9), patch("windows.pid_of", return_value=1),
              patch("windows.foreground", return_value=9), patch.object(mouse,"button") as button):
            user.GetAsyncKeyState.return_value = 0
            self.assertEqual(mouse.execute("tap", (.25,.5)), "Light click")
            user.SetCursorPos.assert_called_once_with(250,400)
            self.assertEqual(button.call_args_list, [call(2), call(4)])
            self.assertFalse(mouse.held)

    def test_no_click_from_jitter_drift_or_starting_closed(self):
        for fps in (18, 30, 60):
            for gaps in ([.54]*6 + [.46,.42,.45,.52],
                         [.60]*6 + [.55,.5,.48,.44,.42,.37,.37,.36,.42,.5],
                         [.19]*10 + [.55]*5, [.72]*6 + [.35,.36,.37]):
                self.assertEqual(self.sequence(gaps, fps), [])

    def test_click_rewinds_partial_dip_to_latest_target(self):
        r = Pointer()
        p = hand(shape="open")
        def frame(t, gap, dip):
            q = p.copy()
            q[8,1] += dip
            q[4] = q[8] - [gap*52, 0]
            return r.update([q], t, (640,480))

        for i in range(5):
            frame(i*.04, .85, i*4)
        target = r.pos.copy()
        frame(.20, .79, 26)
        self.assertGreater(r.pos[1], target[1])
        self.assertIsNone(frame(.24, .21, 45))
        self.assertEqual(frame(.28, .80, 45), "tap")
        self.assertTrue((r.pos == target).all())

    def test_finger_curl_does_not_move_click_or_start_drag(self):
        pointer = Pointer()
        p = hand(shape="open")
        for t in (0, .07, .14):
            pointer.update([p], t, (640,480))
        aim = pointer.pos.copy()
        p[8] -= [12, 0]
        p[4] = p[8] + [23, 0]
        self.assertIsNone(pointer.update([p], .19, (640,480)))
        p[8] -= [14, 0]
        p[4] = p[8]
        self.assertIsNone(pointer.update([p], .24, (640,480)))
        self.assertIsNone(pointer.update([p], .31, (640,480)))
        p[[4,8]] -= [18, 0]
        self.assertIsNone(pointer.update([p], .37, (640,480)))
        self.assertTrue((pointer.pos == aim).all())
        self.assertEqual(pointer.update([hand()], .42, (640,480)), "tap")
        self.assertIsNone(pointer.update([hand()], .48, (640,480)))
        self.assertTrue((pointer.pos == aim).all())

    def test_click_once(self):
        for finger, name in [(8,"press"), (12,"right click")]:
            pointer = Pointer()
            p = hand(shape="open")
            for t in (0,.1,.2):
                self.assertEqual(pointer.update([p], t, (640,480)), "move")
            p[4] = p[finger]
            results = [pointer.update([p],.25+i*.05,(640,480)) for i in range(15)]
            self.assertEqual([x for x in results if x and x != "move"], [name])

    def test_cleanup(self):
        mouse = Mouse(False)
        mouse.held = True
        with patch.object(mouse, "button") as button:
            mouse.close()
            mouse.close()
            button.assert_called_once_with(4)

    def test_drag_and_release(self):
        for loss in (False, True):
            pointer = Pointer()
            p = hand(shape="open")
            for t in (0,.1,.2):
                pointer.update([p],t,(640,480))
            p[4] = p[8]
            self.assertIsNone(pointer.update([p],.25,(640,480)))
            self.assertIsNone(pointer.update([p],.33,(640,480)))
            x = pointer.pos[0]
            self.assertEqual(pointer.update([p+[24,0]],.4,(640,480)), "press")
            self.assertEqual(pointer.update([p+[24,0]],.43,(640,480)), "move")
            self.assertGreater(pointer.pos[0], x)
            self.assertEqual(pointer.update([] if loss else [hand()],.45,(640,480)), "release")
            self.assertFalse(pointer.held)

    def test_fast_downward_tap_at_different_frame_rates(self):
        for fps in (18,30,60):
            r = Pointer()
            p = hand(shape="open")
            for i in range(8):
                r.update([p],i/fps,(640,480))
            aim = r.pos.copy()
            p[8,1] += 13
            p[4] = p[8] + [0,-14]
            self.assertIsNone(r.update([p],8/fps,(640,480)))
            self.assertTrue((r.pos == aim).all())
            self.assertEqual(r.update([hand(shape="open")],9/fps,(640,480)), "tap")

    def test_fast_motion_without_closure(self):
        r = Pointer()
        for i in range(12):
            self.assertEqual(r.update([hand()+[0,i*12]],i/30,(640,480)), "move")

    def test_loss(self):
        pointer = Pointer()
        for t in (0,.1,.2):
            pointer.update([hand()],t,(640,480))
        self.assertTrue(pointer.ready)
        pointer.update([], .25,(640,480))
        self.assertFalse(pointer.ready)

    @patch("windows.send")
    @patch("windows.user.SetCursorPos")
    def test_simulation(self, move, send):
        mouse = Mouse(True)
        mouse.execute("move", (.5,.5))
        mouse.execute("tap", (.5,.5))
        mouse.execute("press", (.5,.5))
        mouse.close()
        move.assert_not_called()
        send.assert_not_called()
