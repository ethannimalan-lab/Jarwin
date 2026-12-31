"""Small integration checks. No webcam access, key injection or visible windows."""
from ctypes import byref, c_int, c_void_p, wintypes as wt
from dataclasses import replace
from time import perf_counter, sleep
import unittest
from unittest.mock import patch

import numpy as np

from camera import Camera
from config import load
import windows as win


class Runtime(unittest.TestCase):
    def test_settings(self):
        cfg = load()
        for invalid in (dict(presence=1.1), dict(lost=0), dict(fps=-1),
                        dict(mirror="true"), dict(camera=-1)):
            with self.assertRaises(ValueError):
                replace(cfg, **invalid)

    def test_latest_only(self):
        cam = Camera(load())
        cam.publish(1)
        cam.publish(2)
        self.assertEqual(cam.read(), 2)
        self.assertIsNone(cam.read())

    def test_hotkey_queue(self):
        # Send messages to this thread only. No simulated keyboard events.
        with win.Shortcuts() as keys:
            self.assertEqual(keys.state, (False, 0))
            for version, key in enumerate((1, 2, 2, 1, 3), 1):
                self.assertTrue(win.post(keys.thread.native_id, 0x312, key, 0))
                deadline = perf_counter()+1
                while keys.state[1] < version and perf_counter() < deadline:
                    sleep(.005)
                self.assertEqual(keys.state, (key == 1, version))
            self.assertTrue(keys.quit.wait(1))

    def test_mode_switch_preserves_activation(self):
        with win.Shortcuts() as keys:
            for version, (key, enabled, mouse) in enumerate(
                    [(7, False, True), (1, True, True), (7, True, False)], 1):
                self.assertTrue(win.post(keys.thread.native_id, 0x312, key, 0))
                deadline = perf_counter()+1
                while keys.state[1] < version and perf_counter() < deadline:
                    sleep(.005)
                self.assertEqual(keys.state, (enabled, version))
                self.assertEqual(keys.mouse_mode, mouse)

    def test_scroll_hotkey_preserves_activation(self):
        with win.Shortcuts(3) as keys:
            self.assertTrue(win.post(keys.thread.native_id, 0x312, 1, 0))
            for expected in (-3, 3):
                self.assertTrue(win.post(keys.thread.native_id, 0x312, 4, 0))
                deadline = perf_counter()+1
                while keys.scroll_notches != expected and perf_counter() < deadline:
                    sleep(.005)
                self.assertEqual(keys.scroll_notches, expected)
                self.assertEqual(keys.state, (True, 1))

    def test_speed_keys(self):
        with win.Shortcuts(-1) as keys:
            for key, expected in ((5, 1.75), (6, 1.5), (6, 1.25)):
                self.assertTrue(win.post(keys.thread.native_id, 0x312, key, 0))
                deadline = perf_counter()+1
                while keys.scroll_speed != expected and perf_counter() < deadline:
                    sleep(.005)
                self.assertEqual(keys.scroll_speed, expected)
                self.assertEqual(keys.scroll_notches, -1)
                self.assertEqual(keys.state, (False, 0))

    def test_native_position_on_hidden_test_window(self):
        create = win.bind("CreateWindowExW", wt.HWND, wt.DWORD, wt.LPCWSTR,
                          wt.LPCWSTR, wt.DWORD, c_int, c_int, c_int, c_int,
                          wt.HWND, wt.HMENU, wt.HINSTANCE, c_void_p)
        destroy = win.bind("DestroyWindow", wt.BOOL, wt.HWND)
        hwnd = create(0, "STATIC", "Jarwin test", 0x80000000, 0, 0, 100, 100,
                      None, None, None, None)
        self.assertTrue(hwnd)
        self.addCleanup(destroy, hwnd)
        with patch.object(win, "target", return_value=hwnd):
            controller = win.Windows(1)
            area = win.work_area(hwnd)
            controller.execute("up-left", hwnd)
            rect = wt.RECT()
            self.assertTrue(win.get_rect(hwnd, byref(rect)))
            self.assertEqual((rect.left, rect.top, rect.right-rect.left,
                              rect.bottom-rect.top), win.corner(area, "up-left"))
            controller.execute("grab", hwnd, np.array([.1,.1]))
            controller.execute("move", hwnd, np.array([.2,.2]))
            self.assertTrue(win.get_rect(hwnd, byref(rect)))
            self.assertGreater(rect.left, area[0])
            self.assertGreater(rect.top, area[1])
