# Jarwin V0.1

## Experimental finger mouse

Try `.\run.bat --mouse --dry-run` first. Press Ctrl+Alt+G to enable simulation. Watch the aim percentages and last click. Quit with Ctrl+Alt+Q, then run `.\run.bat --mouse` for real control. Ctrl+Alt+X disables input.

Use one hand. Extend your index finger with your thumb apart until the preview says you can click. The central 68% of the camera maps to your primary display.

- **Light click** — Aim, bring thumb and index briskly together, then reopen. A partial pinch can click on reopening within 190 ms. The preview shows "Light click" or "Test tap". Your middle finger can stay relaxed.
- **Click and drag** — A close thumb-index pinch released in place clicks at the saved aim. To drag, hold the pinch still for half a second until the preview says "Left held", then move and separate to drop. Smooth motion can start a drag earlier. Once a drag starts, flicks cannot scroll until you let go. Losing tracking releases the button.
- **Right click** — Start with your thumb away from your middle finger, then pinch those two together for 0.15 seconds.
- **Scroll** — Focus a page and aim over it. Pinch thumb and index, then immediately flick your whole hand vertically and brake to a stop while still pinched. Try one palm length in about 0.2 seconds. Jarwin detects the acceleration and braking of the palm, keeps the cursor parked and sends one wheel event. Up scrolls toward the top and down toward the bottom. Once in scroll mode, return to center, pause briefly and repeat while pinched. Open to exit without clicking. An open-hand flick does nothing to the wheel.
- **Stricter clicks** — Set `mouse_light_taps = false` in config.toml and restart to require a close thumb-index pinch for 120 ms. This disables both partial taps and single-frame presses.

Jarwin uses finger separation and closing speed to recover your aim from up to 300 ms of in-memory cursor history. Spread your fingers again before the next click. Lower your hand to pause. Clicks over Jarwin are skipped. Window gestures are suspended in this mode.

To test scrolling without sending wheel events, start `.\run.bat --mouse --dry-run`, enable controls and look for `Test scroll up` or `Test scroll down` once per flick. If you see "Left held", open your hand and start the next flick sooner. In live mode keep the cursor outside the preview and release modifier keys. The default `scroll_notches = 3` in config.toml sends three mouse wheel notches per flick. Use `1` for finer control, `-3` for reversed direction or `0` to disable scrolling and restore immediate button-down on a recognized pinch. Restart after changing settings. The distance in lines depends on Windows and the application.

Quit and launch `.\run.bat` for normal window controls. To leave the experiment entirely, close Jarwin and run `git switch main`. The local feature branch retains the experiment.

Jarwin controls the foreground Windows 11 application with a webcam. Video stays in memory. The runtime has no upload, recording, telemetry or model download step. Setup downloads Python wheels from PyPI and Google's pretrained MediaPipe Hand Landmarker float16 model, version 1, with a pinned SHA-256 checksum.

## Start

Open PowerShell in the project directory. Setup needs 64-bit Python 3.12 with the Windows Python launcher. Run setup once on a new installation, or again to verify dependencies and repair the model.

```powershell
.\setup.bat
.\run.bat
```

Double-clicking run.bat also works. The launcher uses the project virtual environment directly. To open the source in VS Code, run `code .`. The Python and Python Debugger extensions support the included test and launch settings. The first debug configuration runs safely in simulation.

| Command | Behavior |
| --- | --- |
| `.\run.bat --dry-run` | Recognize and simulate actions. No Windows control. |
| `.\run.bat --no-preview` | Keep tracking without a video window. Watch the terminal for status. |
| `.\run.bat --dry-run --frames 180` | Stop automatically and report performance. |
| `.\.venv\Scripts\python.exe -m unittest discover -v` | Run tests with Jarwin closed. No camera required. |

**Controls start OFF.** Tracking runs while OFF so you can check poses and framing. Quit to release the camera. These shortcuts work while another application has focus.

| Keys | Effect |
| --- | --- |
| Ctrl+Alt+G | Toggle gestures and reset recognition |
| **Ctrl+Alt+X** | **Disable immediately, including during a drag** |
| Ctrl+Alt+Q | Quit |
| Esc | Quit when the preview has focus |

If a shortcut cannot register, Jarwin exits. Close any other Jarwin instance or application using those keys. Clicking the preview can focus it. Jarwin excludes windows owned by its Python process. Select your target application again before acting.

## Physical test checklist

The preview stays on top. To switch targets, lower your hand, hold Alt and tap Tab until the desired app is highlighted, then release Alt. You can also click the app directly. Check Target before gesturing. Last shows the previous command, which may refer to a different window. The progress bar fills as you hold a pose.

