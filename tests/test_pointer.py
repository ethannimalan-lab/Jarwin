import unittest
from unittest.mock import patch
from pointer import Pointer
from tests.test_gestures import hand
from windows import Mouse


class PointerTests(unittest.TestCase):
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
            pointer.update([p],.25,(640,480))
            self.assertEqual(pointer.update([p],.33,(640,480)), "press")
            x = pointer.pos[0]
            self.assertEqual(pointer.update([p+[24,0]],.4,(640,480)), "move")
            self.assertGreater(pointer.pos[0], x)
            self.assertEqual(pointer.update([] if loss else [hand()],.45,(640,480)), "release")
            self.assertFalse(pointer.held)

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
        mouse.execute("left click", (.5,.5))
        move.assert_not_called()
        send.assert_not_called()
