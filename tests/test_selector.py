from unittest import TestCase
from unittest.mock import patch
from selector import Selector
from tests.test_gestures import hand
from gestures import Recognizer
from config import load


class Switching(TestCase):
    @patch("selector.switch_window", return_value=7)
    @patch("selector.press")
    def test_switch(self, press, current):
        for shape, key in (("pinch",13),("fist",27)):
            s = Selector(False)
            r = Recognizer(load())
            v = hand(-90)
            v[12,1] = v[8,1]
            for i in range(9):
                self.assertTrue(s.update([v],i*.1,r))
            press.assert_called_with(17,18,9)
            s.update([v+[60,0]],1.2,r)
            press.assert_called_with(39)
            s.update([v-[60,0]],1.7,r)
            press.assert_called_with(37)
            for t in (1.8,1.9,2.1):
                s.update([hand(shape=shape)],t,r)
            press.assert_called_with(key)
            self.assertFalse(s.active)
            self.assertTrue(r.locked)
