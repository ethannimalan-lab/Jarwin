import ctypes
import os
import unittest
from unittest.mock import patch

import numpy as np

import windows as win


class Controls(unittest.TestCase):
    def test_corner(self):
        area = (-1920, 0, 0, 1041)
        self.assertEqual(win.corner(area, "up-left"), (-1920,0,960,520))
        self.assertEqual(win.corner(area, "down-right"), (-960,520,960,521))

    def test_preview_excluded(self):
        def own(hwnd, pid):
            pid._obj.value = os.getpid()
            return 1

        with patch.object(win,"foreground",return_value=4), patch.object(win,"pid_of",own):
            self.assertIsNone(win.target())
            self.assertIsNone(win.target(True))

    @patch.object(win, "target", return_value=2)
    @patch.object(win, "shortcut")
    @patch.object(win, "show")
    def test_mapping_and_focus(self, show, shortcut, target):
        w = win.Windows(1)
        w.execute("up",1)
        show.assert_not_called()
        w.execute("up",2)
        show.assert_called_with(2,3)
        w.execute("down",2)
        show.assert_called_with(2,6)
        for action, key in [("left",37), ("right",39), ("clap",68)]:
            w.execute(action,2)
            shortcut.assert_called_with(key)

    @patch.object(win, "target", return_value=2)
    @patch.object(win, "work_area", return_value=(0,0,1000,800))
    @patch.object(win, "maximized", return_value=True)
    @patch.object(win, "show")
    @patch.object(win, "get_rect", return_value=True)
    @patch.object(win, "position", return_value=True)
    def test_restore_move_and_release(self, position, rect, show, *mocks):
        w = win.Windows(1)
        w.execute("grab", 2, np.array([.4,.4]))
        show.assert_called_once_with(2,9)
        w.execute("move", 2, np.array([.5,.6]))
        position.assert_called_with(2,None,100,160,0,0,0x15)
        w.execute("release", 2)
        w.execute("move", 2, np.array([.6,.7]))
        position.assert_called_once()
        w.execute("down-left",2)
        position.assert_called_with(2,None,0,400,500,400,0x14)

    def test_input_size(self):
        self.assertEqual(ctypes.sizeof(win.Input), 40)

    @patch.object(win, "shortcut")
    def test_dry_run(self, shortcut):
        win.Windows(1,True).execute("clap",1)
        shortcut.assert_not_called()
