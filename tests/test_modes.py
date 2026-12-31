"""Exercise both live routing paths with mocked devices and a synthetic clock."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import main
from tests.test_gestures import hand


class Modes(unittest.TestCase):
    def test_mouse_default_and_window_opt_in(self):
        for args in ([], ["--dry-run"], ["--mouse"]):
            self.assertTrue(main.parse_args(args).mouse)
        self.assertFalse(main.parse_args(["--windows"]).mouse)

    def test_clap_and_restore_in_both_modes(self):
        apart = [hand(x=170), hand(x=350)]
        stroke = [[hand(x=170+i*15), hand(x=350-i*15)] for i in range(5)]
        frames = stroke + [stroke[-1]]*5 + [apart]*10 + stroke
        for mouse in (True, False):
            with (self.subTest(mouse=mouse), patch("main.Camera") as camera,
                  patch("main.Tracker") as tracker, patch("main.Shortcuts") as keys,
                  patch("main.Windows") as windows, patch("main.Mouse") as device,
                  patch("main.dpi_aware"), patch("main.perf_counter") as clock):
                state = keys.return_value.__enter__.return_value
                state.quit.is_set.return_value = False
                state.state = (True, 1)
                state.mouse_mode = mouse
                tracker.return_value.detect.side_effect = frames
                image = np.zeros((64,64,3), dtype=np.uint8)
                clock.return_value = 1
                def samples():
                    for i in range(len(frames)):
                        clock.return_value = 1+i*.05
                        yield clock.return_value, image
                camera.return_value.__enter__.return_value.read.side_effect = samples()
                main.run(SimpleNamespace(no_preview=True, dry_run=True, mouse=mouse,
                                         frames=len(frames)))
                actions = windows.return_value.execute.call_args_list
                self.assertEqual([call.args[0] for call in actions], ["clap", "clap"])
                device.return_value.execute.assert_not_called()