1. Start with `.\run.bat --dry-run`. Face the camera in good light. Hold your hand out so all knuckles and fingertips fit inside the frame. The view is mirrored by default. Press Ctrl+Alt+G and check for TEST ON. Watch the pose and Last fields as you try the actions below.
2. Quit with Ctrl+Alt+Q. Run `.\run.bat`, open a disposable resizable window such as Notepad, focus it and press Ctrl+Alt+G. Release the keys before gesturing. Keep only one hand visible except for claps.
3. For pointing, extend your index finger in the plane of the screen, curl the other fingers and keep the thumb clear of the index tip. Hold for about half a second. **Between actions show an open palm for about a second.** A lost hand does not count as release. Refocus the test window after minimization or if Windows opens Snap Assist.

| Gesture | Physical check |
| --- | --- |
| Left, then right | Point toward each side separately. Windows should respond like Win+Left and Win+Right. Start from a floating window for each test because Windows cycles snap positions. |
| Up | Point straight up. The window should maximize. |
| Down | Point straight down. The window should minimize even when maximized. Restore it from the taskbar. |
| Four diagonals | Point at each corner at roughly 45 degrees. Expect the corresponding quarter of the current monitor's work area. |
| Pinch and drag | Start maximized. Bring thumb and index fingertips together away from the palm for about 0.3 seconds. The window should restore. Move slowly while pinched, then spread the fingers to drop. Try changing focus during a drag to check cancellation. |
| Clap | Start with both palms visible at the same height, several palm lengths apart. Bring both hands briskly together horizontally within half a second. Separate and pause a second before repeating. Expect Win+D, then restoration. Leave the desktop focused between claps. Holding the hands close or moving just one should do nothing. |

4. Keep pointing for several seconds to check for a single action. Try typing normally. Press Ctrl+Alt+X during a drag and check that further movements have no effect. Quit before switching cameras or running tests.

## Configuration and feedback

Edit config.toml and restart. Camera 0 requests 640Ã—480 at 30 FPS. Try camera 1 for the other device, or change width, height and fps together. The driver may negotiate a different mode. If the direction is reversed by a driver that already mirrors, set mirror to false. Set preview to false to hide it by default.

Detection, presence and tracking are MediaPipe confidence thresholds in (0, 1]. The model does not supply a confidence score for these rule-based gestures. Handedness probability would describe a different prediction. The preview displays the pose, activation, last dispatched action, processed FPS and mean processing time over roughly one second. Processing starts when OpenCV returns a frame and ends after recognition and dispatch. It excludes sensor and driver buffering, display rendering and Windows animation. FPS includes time spent rendering.

Point and pinch holds, neutral release, cooldown, tracking loss tolerance and the clap window are in seconds. Increase point_hold or pinch_hold for fewer accidental actions. Increase drag_gain for more travel. A brief tracking loss pauses movement. A longer loss cancels dragging. Claps need two tracked palms during approach and can fail when one hides the other.

## Limitations and troubleshooting

- Close other camera apps if capture fails. Check Windows camera access for desktop applications. Camera numbering is driver dependent. DirectShow is tried first, then Media Foundation.
- Native left and right shortcuts follow Windows Snap settings. Diagonal placement uses SetWindowPos and does not create Snap Groups. Application minimum sizes, window borders and elevated apps can limit movement. Dragging stays on the original monitor and uses relative motion.
- Win+D can hide the preview as well. A second clap can restore it. The preview's Last field reports dispatch, not confirmation from the target app.
- This working directory is under OneDrive. Jarwin does not configure sync. If OneDrive syncs Desktop, project files could be copied independently by OneDrive.
- Tests use synthetic landmarks, mocks, a hidden test window and messages to Jarwin's own hotkey thread. They do not establish real gesture accuracy or inject shortcuts into your desktop.

## Code map

main.py connects camera.py, tracking.py, gestures.py, windows.py and preview.py. config.py validates config.toml. setup_model.py only runs during setup. Tests live under tests/.

## Hands-free Alt+Tab

Enable gestures, show an open palm to reset, then hold your index and middle fingers upright with the others curled for 0.7 seconds. Move the V left or right about one palm width. Keep it there to repeat every 0.45 seconds, or return to center to stop. Pinch for a quarter second to choose, or make a fist to cancel. Open your palm to reset afterward. Tracking loss over 0.7 seconds or a 15-second timeout cancels selection. If Windows uses an unrecognized switcher window, use Esc to dismiss it. Dry run simulates the mode without opening the Windows switcher.
