from math import radians, cos, sin
import unittest

import numpy as np

from config import load
from gestures import Recognizer, pose


def hand(angle=0, x=240, size=52, shape="point"):
    # Wrist, thumb, then four fingers. In local units +x points along index.
    p = np.array([(0, 0), (.3,-.4), (.55,-.65), (.7,-.8), (.95,-.9),
                  (1,-.4), (1.47,-.4), (1.8,-.4), (2.08,-.4),
                  (1,0), (1.35,0), (1.2,0), (.9,0),
                  (.92,.25), (1.25,.25), (1.15,.25), (.8,.25),
                  (.8,.5), (1.1,.5), (.92,.5), (.7,.5)])
    if shape == "open":
        p[[12,16,20],0] = [2.1, 2, 1.7]
    if shape == "pinch":
        p[4], p[8] = (1.44,-.58), (1.5,-.5)
    if shape == "fist":
        p[4], p[8] = (.85,-.44), (.9,-.4)
    a = radians(angle)
    return p @ np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])*size + [x,240]


class Gestures(unittest.TestCase):
    def setUp(self):
        self.r = Recognizer(load())

    def step(self, t, *hands, hwnd=1):
        return self.r.update(list(hands), t, hwnd, (640, 480))

    def hold(self, t, p, hwnd=1):
        result = []
        for i in range(11):
            a = self.step(t+i*.05, p, hwnd=hwnd)
            if a:
                result.append(a)
        return result

    def test_directions_and_scale(self):
        for size in [25, 58, 110]:
            for i, name in enumerate(("right", "down-right", "down", "down-left",
                                      "left", "up-left", "up", "up-right")):
                self.assertEqual(pose(hand(i*45, size=size)), name)

    def test_mirror(self):
        p = hand(180)
        p[:,0] = 640-p[:,0]
        self.assertEqual(self.hold(0,p), ["right"])

    def test_reject(self):
        for shape in ("open", "fist"):
            self.assertEqual(pose(hand(shape=shape)), "neutral")
        self.assertEqual(pose(hand(22)), "ambiguous")
        self.assertEqual(self.hold(0,hand(),hwnd=None), [])

    def test_hold_focus_and_loss(self):
        for i in range(7):
            self.assertIsNone(self.step(i*.05, hand()))
        self.assertIsNone(self.step(.4, hand(), hwnd=2))
        self.assertIsNone(self.step(.5))
        self.assertIsNone(self.step(.9, hand(), hwnd=2))

    def test_release_and_cooldown(self):
        self.assertEqual(self.hold(0,hand()), ["right"])
        self.assertEqual(self.hold(.55,hand(90)), [])
        self.step(1.1)
        self.assertEqual(self.hold(1.2,hand()), [])
        self.hold(1.8, hand(shape="open"))
        self.assertEqual(self.hold(2.4,hand(90)), ["down"])
        for i in range(4):
            self.step(2.95+i*.06, hand(shape="open"))
        self.assertFalse(self.r.locked)
        self.assertIsNone(self.step(3.14,hand()))
        self.assertIsNone(self.r.pending)

    def test_brief_dropout_preserves_hold(self):
        for i in range(8):
            hands = [] if i == 5 else [hand()]
            self.assertIsNone(self.step(i*.05, *hands))
        self.assertEqual(self.step(.4,hand()), "right")

    def test_pinching(self):
        p = hand(shape="pinch")
        self.assertEqual(self.hold(0,p)[0], "grab")
        before = self.r.point.copy()
        self.assertIsNone(self.step(.55))
        self.assertEqual(self.step(.62, p+[20,10]), "move")
        self.assertTrue((self.r.point > before).all())
        self.assertEqual(self.step(.67, hand(shape="open")), "release")
        self.assertFalse(self.r.dragging)

    def test_drag_cancel(self):
        p = hand(shape="pinch")
        self.hold(0,p)
        self.assertEqual(self.step(.55,p,hwnd=2), "release")
        self.hold(.6,hand(shape="open"))
        self.hold(1.3,p)
        self.assertEqual(self.step(2.1), "release")

    def test_clap(self):
        for i in range(5):
            a = self.step(i*.05, hand(x=350-i*15), hand(x=170+i*15))
            self.assertEqual(a, "clap" if i == 4 else None)
        self.assertIsNone(self.step(.25,hand(x=230),hand(x=290)))

    def test_static_one_sided_and_slow(self):
        for i in range(31):
            self.assertIsNone(self.step(i*.05,hand(x=230),hand(x=290)))
        for i in range(6):
            self.assertIsNone(self.step(2+i*.04,hand(x=170),hand(x=350-i*25)))
        for i in range(31):
            self.assertIsNone(self.step(3+i*.05,hand(x=170+i*2),hand(x=350-i*2)))
